import json
import tempfile
import unittest
from pathlib import Path

import pandas as pd

from support_inbox.exporter import OUTPUT_COLUMNS, build_output_frame, write_outputs
from support_inbox.pipeline import estimate_cost_per_1000, run_pipeline
from support_inbox.llm import UsageTracker, LLMResponse

from .helpers import CLASSIFY_TEMPLATE, REPLY_TEMPLATE, FakeClient, make_settings, perfect_classifier


class TestExporter(unittest.TestCase):
    def test_output_has_exactly_three_ordered_columns(self) -> None:
        df = pd.DataFrame({"message_id": ["1"], "message": ["hi"], "received_at": ["x"],
                           "intent": ["login_issue"], "draft_reply": [""]})
        self.assertEqual(list(build_output_frame(df).columns), list(OUTPUT_COLUMNS))

    def test_csv_and_xlsx_are_written_and_readable(self) -> None:
        df = pd.DataFrame({"message_id": ["007", "8"], "intent": ["refund_request", "stop_messages"],
                           "draft_reply": ["Hello, noted.", ""]})
        with tempfile.TemporaryDirectory() as tmp:
            paths = write_outputs(df, Path(tmp))
            csv_back = pd.read_csv(paths["csv"], dtype=str, keep_default_na=False)
            xlsx_back = pd.read_excel(paths["xlsx"], dtype=str, keep_default_na=False)
        self.assertEqual(csv_back["message_id"].tolist(), ["007", "8"])
        self.assertEqual(list(xlsx_back.columns), list(OUTPUT_COLUMNS))


class TestCostEstimate(unittest.TestCase):
    def test_none_when_pricing_unset(self) -> None:
        self.assertIsNone(estimate_cost_per_1000(UsageTracker(), 10, None, None))

    def test_scales_measured_tokens_to_1000(self) -> None:
        usage = UsageTracker()
        usage.record_call(LLMResponse("", input_tokens=1000, output_tokens=100))
        # 1000 input tokens / 1 message -> per message 1000; per 1000 messages: 1e6 tokens in, 1e5 out
        cost = estimate_cost_per_1000(usage, 1, 0.30, 2.50)
        self.assertAlmostEqual(cost, 0.30 + 0.25)


class TestPipelineEndToEnd(unittest.TestCase):
    def test_full_run_with_fake_client(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            (tmp_path / "prompts").mkdir()
            (tmp_path / "prompts" / "classify_prompt.txt").write_text(CLASSIFY_TEMPLATE, encoding="utf-8")
            (tmp_path / "prompts" / "reply_prompt.txt").write_text(REPLY_TEMPLATE, encoding="utf-8")
            (tmp_path / "policy.txt").write_text("Refunds within 7 days.", encoding="utf-8")
            (tmp_path / "in.csv").write_text(
                "message_id,received_at,message\n"
                "1,t,payment failed\n2,t,refund please\n3,t,login nahi ho raha\n4,t,price kya hai\n",
                encoding="utf-8")

            def responder(prompt: str) -> str:
                if "Intent:" in prompt:
                    return json.dumps({"draft_reply": "We have noted your request."})
                return perfect_classifier("login_issue")(prompt)

            settings = make_settings(tmp_path, reply_count=2)
            client = FakeClient(responder)
            report = run_pipeline(settings, client=client, progress=lambda _: None)

            self.assertEqual(report.total_messages, 4)
            self.assertEqual(report.classified, 4)
            self.assertEqual(report.replies_generated, 2)
            self.assertFalse(report.has_errors)

            out = pd.read_csv(tmp_path / "out" / "support_inbox_output.csv", dtype=str, keep_default_na=False)
            self.assertEqual(list(out.columns), list(OUTPUT_COLUMNS))
            self.assertEqual(len(out), 4)
            self.assertEqual(int((out["draft_reply"] != "").sum()), 2)

            # Re-run: everything comes from cache, no new API calls
            calls_before = len(client.prompts)
            rerun = run_pipeline(settings, client=FakeClient(responder), progress=lambda _: None)
            self.assertEqual(rerun.usage["api_calls"], 0)
            self.assertGreater(rerun.usage["cache_hits"], 0)
            self.assertEqual(calls_before, len(client.prompts))


if __name__ == "__main__":
    unittest.main()

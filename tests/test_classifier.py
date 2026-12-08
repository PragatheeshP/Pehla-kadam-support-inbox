import json
import tempfile
import unittest
from pathlib import Path

from support_inbox.cache import ResponseCache
from support_inbox.classifier import classify_messages, parse_classifications
from support_inbox.generation import CallContext
from support_inbox.llm import UsageTracker

from .helpers import CLASSIFY_TEMPLATE, FakeClient, perfect_classifier

MESSAGES = [("1", "payment cut but course not activated"), ("2", "refund chahiye"), ("3", "login nahi ho raha")]


def make_ctx(client, cache_path: Path, retries: int = 2) -> CallContext:
    return CallContext(client=client, cache=ResponseCache(cache_path), usage=UsageTracker(),
                       model="m", max_retries=retries, backoff_seconds=0.0)


class TestParseClassifications(unittest.TestCase):
    def test_accepts_valid_output(self) -> None:
        out = parse_classifications('[{"message_id":"1","intent":"login_issue"}]', {"1"})
        self.assertEqual(out, {"1": "login_issue"})

    def test_accepts_markdown_fenced_json(self) -> None:
        text = '```json\n[{"message_id":"1","intent":"refund_request"}]\n```'
        self.assertEqual(parse_classifications(text, {"1"}), {"1": "refund_request"})

    def test_rejects_invalid_intent(self) -> None:
        with self.assertRaises(ValueError):
            parse_classifications('[{"message_id":"1","intent":"other"}]', {"1"})

    def test_rejects_missing_message(self) -> None:
        with self.assertRaises(ValueError):
            parse_classifications('[{"message_id":"1","intent":"login_issue"}]', {"1", "2"})

    def test_rejects_non_json(self) -> None:
        with self.assertRaises(ValueError):
            parse_classifications("sure, here you go", {"1"})


class TestClassifyMessages(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.cache_path = Path(self._tmp.name) / "cache.json"

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_every_message_gets_one_intent(self) -> None:
        ctx = make_ctx(FakeClient(perfect_classifier("login_issue")), self.cache_path)
        result = classify_messages(MESSAGES, ctx, CLASSIFY_TEMPLATE, batch_size=2, max_workers=2)
        self.assertEqual(set(result.intents), {"1", "2", "3"})
        self.assertEqual(result.errors, {})

    def test_retries_invalid_output_then_succeeds(self) -> None:
        calls = {"n": 0}
        good = perfect_classifier("refund_request")

        def responder(prompt: str) -> str:
            calls["n"] += 1
            return "not json" if calls["n"] == 1 else good(prompt)

        client = FakeClient(responder)
        ctx = make_ctx(client, self.cache_path)
        result = classify_messages(MESSAGES[:1], ctx, CLASSIFY_TEMPLATE, batch_size=5, max_workers=1)
        self.assertEqual(result.intents, {"1": "refund_request"})
        self.assertEqual(len(client.prompts), 2)
        self.assertIn("rejected because", client.prompts[1])

    def test_unresolved_after_retries_is_flagged_not_guessed(self) -> None:
        client = FakeClient(lambda prompt: '[{"message_id":"1","intent":"bogus"}]')
        ctx = make_ctx(client, self.cache_path, retries=1)
        result = classify_messages(MESSAGES[:1], ctx, CLASSIFY_TEMPLATE, batch_size=5, max_workers=1)
        self.assertEqual(result.intents, {})
        self.assertIn("1", result.errors)
        self.assertTrue(result.errors["1"].startswith("unresolved"))

    def test_second_run_uses_cache_and_makes_no_api_calls(self) -> None:
        first = FakeClient(perfect_classifier("price_question"))
        classify_messages(MESSAGES, make_ctx(first, self.cache_path), CLASSIFY_TEMPLATE, 2, 2)
        self.assertGreater(len(first.prompts), 0)

        second = FakeClient(perfect_classifier("price_question"))
        result = classify_messages(MESSAGES, make_ctx(second, self.cache_path), CLASSIFY_TEMPLATE, 2, 2)
        self.assertEqual(second.prompts, [])
        self.assertEqual(len(result.intents), 3)


if __name__ == "__main__":
    unittest.main()

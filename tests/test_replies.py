import tempfile
import unittest
from pathlib import Path

import pandas as pd

from support_inbox.cache import ResponseCache
from support_inbox.config import INTENTS, REPLY_MAX_WORDS
from support_inbox.generation import CallContext
from support_inbox.llm import UsageTracker
from support_inbox.replies import generate_replies, parse_reply, select_reply_candidates

from .helpers import REPLY_TEMPLATE, FakeClient


def make_frame() -> pd.DataFrame:
    rows = []
    for i, intent in enumerate(INTENTS):
        for j in range(3):
            rows.append({"message_id": f"{i}{j}", "message": "x" * (5 + j * 10), "intent": intent})
    return pd.DataFrame(rows)


class TestSelection(unittest.TestCase):
    def test_returns_requested_count(self) -> None:
        self.assertEqual(len(select_reply_candidates(make_frame(), 10)), 10)

    def test_covers_every_intent_first(self) -> None:
        df = make_frame()
        picks = select_reply_candidates(df, 10)
        covered = set(df[df["message_id"].isin(picks)]["intent"])
        self.assertEqual(covered, set(INTENTS))

    def test_is_deterministic(self) -> None:
        df = make_frame()
        self.assertEqual(select_reply_candidates(df, 10), select_reply_candidates(df, 10))

    def test_empty_input(self) -> None:
        self.assertEqual(select_reply_candidates(pd.DataFrame(columns=["message_id", "message", "intent"]), 10), [])


class TestParseReply(unittest.TestCase):
    def test_accepts_valid_reply(self) -> None:
        self.assertEqual(parse_reply('{"draft_reply": "Hello, we will check."}', "login_issue"),
                         "Hello, we will check.")

    def test_rejects_too_long(self) -> None:
        long_text = " ".join(["word"] * (REPLY_MAX_WORDS + 1))
        with self.assertRaises(ValueError):
            parse_reply('{"draft_reply": "%s"}' % long_text, "login_issue")

    def test_accepts_exactly_limit(self) -> None:
        text = " ".join(["word"] * REPLY_MAX_WORDS)
        self.assertEqual(len(parse_reply('{"draft_reply": "%s"}' % text, "login_issue").split()), REPLY_MAX_WORDS)

    def test_rejects_empty(self) -> None:
        with self.assertRaises(ValueError):
            parse_reply('{"draft_reply": "  "}', "login_issue")

    def test_stop_messages_must_be_one_line(self) -> None:
        with self.assertRaises(ValueError):
            parse_reply('{"draft_reply": "Line one\\nLine two"}', "stop_messages")

    def test_rejects_wrong_shape(self) -> None:
        with self.assertRaises(ValueError):
            parse_reply('["not", "an", "object"]', "login_issue")


class TestGenerateReplies(unittest.TestCase):
    def test_generates_and_validates(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            client = FakeClient(lambda p: '{"draft_reply": "Thanks for reaching out."}')
            ctx = CallContext(client=client, cache=ResponseCache(Path(tmp) / "c.json"),
                              usage=UsageTracker(), model="m", max_retries=1, backoff_seconds=0.0)
            replies, errors = generate_replies([("1", "refund_request", "refund chahiye")],
                                               "POLICY", REPLY_TEMPLATE, ctx, max_workers=1)
            self.assertEqual(replies, {"1": "Thanks for reaching out."})
            self.assertEqual(errors, {})
            self.assertIn("Policy:POLICY", client.prompts[0])


if __name__ == "__main__":
    unittest.main()

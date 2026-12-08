"""Shared test fixtures. No test calls a real API."""
from __future__ import annotations

import re
from pathlib import Path

from support_inbox.config import Settings
from support_inbox.llm import LLMResponse

CLASSIFY_TEMPLATE = "Classify.\n<<MESSAGES_JSON>>"
REPLY_TEMPLATE = "Policy:<<POLICY>>\nIntent:<<INTENT>>\nMessage:<<MESSAGE>>\nMax:<<MAX_WORDS>>"
ID_PATTERN = re.compile(r'"message_id": "([^"]+)"')


class FakeClient:
    """Records prompts and answers via a responder function."""

    def __init__(self, responder) -> None:
        self.responder = responder
        self.prompts: list[str] = []

    def generate(self, prompt: str) -> LLMResponse:
        self.prompts.append(prompt)
        return LLMResponse(text=self.responder(prompt), input_tokens=100, output_tokens=20)


def perfect_classifier(intent: str = "login_issue"):
    """Responder that returns the given intent for every message_id in the prompt."""
    import json

    def respond(prompt: str) -> str:
        ids = ID_PATTERN.findall(prompt)
        return json.dumps([{"message_id": i, "intent": intent} for i in ids])

    return respond


def make_settings(tmp: Path, **overrides) -> Settings:
    base = dict(
        provider="gemini",
        model="test-model",
        api_key="test-key",
        batch_size=2,
        max_workers=2,
        max_retries=2,
        retry_backoff_seconds=0.0,
        reply_count=10,
        input_csv=tmp / "in.csv",
        policy_path=tmp / "policy.txt",
        prompts_dir=tmp / "prompts",
        output_dir=tmp / "out",
        cache_path=tmp / "cache.json",
        input_price_per_million=0.30,
        output_price_per_million=2.50,
    )
    base.update(overrides)
    return Settings(**base)

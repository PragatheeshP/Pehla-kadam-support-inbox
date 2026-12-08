"""LLM client abstraction, Gemini implementation, and usage accounting."""
from __future__ import annotations

import logging
import threading
from dataclasses import dataclass, field
from typing import Any, Protocol

from .config import Settings

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class LLMResponse:
    """Raw text returned by a model plus the token usage the provider reported."""

    text: str
    input_tokens: int
    output_tokens: int


class LLMClient(Protocol):
    """Minimal interface any provider must implement."""

    def generate(self, prompt: str) -> LLMResponse: ...


class GeminiClient:
    """Gemini client using the official Google Gen AI SDK (`google-genai`)."""

    def __init__(self, api_key: str, model: str) -> None:
        # Imported lazily so the rest of the package (and its tests) work without the SDK.
        from google import genai
        from google.genai import types

        self._client = genai.Client(api_key=api_key)
        self._types = types
        self._model = model

    def generate(self, prompt: str) -> LLMResponse:
        response = self._client.models.generate_content(
            model=self._model,
            contents=prompt,
            config=self._types.GenerateContentConfig(
                temperature=0.0,
                response_mime_type="application/json",
            ),
        )
        usage = response.usage_metadata
        return LLMResponse(
            text=response.text or "",
            input_tokens=int(getattr(usage, "prompt_token_count", 0) or 0),
            output_tokens=int(getattr(usage, "candidates_token_count", 0) or 0),
        )


def create_client(settings: Settings) -> LLMClient:
    """Factory: the only place that knows which provider classes exist."""
    if settings.provider != "gemini":
        raise NotImplementedError(f"Unsupported LLM_PROVIDER: {settings.provider!r}")
    if not settings.api_key:
        raise RuntimeError("GEMINI_API_KEY is not set. Copy .env.example to .env and add your key.")
    return GeminiClient(api_key=settings.api_key, model=settings.model)


@dataclass
class UsageTracker:
    """Thread-safe token and call accounting.

    `api_calls` and `*_tokens` count measured provider usage. Cache hits add the
    tokens of the stored original response, so a fully cached re-run reports the
    same token totals as the run that produced them.
    """

    api_calls: int = 0
    cache_hits: int = 0
    failed_attempts: int = 0
    input_tokens: int = 0
    output_tokens: int = 0
    _lock: threading.Lock = field(default_factory=threading.Lock, repr=False, compare=False)

    def record_call(self, response: LLMResponse) -> None:
        with self._lock:
            self.api_calls += 1
            self.input_tokens += response.input_tokens
            self.output_tokens += response.output_tokens

    def record_cache_hit(self, response: LLMResponse) -> None:
        with self._lock:
            self.cache_hits += 1
            self.input_tokens += response.input_tokens
            self.output_tokens += response.output_tokens

    def record_failure(self) -> None:
        with self._lock:
            self.failed_attempts += 1

    def snapshot(self) -> dict[str, Any]:
        with self._lock:
            return {
                "api_calls": self.api_calls,
                "cache_hits": self.cache_hits,
                "failed_attempts": self.failed_attempts,
                "input_tokens": self.input_tokens,
                "output_tokens": self.output_tokens,
            }

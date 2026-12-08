"""Shared LLM call path: cache lookup, usage accounting, and validated retries."""
from __future__ import annotations

import json
import logging
import time
from dataclasses import dataclass
from typing import Callable, TypeVar

from .cache import ResponseCache
from .llm import LLMClient, LLMResponse, UsageTracker

logger = logging.getLogger(__name__)

T = TypeVar("T")

RETRY_NOTE = (
    "\n\nIMPORTANT: Your previous answer was rejected because: {error}. "
    "Return only the requested output format, with no commentary."
)


class GenerationError(RuntimeError):
    """Raised when a prompt still yields invalid output after all retries."""


@dataclass(frozen=True)
class CallContext:
    """Everything needed to make a cached, accounted, retried LLM call."""

    client: LLMClient
    cache: ResponseCache
    usage: UsageTracker
    model: str
    max_retries: int
    backoff_seconds: float


def load_json_payload(text: str) -> object:
    """Parse model output as JSON, tolerating accidental Markdown code fences."""
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.strip("`").strip()
        if cleaned.lower().startswith("json"):
            cleaned = cleaned[4:].strip()
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError as exc:
        raise ValueError(f"response is not valid JSON ({exc.msg})") from exc


def _fetch(ctx: CallContext, prompt: str) -> tuple[LLMResponse, bool]:
    """Return (response, from_cache). Records usage for both paths."""
    cached = ctx.cache.lookup(ctx.model, prompt)
    if cached is not None:
        ctx.usage.record_cache_hit(cached)
        return cached, True
    response = ctx.client.generate(prompt)
    ctx.usage.record_call(response)
    return response, False


def generate_validated(ctx: CallContext, prompt: str, parse: Callable[[str], T]) -> T:
    """Call the model until `parse` accepts the output or retries are exhausted.

    Only validated responses are written to the cache. Retries append a correction
    note, which changes the prompt and therefore the cache key.
    """
    last_error = "no attempt was made"
    current_prompt = prompt
    for attempt in range(ctx.max_retries + 1):
        if attempt:
            current_prompt = prompt + RETRY_NOTE.format(error=last_error[:300])
        try:
            response, from_cache = _fetch(ctx, current_prompt)
        except Exception as exc:  # SDK, network, quota or rate-limit errors
            ctx.usage.record_failure()
            last_error = f"API error: {exc}"
            logger.warning("API call failed (attempt %d): %s", attempt + 1, exc)
            time.sleep(ctx.backoff_seconds * (attempt + 1))
            continue
        try:
            result = parse(response.text)
        except ValueError as exc:
            ctx.usage.record_failure()
            last_error = str(exc)
            logger.info("Invalid model output (attempt %d): %s", attempt + 1, exc)
            continue
        if not from_cache:
            ctx.cache.store(ctx.model, current_prompt, response)
        return result
    raise GenerationError(last_error)

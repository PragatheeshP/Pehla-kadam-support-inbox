"""Intent classification: batched prompts, strict validation, per-item fallback."""
from __future__ import annotations

import json
import logging
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from typing import Callable

from .config import INTENTS
from .generation import CallContext, GenerationError, generate_validated, load_json_payload

logger = logging.getLogger(__name__)

Message = tuple[str, str]  # (message_id, message text)


@dataclass
class ClassificationResult:
    intents: dict[str, str] = field(default_factory=dict)
    errors: dict[str, str] = field(default_factory=dict)


def build_classification_prompt(template: str, items: list[Message]) -> str:
    payload = [{"message_id": mid, "message": text} for mid, text in items]
    return template.replace("<<MESSAGES_JSON>>", json.dumps(payload, ensure_ascii=False, indent=0))


def parse_classifications(text: str, expected_ids: set[str]) -> dict[str, str]:
    """Validate the model output. Every expected ID must map to an allowed intent.

    Raises ValueError on any violation so the caller can retry. Unknown IDs are ignored.
    """
    data = load_json_payload(text)
    if not isinstance(data, list):
        raise ValueError("expected a JSON array")

    result: dict[str, str] = {}
    for row in data:
        if not isinstance(row, dict):
            raise ValueError("array element is not an object")
        mid = str(row.get("message_id", "")).strip()
        if mid not in expected_ids or mid in result:
            continue
        intent = row.get("intent")
        if intent not in INTENTS:
            raise ValueError(f"invalid intent {intent!r} for message_id {mid}")
        result[mid] = str(intent)

    missing = expected_ids - result.keys()
    if missing:
        raise ValueError(f"no valid intent returned for {len(missing)} message(s)")
    return result


def _classify_items(items: list[Message], ctx: CallContext, template: str) -> dict[str, str]:
    prompt = build_classification_prompt(template, items)
    ids = {mid for mid, _ in items}
    return generate_validated(ctx, prompt, lambda text: parse_classifications(text, ids))


def _classify_batch(batch: list[Message], ctx: CallContext, template: str) -> tuple[dict[str, str], dict[str, str]]:
    """Classify a batch. If the whole batch fails, retry each item alone so one bad item
    cannot block its neighbours. Items that still fail are flagged, never guessed."""
    try:
        return _classify_items(batch, ctx, template), {}
    except GenerationError as exc:
        if len(batch) == 1:
            return {}, {batch[0][0]: f"unresolved: {exc}"}
        logger.warning("Batch of %d failed (%s); retrying items individually.", len(batch), exc)

    intents: dict[str, str] = {}
    errors: dict[str, str] = {}
    for item in batch:
        try:
            intents.update(_classify_items([item], ctx, template))
        except GenerationError as exc:
            errors[item[0]] = f"unresolved: {exc}"
    return intents, errors


def classify_messages(
    messages: list[Message],
    ctx: CallContext,
    template: str,
    batch_size: int,
    max_workers: int,
    progress: Callable[[str], None] = lambda _: None,
) -> ClassificationResult:
    """Classify all messages in concurrent batches. Result order is deterministic."""
    batches = [messages[i : i + batch_size] for i in range(0, len(messages), batch_size)]
    result = ClassificationResult()
    done = 0
    with ThreadPoolExecutor(max_workers=max(1, max_workers)) as pool:
        futures = [pool.submit(_classify_batch, batch, ctx, template) for batch in batches]
        for batch, future in zip(batches, futures):
            intents, errors = future.result()
            result.intents.update(intents)
            result.errors.update(errors)
            done += len(batch)
            progress(f"[classify] {done}/{len(messages)} messages processed")
    return result

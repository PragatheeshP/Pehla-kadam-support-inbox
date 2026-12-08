"""Draft reply selection and generation under the reply policy."""
from __future__ import annotations

import logging
from concurrent.futures import ThreadPoolExecutor
from typing import Callable

import pandas as pd

from .config import INTENTS, REPLY_MAX_WORDS
from .generation import CallContext, GenerationError, generate_validated, load_json_payload

logger = logging.getLogger(__name__)


def select_reply_candidates(df: pd.DataFrame, count: int) -> list[str]:
    """Pick `count` message IDs for draft replies.

    Round-robin across intents in INTENTS order, so every intent present is covered first.
    Within an intent, messages are ranked by closeness to that intent's median length,
    which favours typical messages over outliers. Ties break on message_id, so the
    selection is deterministic. `df` needs `message_id`, `message` and `intent` columns.
    """
    if df.empty or count <= 0:
        return []

    ranked: dict[str, list[str]] = {}
    for intent in INTENTS:
        group = df[df["intent"] == intent]
        if group.empty:
            continue
        lengths = group["message"].str.len()
        distance = (lengths - lengths.median()).abs()
        order = pd.DataFrame({"message_id": group["message_id"], "distance": distance})
        ranked[intent] = order.sort_values(["distance", "message_id"])["message_id"].tolist()

    if len(ranked) > count:
        logger.warning("%d intents present but only %d replies requested; covering the first %d.",
                       len(ranked), count, count)

    picks: list[str] = []
    depth = 0
    while len(picks) < count and any(depth < len(ids) for ids in ranked.values()):
        for ids in ranked.values():
            if depth < len(ids) and len(picks) < count:
                picks.append(ids[depth])
        depth += 1
    return picks


def build_reply_prompt(template: str, policy: str, intent: str, message: str) -> str:
    return (
        template.replace("<<POLICY>>", policy)
        .replace("<<INTENT>>", intent)
        .replace("<<MAX_WORDS>>", str(REPLY_MAX_WORDS))
        .replace("<<MESSAGE>>", message)
    )


def parse_reply(text: str, intent: str) -> str:
    """Validate a draft reply: structure, non-empty, word limit, and one line for stop_messages."""
    data = load_json_payload(text)
    if not isinstance(data, dict):
        raise ValueError("expected a JSON object")
    reply = data.get("draft_reply")
    if not isinstance(reply, str):
        raise ValueError("draft_reply is missing or not a string")
    reply = reply.strip()
    if not reply:
        raise ValueError("draft_reply is empty")
    words = len(reply.split())
    if words > REPLY_MAX_WORDS:
        raise ValueError(f"reply has {words} words; the limit is {REPLY_MAX_WORDS}")
    if intent == "stop_messages" and len(reply.splitlines()) != 1:
        raise ValueError("stop_messages reply must be exactly one line")
    return reply


def generate_replies(
    rows: list[tuple[str, str, str]],
    policy: str,
    template: str,
    ctx: CallContext,
    max_workers: int,
    progress: Callable[[str], None] = lambda _: None,
) -> tuple[dict[str, str], dict[str, str]]:
    """Generate replies for (message_id, intent, message) rows. Returns (replies, errors)."""

    def work(row: tuple[str, str, str]) -> str:
        _, intent, message = row
        prompt = build_reply_prompt(template, policy, intent, message)
        return generate_validated(ctx, prompt, lambda text: parse_reply(text, intent))

    replies: dict[str, str] = {}
    errors: dict[str, str] = {}
    with ThreadPoolExecutor(max_workers=max(1, max_workers)) as pool:
        futures = {row[0]: pool.submit(work, row) for row in rows}
        for mid, future in futures.items():
            try:
                replies[mid] = future.result()
            except GenerationError as exc:
                errors[mid] = f"unresolved: {exc}"
            progress(f"[replies] {len(replies) + len(errors)}/{len(rows)} processed")
    return replies, errors

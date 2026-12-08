"""End-to-end workflow: CSV -> Validation -> Classification -> Reply Generation -> Output Validation -> Export."""
from __future__ import annotations

import json
import logging
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Callable

from .cache import ResponseCache
from .classifier import classify_messages
from .config import Settings
from .data import load_messages, load_policy, read_template
from .exporter import write_outputs
from .generation import CallContext
from .llm import LLMClient, UsageTracker, create_client
from .replies import generate_replies, select_reply_candidates

logger = logging.getLogger(__name__)

RUN_REPORT_NAME = "run_report.json"


@dataclass
class RunReport:
    total_messages: int = 0
    classified: int = 0
    replies_generated: int = 0
    classification_errors: dict[str, str] = field(default_factory=dict)
    reply_errors: dict[str, str] = field(default_factory=dict)
    usage: dict[str, Any] = field(default_factory=dict)
    cost_per_1000_messages_usd: float | None = None
    cost_note: str = ""
    outputs: dict[str, str] = field(default_factory=dict)

    @property
    def has_errors(self) -> bool:
        return bool(self.classification_errors or self.reply_errors)


def estimate_cost_per_1000(usage: UsageTracker, n_messages: int,
                           input_price: float | None, output_price: float | None) -> float | None:
    """Scale measured tokens per message to 1,000 messages. Returns None if pricing is unset."""
    if n_messages == 0 or input_price is None or output_price is None:
        return None
    snap = usage.snapshot()
    per_msg_in = snap["input_tokens"] / n_messages
    per_msg_out = snap["output_tokens"] / n_messages
    return 1000 * (per_msg_in * input_price + per_msg_out * output_price) / 1_000_000


def run_pipeline(
    settings: Settings,
    client: LLMClient | None = None,
    progress: Callable[[str], None] = print,
) -> RunReport:
    messages_df = load_messages(settings.input_csv)
    policy = load_policy(settings.policy_path)
    classify_tpl = read_template(settings.prompts_dir / "classify_prompt.txt")
    reply_tpl = read_template(settings.prompts_dir / "reply_prompt.txt")

    client = client or create_client(settings)
    usage = UsageTracker()
    ctx = CallContext(
        client=client,
        cache=ResponseCache(settings.cache_path),
        usage=usage,
        model=settings.model,
        max_retries=settings.max_retries,
        backoff_seconds=settings.retry_backoff_seconds,
    )

    n = len(messages_df)
    progress(f"Loaded {n} messages. Classifying...")
    cls = classify_messages(
        list(zip(messages_df["message_id"], messages_df["message"])),
        ctx, classify_tpl, settings.batch_size, settings.max_workers, progress,
    )

    df = messages_df.assign(intent=messages_df["message_id"].map(cls.intents).fillna(""))
    classified = df[df["intent"] != ""]

    selected = select_reply_candidates(classified, settings.reply_count)
    progress(f"Classified {len(classified)} messages. Generating {len(selected)} draft replies...")
    selected_rows = classified[classified["message_id"].isin(selected)]
    rows = list(selected_rows[["message_id", "intent", "message"]].itertuples(index=False, name=None))
    replies, reply_errors = generate_replies(rows, policy, reply_tpl, ctx, settings.max_workers, progress)

    df = df.assign(draft_reply=df["message_id"].map(replies).fillna(""))
    outputs = write_outputs(df, settings.output_dir)

    cost = estimate_cost_per_1000(usage, n, settings.input_price_per_million, settings.output_price_per_million)
    cost_note = (
        "Pricing not configured; set INPUT_PRICE_PER_MILLION and OUTPUT_PRICE_PER_MILLION to estimate cost."
        if cost is None else
        "Computed from measured token usage scaled to 1,000 messages, using the configured prices."
    )

    report = RunReport(
        total_messages=n,
        classified=len(classified),
        replies_generated=len(replies),
        classification_errors=cls.errors,
        reply_errors=reply_errors,
        usage=usage.snapshot(),
        cost_per_1000_messages_usd=cost,
        cost_note=cost_note,
        outputs={k: str(v) for k, v in outputs.items()},
    )
    report_path = settings.output_dir / RUN_REPORT_NAME
    report_path.write_text(json.dumps(asdict(report), indent=2, ensure_ascii=False), encoding="utf-8")
    report.outputs["report"] = str(report_path)
    return report

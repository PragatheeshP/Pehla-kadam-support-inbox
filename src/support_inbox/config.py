"""Configuration loaded from environment variables and an optional .env file."""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

INTENTS: tuple[str, ...] = (
    "payment_failed",
    "refund_request",
    "certificate_not_received",
    "login_issue",
    "course_access",
    "price_question",
    "job_guarantee_question",
    "stop_messages",
)

# The specification requires replies "below 60 words", i.e. at most 59.
REPLY_MAX_WORDS: int = 59


@dataclass(frozen=True)
class Settings:
    """Immutable runtime settings. Pricing is None when not configured."""

    provider: str
    model: str
    api_key: str | None
    batch_size: int
    max_workers: int
    max_retries: int
    retry_backoff_seconds: float
    reply_count: int
    input_csv: Path
    policy_path: Path
    prompts_dir: Path
    output_dir: Path
    cache_path: Path
    input_price_per_million: float | None
    output_price_per_million: float | None


def _env_int(name: str, default: int) -> int:
    raw = os.environ.get(name, "").strip()
    return int(raw) if raw else default


def _env_float(name: str, default: float) -> float:
    raw = os.environ.get(name, "").strip()
    return float(raw) if raw else default


def _env_float_optional(name: str) -> float | None:
    raw = os.environ.get(name, "").strip()
    return float(raw) if raw else None


def load_settings(env_file: str | None = ".env") -> Settings:
    """Build Settings from the environment, loading `env_file` first if it exists."""
    if env_file and Path(env_file).exists():
        load_dotenv(env_file)
    env = os.environ.get
    return Settings(
        provider=env("LLM_PROVIDER", "gemini").strip().lower(),
        model=env("LLM_MODEL", "gemini-2.5-flash").strip(),
        api_key=(env("GEMINI_API_KEY") or "").strip() or None,
        batch_size=_env_int("BATCH_SIZE", 20),
        max_workers=_env_int("MAX_WORKERS", 4),
        max_retries=_env_int("MAX_RETRIES", 2),
        retry_backoff_seconds=_env_float("RETRY_BACKOFF_SECONDS", 2.0),
        reply_count=_env_int("REPLY_COUNT", 10),
        input_csv=Path(env("INPUT_CSV", "data/support_messages_200.csv")),
        policy_path=Path(env("POLICY_PATH", "data/reply_policy.txt")),
        prompts_dir=Path(env("PROMPTS_DIR", "prompts")),
        output_dir=Path(env("OUTPUT_DIR", "outputs")),
        cache_path=Path(env("CACHE_PATH", ".cache/llm_cache.json")),
        input_price_per_million=_env_float_optional("INPUT_PRICE_PER_MILLION"),
        output_price_per_million=_env_float_optional("OUTPUT_PRICE_PER_MILLION"),
    )

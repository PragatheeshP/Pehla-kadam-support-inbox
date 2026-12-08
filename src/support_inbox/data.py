"""Input loading and validation for the message CSV and the reply policy."""
from __future__ import annotations

from pathlib import Path

import pandas as pd

REQUIRED_COLUMNS: tuple[str, ...] = ("message_id", "received_at", "message")


class InputValidationError(ValueError):
    """Raised when the input CSV or the policy file cannot be processed safely."""


def load_messages(path: Path) -> pd.DataFrame:
    """Load messages as strings (preserving IDs such as '007') and validate them.

    Returns a DataFrame with columns `message_id` and `message` only.
    `received_at` is intentionally dropped, as the output must not contain it.
    """
    if not path.exists():
        raise InputValidationError(f"Input CSV not found: {path}")

    df = pd.read_csv(path, dtype=str, keep_default_na=False)

    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        raise InputValidationError(f"Missing required columns: {missing}")

    df = df[["message_id", "message"]].copy()

    problems: list[str] = []
    blank_ids = df.loc[df["message_id"].str.strip() == "", "message_id"].index.tolist()
    if blank_ids:
        problems.append(f"blank message_id at row indices {blank_ids[:10]}")

    dupes = df.loc[df["message_id"].duplicated(keep=False), "message_id"].unique().tolist()
    if dupes:
        problems.append(f"duplicate message_id values: {dupes[:10]}")

    empty_text = df.loc[df["message"].str.strip() == "", "message_id"].tolist()
    if empty_text:
        problems.append(f"empty message text for message_id values: {empty_text[:10]}")

    if problems:
        raise InputValidationError("; ".join(problems))

    df["message"] = df["message"].str.strip()
    return df.reset_index(drop=True)


def load_policy(path: Path) -> str:
    """Load the reply policy text, which is the only source of company policy."""
    if not path.exists():
        raise InputValidationError(f"Policy file not found: {path}")
    text = path.read_text(encoding="utf-8").strip()
    if not text:
        raise InputValidationError(f"Policy file is empty: {path}")
    return text


def read_template(path: Path) -> str:
    """Read a prompt template. Templates are kept in files so they can be edited without code changes."""
    if not path.exists():
        raise InputValidationError(f"Prompt template not found: {path}")
    return path.read_text(encoding="utf-8")

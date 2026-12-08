"""Write the required output files: CSV and XLSX, each with exactly three columns."""
from __future__ import annotations

from pathlib import Path

import pandas as pd

OUTPUT_COLUMNS: tuple[str, ...] = ("message_id", "intent", "draft_reply")
CSV_NAME = "support_inbox_output.csv"
XLSX_NAME = "support_inbox_output.xlsx"


def build_output_frame(df: pd.DataFrame) -> pd.DataFrame:
    missing = [c for c in OUTPUT_COLUMNS if c not in df.columns]
    if missing:
        raise ValueError(f"Cannot export; missing columns: {missing}")
    return df[list(OUTPUT_COLUMNS)].reset_index(drop=True)


def write_outputs(df: pd.DataFrame, output_dir: Path) -> dict[str, Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    out = build_output_frame(df)
    csv_path = output_dir / CSV_NAME
    xlsx_path = output_dir / XLSX_NAME
    out.to_csv(csv_path, index=False, encoding="utf-8")
    out.to_excel(xlsx_path, index=False, sheet_name="support_inbox", engine="openpyxl")
    return {"csv": csv_path, "xlsx": xlsx_path}

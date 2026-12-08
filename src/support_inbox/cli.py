"""Command-line interface."""
from __future__ import annotations

import argparse
import dataclasses
import logging
import sys
from pathlib import Path

from .config import load_settings
from .data import InputValidationError, load_messages, load_policy, read_template
from .llm import create_client
from .pipeline import run_pipeline


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="support_inbox", description="Classify support messages and draft replies.")
    parser.add_argument("--env-file", default=".env", help="Path to .env file (default: .env)")
    parser.add_argument("--input", type=Path, help="Override INPUT_CSV")
    parser.add_argument("--policy", type=Path, help="Override POLICY_PATH")
    parser.add_argument("--output-dir", type=Path, help="Override OUTPUT_DIR")
    parser.add_argument("--validate-only", action="store_true",
                        help="Check inputs and prompt templates without calling the API")
    parser.add_argument("-v", "--verbose", action="store_true", help="Enable debug logging")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    logging.basicConfig(level=logging.DEBUG if args.verbose else logging.WARNING,
                        format="%(levelname)s %(name)s: %(message)s")

    settings = load_settings(args.env_file)
    overrides = {}
    if args.input:
        overrides["input_csv"] = args.input
    if args.policy:
        overrides["policy_path"] = args.policy
    if args.output_dir:
        overrides["output_dir"] = args.output_dir
    settings = dataclasses.replace(settings, **overrides)

    try:
        if args.validate_only:
            df = load_messages(settings.input_csv)
            load_policy(settings.policy_path)
            read_template(settings.prompts_dir / "classify_prompt.txt")
            read_template(settings.prompts_dir / "reply_prompt.txt")
            print(f"Validation passed: {len(df)} messages, policy and prompts loaded. No API calls made.")
            return 0
        create_client(settings)  # fail fast on missing key or unsupported provider
        report = run_pipeline(settings)
    except (InputValidationError, RuntimeError, NotImplementedError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    print("\n=== Run summary ===")
    print(f"Messages in input:        {report.total_messages}")
    print(f"Messages classified:      {report.classified}")
    print(f"Draft replies generated:  {report.replies_generated}")
    print(f"Classification errors:    {len(report.classification_errors)}")
    print(f"Reply errors:             {len(report.reply_errors)}")
    for mid, err in {**report.classification_errors, **report.reply_errors}.items():
        print(f"  - {mid}: {err}")
    print(f"API calls (measured):     {report.usage.get('api_calls')}")
    print(f"Cache hits (no API call): {report.usage.get('cache_hits')}")
    print(f"Tokens in / out:          {report.usage.get('input_tokens')} / {report.usage.get('output_tokens')}")
    if report.cost_per_1000_messages_usd is None:
        print(f"Estimated cost / 1,000:   not available. {report.cost_note}")
    else:
        print(f"Estimated cost / 1,000:   USD {report.cost_per_1000_messages_usd:.4f}. {report.cost_note}")
    print("Output files:")
    for name, path in report.outputs.items():
        print(f"  {name}: {path}")
    return 1 if report.has_errors else 0


if __name__ == "__main__":
    sys.exit(main())

"""CLI: content-pipeline ideas.json --start 2026-12-24 --per-day 1 --format csv"""
from __future__ import annotations

import argparse
import sys
from datetime import date
from pathlib import Path

from .pipeline import load_ideas, run_pipeline, to_csv, to_json


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="content-pipeline",
        description="Turn raw content ideas into a scored, scheduled posting plan.",
    )
    parser.add_argument("input", help="Ideas file: .json (list of objects) or .txt (one idea per line)")
    parser.add_argument("--start", default=date.today().isoformat(),
                        help="First publish date, YYYY-MM-DD (default: today)")
    parser.add_argument("--per-day", type=int, default=1, help="Posts per day (default: 1)")
    parser.add_argument("--format", choices=["json", "csv"], default="json")
    parser.add_argument("--out", help="Write output to this file instead of stdout")
    args = parser.parse_args(argv)

    path = Path(args.input)
    if not path.exists():
        print(f"error: input file not found: {path}", file=sys.stderr)
        return 2
    fmt = "json" if path.suffix.lower() == ".json" else "text"
    try:
        ideas = load_ideas(path.read_text(encoding="utf-8"), fmt)
        plan = run_pipeline(ideas, date.fromisoformat(args.start), args.per_day)
    except (ValueError, KeyError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    output = to_json(plan) if args.format == "json" else to_csv(plan)
    if args.out:
        Path(args.out).write_text(output + "\n", encoding="utf-8")
        print(f"Wrote {len(plan)} scheduled posts to {args.out}", file=sys.stderr)
    else:
        print(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

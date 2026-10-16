"""Command-line entry point for a single, scope-guarded Hunter URL run."""
from __future__ import annotations

import argparse
import asyncio
import json
import sys
from pathlib import Path

from app.hunter.agent_loop import ScopeDeniedError, run


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m app.hunter_cli",
        description="Run Hunter reconnaissance and candidate scanning against one web URL.",
    )
    parser.add_argument("--url", required=True, help="HTTP(S) URL to assess.")
    parser.add_argument(
        "--out-dir",
        default="reports/hunter",
        help="Directory for the standalone Hunter JSON report (default: reports/hunter).",
    )
    return parser


def _write_summary(out_dir: str, summary: dict) -> None:
    path = Path(out_dir) / "hunter-summary.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(summary, indent=2, sort_keys=True, default=str), encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        summary = asyncio.run(run(args.url, out_dir=args.out_dir, detailed=True))
    except ScopeDeniedError as exc:
        denial = {
            "url": args.url,
            "status": "scope_denied",
            "error": str(exc),
            "phases_completed": [],
            "tools_run": [],
            "candidate_count": 0,
            "confirmed_count": 0,
            "per_phase_receipts": {},
            "report_path": None,
        }
        _write_summary(args.out_dir, denial)
        print(json.dumps(denial, sort_keys=True))
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    except Exception as exc:
        print(f"ERROR: Hunter failed: {exc}", file=sys.stderr)
        return 1

    _write_summary(args.out_dir, summary)
    print(json.dumps(summary, indent=2, sort_keys=True, default=str))
    return 1 if summary.get("status") == "blocked" else 0


if __name__ == "__main__":
    sys.exit(main())

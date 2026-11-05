"""CLI entry point for the Epimetheus Red end-to-end lifecycle.

Usage:
    python -m app.lifecycle_cli --repo PATH [--url URL] [--mcp-cmd 'node dist/index.js /allowed']
        [--trace FILE] [--db-path DB] [--out-dir DIR]

Runs Discover → Attack → Verify → Fix → Retest → Prove → Watch and prints a
stage summary table plus the artifact paths.

AI-mode policy (hard rule): a --repo scan requires GUARDIANT_ENABLE_AI=1 in
the environment; the CLI fails fast with a clear message otherwise.
"""
from __future__ import annotations

import argparse
import asyncio
import os
import sys
from typing import Any

try:
    from app.lifecycle import AIModePolicyError, run_lifecycle
except ImportError:  # pragma: no cover - flat-package fallback
    from lifecycle import AIModePolicyError, run_lifecycle

STAGES = ("discover", "attack", "verify", "fix", "retest", "prove", "watch")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m app.lifecycle_cli",
        description="Epimetheus Red lifecycle — Discover, Attack, Verify, Fix, Retest, Prove, Watch.",
    )
    parser.add_argument("--repo", help="Path to the target repository (read access).")
    parser.add_argument("--url", dest="endpoint_url", help="Staging endpoint URL (HTTP MCP endpoint if it ends in /mcp or /sse).")
    parser.add_argument("--mcp-cmd", dest="mcp_cmd", help="stdio MCP/agent command, e.g. 'node dist/index.js /allowed'.")
    parser.add_argument("--trace", help="Path to an agent trace file (JSON or JSONL) for Agentyc replay.")
    parser.add_argument("--db-path", dest="db_path", default=None, help="SQLite graph store path (default: platform data/epimetheus.db).")
    parser.add_argument("--out-dir", dest="out_dir", default="reports/lifecycle", help="Directory for lifecycle artifacts.")
    parser.add_argument("--preflight", dest="preflight", action="append", default=[],
                        help="Preflight evidence as key=value; repeat for each gate. "
                             "Required: signed_roe, scope_defined, out_of_scope_ack, "
                             "data_handling, point_of_contact, emergency_stop.")
    return parser


def _engagement_config(preflight: list[str]) -> dict[str, Any]:
    evidence: dict[str, Any] = {}
    for item in preflight:
        key, separator, value = item.partition("=")
        key = key.strip()
        if not separator or not key:
            raise SystemExit(f"invalid preflight evidence '{item}'; use key=value")
        evidence[key] = value.strip()
    return {"preflight": evidence}


def _stage_line(bundle: dict[str, Any], stage: str) -> str:
    st = bundle.get("stages", {}).get(stage, {})
    status = str(st.get("status", "n/a"))
    detail = ""
    if stage == "attack":
        detail = f"{st.get('findings_total', 0)} findings, engines: {', '.join(st.get('engines_run', []) or ['none'])}"
    elif stage == "verify":
        c = st.get("counts", {})
        detail = f"confirmed={c.get('confirmed', 0)} needs_review={c.get('needs_review', 0)} suspected_fp={c.get('suspected_fp', 0)}"
    elif stage == "fix":
        detail = f"{len(st.get('guidance', []))} remediation plans"
    elif stage == "retest":
        detail = st.get("reason", "") or f"{st.get('retested', 0)} retested"
    elif stage == "prove":
        detail = f"{len(st.get('evidence_graph', {}).get('nodes', []))} nodes in evidence graph"
    elif stage == "watch":
        detail = f"posture {st.get('posture_score', '?')}/100 baseline {st.get('baseline_campaign_id', '?')}"
    return f"  {stage:<10} {status:<12} {detail}".rstrip()


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if not any([args.repo, args.endpoint_url, args.mcp_cmd, args.trace]):
        parser.error("provide at least one of --repo, --url, --mcp-cmd, or --trace")

    # Fail-fast AI-mode policy before doing any work.
    if args.repo and os.environ.get("GUARDIANT_ENABLE_AI", "") != "1":
        print(
            "ERROR: AI-mode policy — repo scans must run Guardiant in AI-agent mode.\n"
            "Set GUARDIANT_ENABLE_AI=1 (with GUARDIANT_AI_PROVIDER / OPENAI_BASE_URL /\n"
            "OPENAI_API_KEY / OPENAI_MODEL) and re-run. A static-only run is not\n"
            "accepted as product output.",
            file=sys.stderr,
        )
        return 2

    mcp_command = args.mcp_cmd.split() if args.mcp_cmd else None

    try:
        bundle = asyncio.run(
            run_lifecycle(
                repo_path=args.repo,
                endpoint_url=args.endpoint_url,
                mcp_command=mcp_command,
                trace_file=args.trace,
                db_path=args.db_path,
                out_dir=args.out_dir,
                engagement_config=_engagement_config(args.preflight),
            )
        )
    except AIModePolicyError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    print()
    print("Epimetheus Red — Lifecycle")
    print("=" * 72)
    print(f"  lifecycle_id  {bundle['lifecycle_id']}")
    print(f"  campaign_id   {bundle.get('campaign_id', '')}")
    if bundle.get("preflight") == "blocked":
        print(f"  PREFLIGHT     blocked: {', '.join(bundle.get('blocking', []))}")
        return 3
    print(f"  target types  {', '.join(bundle['target_profile'].get('types', [])) or 'none'}")
    print(f"  engines       {', '.join(bundle['target_profile'].get('engines', {}).keys()) or 'none'}")
    if bundle.get("degraded"):
        print(f"  DEGRADED      {'; '.join(bundle.get('degraded_reasons', []))}")
    print("-" * 72)
    for stage in STAGES:
        print(_stage_line(bundle, stage))
    print("-" * 72)
    print(f"  confirmed findings in client bundle: {len(bundle.get('confirmed_findings', []))}")
    print("  artifacts:")
    for name, path in bundle.get("artifacts", {}).items():
        print(f"    {name:<24} {path}")
    print()
    return 0


if __name__ == "__main__":
    sys.exit(main())

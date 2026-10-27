"""CLI entry point for Epimetheus Red Engagement Orchestrator.

Usage:
    python -m app.engagement run <repo> --client NAME [--output-dir DIR] [--db-path DB]
    python -m app.engagement retest <id> <fixed_repo> [--output-dir DIR] [--db-path DB]
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from app.engagement.orchestrator import retest_engagement, run_engagement
from app.report.generator import CampaignNotPublishable


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m app.engagement",
        description="Epimetheus Red Engagement Orchestrator CLI — end-to-end security assessment loop",
    )
    subparsers = parser.add_subparsers(dest="command", required=True, help="Command to execute")

    # Command: run
    run_parser = subparsers.add_parser("run", help="Run an end-to-end assessment engagement")
    run_parser.add_argument("repo", help="Target repository path")
    run_parser.add_argument(
        "--client",
        "-c",
        required=True,
        help="Client or engagement name (e.g. 'Acme')",
    )
    run_parser.add_argument(
        "--output-dir",
        "-o",
        default=None,
        help="Directory to save generated reports and trust centers (default: ./reports)",
    )
    run_parser.add_argument(
        "--db-path",
        default=None,
        help="Path to SQLite graph database (default: platform data store)",
    )
    run_parser.add_argument(
        "--require-authorization",
        action="store_true",
        default=False,
        help="Enforce pre-flight authorization gates before scanning",
    )
    run_parser.add_argument(
        "--auth-evidence",
        action="append",
        metavar="KEY=VALUE",
        default=[],
        help="Supply evidence for a pre-flight gate (repeatable, e.g. --auth-evidence signed_roe='RoE v1 signed 2026-01-15')",
    )

    # Command: retest
    retest_parser = subparsers.add_parser(
        "retest",
        help="Retest engagement against a patched/hardened target repository",
    )
    retest_parser.add_argument("id", help="Engagement ID from a previous baseline run")
    retest_parser.add_argument("fixed_repo", help="Path to patched repository")
    retest_parser.add_argument(
        "--output-dir",
        "-o",
        default=None,
        help="Directory to save generated reports (default: original report dir)",
    )
    retest_parser.add_argument(
        "--db-path",
        default=None,
        help="Path to SQLite graph database (default: platform data store)",
    )

    args = parser.parse_args(argv)

    if args.command == "run":
        # Build engagement_config with preflight evidence if authorization required
        engagement_config = None
        if args.require_authorization:
            evidence = {}
            for item in args.auth_evidence:
                if "=" not in item:
                    print(f"ERROR: --auth-evidence must be KEY=VALUE, got: {item}", file=sys.stderr)
                    return 1
                k, v = item.split("=", 1)
                evidence[k] = v
            engagement_config = {"preflight": evidence}

        try:
            res = run_engagement(
                repo_path=args.repo,
                client_name=args.client,
                output_dir=args.output_dir,
                path=args.db_path,
                engagement_config=engagement_config,
            )
        except CampaignNotPublishable as blocked:
            # A blocked campaign must never end in an ENGAGEMENT COMPLETE line:
            # fail loudly with the blocking reason instead.
            print("PUBLICATION BLOCKED", file=sys.stderr)
            print(f"Reason: {blocked.reason}", file=sys.stderr)
            for detail in blocked.details:
                print(f"  - {detail}", file=sys.stderr)
            return 1

        if res.get("status") == "blocked_preflight":
            print("\nPRE-FLIGHT AUTHORIZATION FAILED", file=sys.stderr)
            print("Blocking gates:", file=sys.stderr)
            for gate_key in res["blocking"]:
                print(f"  - {gate_key}", file=sys.stderr)
            return 1

        print("\n" + "=" * 60)
        print(f"ENGAGEMENT COMPLETE: {res['engagement_id']}")
        print("=" * 60)
        print(f"Client:       {res.get('client', args.client)}")
        print(f"Campaign ID:  {res['campaign_id']}")
        print(f"Findings:     {res['findings']}")
        print(f"Posture:      {res['posture']}/100")
        print(f"Report:       {res['report_path']}")
        print(f"Trust Center: {res['trust_path']}")
        print("=" * 60)
        return 0

    elif args.command == "retest":
        res = retest_engagement(
            engagement_id=args.id,
            fixed_repo_path=args.fixed_repo,
            output_dir=args.output_dir,
            path=args.db_path,
        )
        print("\n" + "=" * 60)
        print(f"RETEST COMPLETE: {res['engagement_id']}")
        print("=" * 60)
        print(f"Baseline Campaign:  {res['baseline_campaign_id']}")
        print(f"Candidate Campaign: {res['candidate_campaign_id']}")
        print(f"Resolved Findings:  {res['resolved_count']}")
        print(f"Posture Delta:      +{res['posture_delta']}")
        print(f"Verdict:            {res['verdict']}")
        print(f"Updated Report:     {res['report_path']}")
        print(f"Updated Trust:      {res['trust_path']}")
        print("=" * 60)
        return 0

    return 1


if __name__ == "__main__":
    sys.exit(main())

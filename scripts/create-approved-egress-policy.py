#!/usr/bin/env python3
"""Create a short-lived approved-egress policy for one operator sandbox."""
from __future__ import annotations

import argparse
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Create the policy consumed by ER_EXECUTION_MODE=approved_egress. "
            "Run this only after provisioning the named disposable sandbox and "
            "its external firewall/proxy."
        )
    )
    parser.add_argument("--sandbox-id", required=True)
    parser.add_argument("--approved-by", required=True)
    parser.add_argument("--target-host", action="append", default=[])
    parser.add_argument("--provider-host", action="append", required=True)
    parser.add_argument(
        "--network-control",
        choices=("external_firewall",),
        required=True,
    )
    parser.add_argument(
        "--network-control-id",
        required=True,
        help="Firewall ruleset/change identifier proving the allowlist was applied",
    )
    parser.add_argument("--hours", type=float, default=8.0)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    if not 0 < args.hours <= 24:
        parser.error("--hours must be greater than 0 and at most 24")
    if args.output.exists() and not args.force:
        parser.error(f"refusing to overwrite {args.output}; pass --force")
    document = {
        "version": 1,
        "disposable_sandbox": True,
        "network_control": args.network_control,
        "network_control_id": args.network_control_id,
        "sandbox_id": args.sandbox_id,
        "approved_by": args.approved_by,
        "issued_at": datetime.now(timezone.utc).isoformat(),
        "expires_at": (
            datetime.now(timezone.utc) + timedelta(hours=args.hours)
        ).isoformat(),
        "target_hosts": sorted(set(args.target_host)),
        "provider_hosts": sorted(set(args.provider_host)),
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(document, indent=2) + "\n", encoding="utf-8")
    os.chmod(args.output, 0o600)
    print(args.output.resolve())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

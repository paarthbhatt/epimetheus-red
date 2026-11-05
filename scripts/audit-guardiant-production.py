#!/usr/bin/env python3
"""Fail on unreviewed high/critical Guardiant production advisories.

Guardiant is an independently versioned submodule. Two current runtime alerts
cannot be repaired safely from the root repository: one requires the upstream
Zod 4 migration, and one is in opt-in PostHog telemetry that the platform does
not expose to workers. Their short-lived exceptions are explicit and expire;
every other high/critical production advisory fails this gate.
"""
from __future__ import annotations

import json
import subprocess
import sys
from datetime import date
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
GUARDIANT = ROOT / "engines" / "Guardiant"
SEVERITY = {"info": 0, "low": 1, "moderate": 2, "high": 3, "critical": 4}
ACCEPTED = {
    "GHSA-mrhx-c7xc-m3w5": date(2026, 12, 1),  # Zod 3 -> 4 migration
    "GHSA-mrwp-f3q8-3g9p": date(2026, 11, 17),  # inert PostHog-only path
}


def main() -> int:
    result = subprocess.run(
        ["pnpm", "audit", "--prod", "--json"],
        cwd=GUARDIANT,
        capture_output=True,
        text=True,
        check=False,
    )
    try:
        report = json.loads(result.stdout)
    except json.JSONDecodeError:
        print("Guardiant audit did not return valid JSON", file=sys.stderr)
        if result.stderr:
            print(result.stderr.strip(), file=sys.stderr)
        return 2
    advisories = report.get("advisories")
    if not isinstance(advisories, dict):
        print("Guardiant audit report has no advisory map", file=sys.stderr)
        return 2

    today = date.today()
    blocking: list[str] = []
    accepted: list[str] = []
    for advisory in advisories.values():
        if not isinstance(advisory, dict):
            blocking.append("malformed advisory")
            continue
        severity = str(advisory.get("severity") or "").lower()
        if SEVERITY.get(severity, 99) < SEVERITY["high"]:
            continue
        ghsa = str(advisory.get("github_advisory_id") or "unknown")
        dependency = str(advisory.get("module_name") or "unknown")
        expiry = ACCEPTED.get(ghsa)
        label = f"{ghsa} ({severity}, {dependency})"
        if expiry is not None and today <= expiry:
            accepted.append(f"{label}, accepted through {expiry.isoformat()}")
        else:
            suffix = f", exception expired {expiry.isoformat()}" if expiry else ""
            blocking.append(label + suffix)

    for item in accepted:
        print(f"RISK-ACCEPTED: {item}")
    if blocking:
        print("Unaccepted Guardiant production advisories:", file=sys.stderr)
        for item in blocking:
            print(f"- {item}", file=sys.stderr)
        return 1
    print("Guardiant production dependency gate passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

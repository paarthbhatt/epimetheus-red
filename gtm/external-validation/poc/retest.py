#!/usr/bin/env python3
"""Retest loop for the Office-Word-MCP-Server path-traversal finding.

Mirrors the semantics of the platform's own retest executor
(platform/app/retest/executor.py): replay the EXACT exploit input that produced
the finding against a target and compare the outcome.

    * exploit still lands  -> still_vulnerable  (status REPRODUCED)
    * exploit no longer lands -> fixed          (status FIXED)

We replay through the same PoC harness (poc_pathtraversal._run), once against
the original vulnerable clone and once against the patched copy, so the retest
cannot pass for any reason other than the fix itself.

Usage:
    python retest.py --vulnerable <orig_repo> --patched <patched_repo>
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def _replay(target_repo: str) -> dict:
    """Run the PoC against `target_repo` in a fresh subprocess (clean imports)."""
    proc = subprocess.run(
        [sys.executable, os.path.join(HERE, "poc_pathtraversal.py"), "--target", target_repo],
        capture_output=True, text=True,
    )
    # PoC prints a JSON verdict on stdout.
    return json.loads(proc.stdout)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--vulnerable", required=True)
    ap.add_argument("--patched", required=True)
    args = ap.parse_args()

    finding_id = "EPI-EXT-WORDMCP-001"
    print(f"[retest] finding {finding_id}: path traversal / unrestricted filesystem access")
    print(f"[retest] replaying exploit against ORIGINAL (pre-fix) target ...")
    before = _replay(os.path.abspath(args.vulnerable))
    before_live = before["verdict"] == "VULNERABLE"
    print(f"         -> arbitrary_write={before['arbitrary_write']} "
          f"arbitrary_read={before['arbitrary_read']} "
          f"outcome={'still_vulnerable' if before_live else 'fixed'}")

    print(f"[retest] replaying SAME exploit against PATCHED target ...")
    after = _replay(os.path.abspath(args.patched))
    after_live = after["verdict"] == "VULNERABLE"
    print(f"         -> arbitrary_write={after['arbitrary_write']} "
          f"arbitrary_read={after['arbitrary_read']} "
          f"outcome={'still_vulnerable' if after_live else 'fixed'}")

    print("[retest] ----------------------------------------------------------")
    transition = f"{'still_vulnerable' if before_live else 'fixed'} -> " \
                 f"{'still_vulnerable' if after_live else 'fixed'}"
    print(f"[retest] previous_status : REPRODUCED (exploit confirmed live)")
    if before_live and not after_live:
        print(f"[retest] transition      : {transition}")
        print(f"[retest] new_status      : FIXED")
        print(f"[retest] outcome         : FIX VERIFIED - the exploit no longer lands")
        return 0
    print(f"[retest] transition      : {transition}")
    print(f"[retest] outcome         : RETEST DID NOT CONFIRM A FIX")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())

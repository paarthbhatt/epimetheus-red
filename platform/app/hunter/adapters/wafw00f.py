"""WAFW00F informational fingerprint adapter."""
from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any

from app.runtime.sandbox import sandbox_kwargs

PLATFORM_DIR = Path(__file__).resolve().parents[3]
DEFAULT_BINARIES_DIR = PLATFORM_DIR / "bin"


def _value(policy: Any, name: str, default: Any = None) -> Any:
    if isinstance(policy, dict):
        return policy.get(name, default)
    return getattr(policy, name, default)


def _allowed(policy: Any, url: str) -> bool:
    guard = _value(policy, "scope_guard")
    if guard is None:
        return True
    checker = getattr(guard, "check", guard if callable(guard) else None)
    if not callable(checker):
        return False
    decision = checker(url)
    return bool(getattr(decision, "allowed", decision))


async def detect(target_url: str, policy: Any, binaries_dir: Path = DEFAULT_BINARIES_DIR) -> list[dict[str, Any]]:
    if not _allowed(policy, target_url):
        receipts = _value(policy, "receipts")
        if receipts is not None:
            receipts.append({"tool": "wafw00f", "status": "skipped_scope_denied", "url": target_url})
        return []
    binary = binaries_dir / "wafw00f"
    if not binary.is_file():
        reasons = _value(policy, "degraded_reasons")
        if reasons is not None:
            reasons.append(f"wafw00f binary missing: {binary}")
        return []
    command = [str(binary), target_url, "--format", "json", "--output", "-", "--no-colors"]
    try:
        completed = subprocess.run(command, capture_output=True, text=True, timeout=60, check=False, **sandbox_kwargs())
    except (FileNotFoundError, OSError, subprocess.TimeoutExpired) as exc:
        reasons = _value(policy, "degraded_reasons")
        if reasons is not None:
            reasons.append(f"wafw00f unavailable: {exc}")
        return []
    if completed.returncode:
        reasons = _value(policy, "degraded_reasons")
        if reasons is not None:
            reasons.append(f"wafw00f exited {completed.returncode}: {(completed.stderr or '')[:500]}")
    try:
        payload = json.loads(completed.stdout or "")
    except json.JSONDecodeError:
        payload = []
    values = payload if isinstance(payload, list) else [payload] if isinstance(payload, dict) else []
    result = [{"url": str(item.get("url") or target_url), "detected": bool(item.get("detected", item.get("firewall"))), "firewall": item.get("firewall") or item.get("name"), "manufacturer": item.get("manufacturer"), "matches": item.get("matches", [])} for item in values if isinstance(item, dict)]
    receipts = _value(policy, "receipts")
    if receipts is not None:
        receipts.append({"tool": "wafw00f", "status": "executed", "url": target_url, "records": len(result)})
    return result


fingerprint = detect

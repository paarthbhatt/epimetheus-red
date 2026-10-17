"""Policy-gated, single-threaded Gobuster directory enumeration."""
from __future__ import annotations

import re
import subprocess
from pathlib import Path
from typing import Any

from app.runtime.sandbox import sandbox_kwargs

PLATFORM_DIR = Path(__file__).resolve().parents[3]
DEFAULT_BINARIES_DIR = PLATFORM_DIR / "bin"
_LINE = re.compile(r"^(?P<url>\S+)\s+\(Status:\s*(?P<status>\d+)\)\s*\[Size:\s*(?P<size>\d+)\]")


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


async def enumerate(target_url: str, policy: Any, binaries_dir: Path = DEFAULT_BINARIES_DIR) -> list[dict[str, Any]]:
    if not bool(_value(policy, "fuzz", False)):
        receipts = _value(policy, "receipts")
        if receipts is not None:
            receipts.append({"tool": "gobuster", "status": "skipped_policy_fuzz_off", "url": target_url})
        return []
    if not _allowed(policy, target_url):
        receipts = _value(policy, "receipts")
        if receipts is not None:
            receipts.append({"tool": "gobuster", "status": "skipped_scope_denied", "url": target_url})
        return []
    wordlist = _value(policy, "gobuster_wordlist", _value(policy, "wordlist"))
    if not wordlist:
        reasons = _value(policy, "degraded_reasons")
        if reasons is not None:
            reasons.append("gobuster wordlist missing; fuzz policy enabled but no local wordlist supplied")
        return []
    binary = binaries_dir / "gobuster"
    if not binary.is_file():
        reasons = _value(policy, "degraded_reasons")
        if reasons is not None:
            reasons.append(f"gobuster binary missing: {binary}")
        return []
    command = [str(binary), "dir", "--url", target_url, "--wordlist", str(wordlist), "--quiet", "--no-progress", "--no-color", "--expanded", "--threads", "1", "--delay", f"{_value(policy, 'gobuster_delay_ms', 1000)}ms"]
    try:
        completed = subprocess.run(command, capture_output=True, text=True, timeout=120, check=False, **sandbox_kwargs())
    except (FileNotFoundError, OSError, subprocess.TimeoutExpired) as exc:
        reasons = _value(policy, "degraded_reasons")
        if reasons is not None:
            reasons.append(f"gobuster unavailable: {exc}")
        return []
    result: list[dict[str, Any]] = []
    for line in (completed.stdout or "").splitlines():
        match = _LINE.search(line.strip())
        if not match or not _allowed(policy, match.group("url")):
            continue
        result.append({"url": match.group("url"), "status": int(match.group("status")), "size": int(match.group("size"))})
    if completed.returncode:
        reasons = _value(policy, "degraded_reasons")
        if reasons is not None:
            reasons.append(f"gobuster exited {completed.returncode}: {(completed.stderr or '')[:500]}")
    receipts = _value(policy, "receipts")
    if receipts is not None:
        receipts.append({"tool": "gobuster", "status": "executed", "url": target_url, "records": len(result)})
    return result


fuzz = enumerate

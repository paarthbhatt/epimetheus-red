"""Bounded Katana URL crawler adapter."""
from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

from app.runtime.sandbox import sandbox_kwargs

PLATFORM_DIR = Path(__file__).resolve().parents[3]
DEFAULT_BINARIES_DIR = PLATFORM_DIR / "bin"


def _value(policy: Any, name: str, default: Any = None) -> Any:
    if isinstance(policy, dict):
        return policy.get(name, default)
    return getattr(policy, name, default)


def _degraded(policy: Any, reason: str) -> None:
    reasons = _value(policy, "degraded_reasons")
    if reasons is not None and reason not in reasons:
        reasons.append(reason)


def _receipt(policy: Any, detail: dict[str, Any]) -> None:
    receipts = _value(policy, "receipts")
    if receipts is not None:
        receipts.append(detail)


def _allowed(policy: Any, url: str) -> bool:
    guard = _value(policy, "scope_guard")
    if guard is None:
        return True
    checker = getattr(guard, "check", guard if callable(guard) else None)
    if not callable(checker):
        return False
    decision = checker(url)
    return bool(getattr(decision, "allowed", decision))


def _urls(raw: dict[str, Any]) -> list[str]:
    request = raw.get("request") if isinstance(raw.get("request"), dict) else {}
    values = [raw.get("url"), raw.get("endpoint"), request.get("url"), request.get("endpoint")]
    return [str(value) for value in values if isinstance(value, str) and value]


async def crawl(target_url: str, policy: Any, binaries_dir: Path = DEFAULT_BINARIES_DIR) -> list[dict[str, Any]]:
    """Crawl at depth two, returning only unique in-scope URL records."""
    if not _allowed(policy, target_url):
        _receipt(policy, {"tool": "katana", "status": "skipped_scope_denied", "url": target_url})
        return []
    binary = binaries_dir / "katana"
    if not binary.is_file():
        _degraded(policy, f"katana binary missing: {binary}")
        return []
    command = [str(binary), "-u", target_url, "-d", "2", "-jc", "-kf", "all", "-jsonl", "-silent"]
    try:
        completed = subprocess.run(command, capture_output=True, text=True, timeout=120, check=False, **sandbox_kwargs())
    except (FileNotFoundError, OSError, subprocess.TimeoutExpired) as exc:
        _degraded(policy, f"katana unavailable: {exc}")
        return []
    if completed.returncode:
        _degraded(policy, f"katana exited {completed.returncode}: {(completed.stderr or '')[:500]}")
    result: list[dict[str, Any]] = []
    seen: set[str] = set()
    for line in (completed.stdout or "").splitlines():
        try:
            raw = json.loads(line)
        except json.JSONDecodeError:
            continue
        if not isinstance(raw, dict):
            continue
        for url in _urls(raw):
            parsed = urlsplit(url)
            if not parsed.scheme or not parsed.netloc or url in seen or not _allowed(policy, url):
                continue
            seen.add(url)
            result.append({"url": url, "method": raw.get("method"), "status": raw.get("status-code", raw.get("status"))})
            break
    _receipt(policy, {"tool": "katana", "status": "executed", "url": target_url, "records": len(result)})
    return result


crawl_url = crawl

"""Offline-safe httpx reconnaissance adapter."""
from __future__ import annotations

import json
import shutil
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


def _record_degraded(policy: Any, reason: str) -> None:
    recorder = _value(policy, "record_degraded")
    if callable(recorder):
        recorder(reason)
        return
    reasons = _value(policy, "degraded_reasons")
    if reasons is None:
        reasons = []
        if isinstance(policy, dict):
            policy["degraded_reasons"] = reasons
        else:
            try:
                setattr(policy, "degraded_reasons", reasons)
            except (AttributeError, TypeError):
                return
    if reason not in reasons:
        reasons.append(reason)


def _record_receipt(policy: Any, receipt: dict[str, Any]) -> None:
    recorder = _value(policy, "record_receipt")
    if callable(recorder):
        recorder(receipt)
        return
    receipts = _value(policy, "receipts")
    if receipts is None:
        receipts = []
        if isinstance(policy, dict):
            policy["receipts"] = receipts
        else:
            setattr(policy, "receipts", receipts)
    receipts.append(receipt)


def _scope_decision(policy: Any, target: str) -> tuple[bool, Any]:
    guard = _value(policy, "scope_guard")
    if guard is None:
        return True, True
    if callable(guard):
        result = guard(target)
        return bool(getattr(result, "allowed", result)), result
    for method_name in ("check", "allows", "is_allowed", "allow"):
        method = getattr(guard, method_name, None)
        if callable(method):
            result = method(target)
            if isinstance(result, dict):
                return bool(result.get("allowed", result.get("allow", False))), result
            return bool(getattr(result, "allowed", result)), result
    return False, False


def _map_result(raw: dict[str, Any]) -> dict[str, Any]:
    status = raw.get("status-code", raw.get("status_code", raw.get("status")))
    content_length = raw.get("content-length", raw.get("content_length"))
    technologies = raw.get("tech", raw.get("technologies", []))
    if isinstance(technologies, str):
        technologies = [technologies]
    if not isinstance(technologies, list):
        technologies = []
    try:
        status = int(status) if status is not None else None
    except (TypeError, ValueError):
        status = None
    try:
        content_length = int(content_length) if content_length is not None else None
    except (TypeError, ValueError):
        content_length = None
    return {
        "url": str(raw.get("url") or raw.get("input") or ""),
        "status": status,
        "title": str(raw.get("title") or ""),
        "tech": technologies,
        "content_length": content_length,
    }


async def probe(targets: list[str], policy: Any) -> list[dict[str, Any]]:
    """Probe only scope-approved URLs with httpx and parse JSONL output."""
    allowed: list[str] = []
    for target in targets:
        is_allowed, decision = _scope_decision(policy, target)
        if is_allowed:
            allowed.append(target)
        else:
            guard = _value(policy, "scope_guard")
            receipt_method = getattr(guard, "receipt", None)
            if callable(receipt_method):
                receipt = receipt_method(target, decision)
            else:
                receipt = {
                    "target": target,
                    "decision": "deny",
                    "reason": getattr(decision, "reason", "out of scope"),
                }
            _record_receipt(policy, receipt)
    if not allowed:
        return []

    binaries_dir = Path(_value(policy, "binaries_dir", DEFAULT_BINARIES_DIR))
    binary = binaries_dir / "httpx"
    results: list[dict[str, Any]] = []
    if not binary.is_file():
        path_binary = shutil.which("httpx")
        if path_binary:
            try:
                version_check = subprocess.run(
                    [path_binary, "-version"],
                    capture_output=True,
                    text=True,
                    timeout=10,
                    check=False,
                    **sandbox_kwargs(),
                )
            except (FileNotFoundError, OSError, subprocess.TimeoutExpired):
                version_check = None
            if version_check is not None and version_check.returncode == 0:
                binary = Path(path_binary)
            else:
                _record_degraded(policy, "httpx on PATH is not a compatible ProjectDiscovery binary")
                return results
        else:
            _record_degraded(policy, "httpx binary missing from platform/bin and PATH")
            return results

    command_base = [str(binary), "-json", "-silent", "-status-code", "-title", "-tech-detect", "-no-color"]
    try:
        completed = subprocess.run(
            [*command_base, *allowed],
            capture_output=True,
            text=True,
            timeout=120,
            check=False,
            **sandbox_kwargs(),
        )
    except (FileNotFoundError, OSError, subprocess.TimeoutExpired) as exc:
        _record_degraded(policy, f"httpx unavailable: {exc}")
        return results
    if getattr(completed, "returncode", 0):
        detail = str(
            getattr(completed, "stderr", "") or getattr(completed, "stdout", "") or ""
        ).strip()[:500]
        _record_degraded(
            policy,
            f"httpx exited {completed.returncode}" + (f": {detail}" if detail else ""),
        )
    for line in (completed.stdout or "").splitlines():
        raw_line = line.strip()
        if not raw_line:
            continue
        try:
            raw = json.loads(raw_line)
        except json.JSONDecodeError:
            continue
        if isinstance(raw, dict):
            results.append(_map_result(raw))
    return results

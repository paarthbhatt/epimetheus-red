"""Synchronous, bounded Dalfox XSS adapter."""
from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path
from typing import Any

from app.schema.models import Engine, Evidence, Finding, Severity
from app.runtime.sandbox import sandbox_kwargs

PLATFORM_DIR = Path(__file__).resolve().parents[3]
DEFAULT_BINARIES_DIR = PLATFORM_DIR / "bin"


def _value(policy: Any, name: str, default: Any = None) -> Any:
    if isinstance(policy, dict):
        return policy.get(name, default)
    return getattr(policy, name, default)


def _policy(ctx: Any) -> Any:
    return _value(ctx, "policy", ctx)


def _record(policy: Any, receipt: dict[str, Any]) -> None:
    receipts = _value(policy, "receipts")
    if receipts is not None:
        receipts.append(receipt)


def _allowed(policy: Any, url: str) -> bool:
    guard = _value(policy, "scope_guard")
    if guard is None:
        return True
    checker = getattr(guard, "check", guard if callable(guard) else None)
    if not callable(checker):
        return False
    decision = checker(url)
    return bool(getattr(decision, "allowed", decision))


def _severity(raw: dict[str, Any]) -> Severity:
    text = str(raw.get("type") or raw.get("severity") or "medium").lower()
    if "high" in text or "critical" in text:
        return Severity.HIGH
    if "low" in text or "info" in text:
        return Severity.LOW
    return Severity.MEDIUM


def scan(target_url: str, context_or_policy: Any, binaries_dir: Path = DEFAULT_BINARIES_DIR) -> list[Finding]:
    policy = _policy(context_or_policy)
    if not _allowed(policy, target_url):
        _record(policy, {"tool": "dalfox", "status": "skipped_scope_denied", "url": target_url})
        return []
    binary = binaries_dir / "dalfox"
    if not binary.is_file():
        reasons = _value(policy, "degraded_reasons")
        if reasons is not None:
            reasons.append(f"dalfox binary missing: {binary}")
        return []
    command = [str(binary), "scan", target_url, "--format", "jsonl", "--silence", "--no-color", "--rate-limit", str(_value(policy, "dalfox_rate_limit", 50)), "--timeout", str(_value(policy, "dalfox_timeout", 10)), "--scan-timeout", str(_value(policy, "dalfox_scan_timeout", 60))]
    try:
        completed = subprocess.run(command, capture_output=True, text=True, timeout=90, check=False, **sandbox_kwargs())
    except (FileNotFoundError, OSError, subprocess.TimeoutExpired) as exc:
        reasons = _value(policy, "degraded_reasons")
        if reasons is not None:
            reasons.append(f"dalfox unavailable: {exc}")
        return []
    if completed.returncode:
        reasons = _value(policy, "degraded_reasons")
        if reasons is not None:
            reasons.append(f"dalfox exited {completed.returncode}: {(completed.stderr or '')[:500]}")
    findings: list[Finding] = []
    for line in (completed.stdout or "").splitlines():
        try:
            raw = json.loads(line)
        except json.JSONDecodeError:
            continue
        if not isinstance(raw, dict):
            continue
        digest = hashlib.sha256(line.encode()).hexdigest()[:12]
        url = str(raw.get("url") or raw.get("target") or target_url)
        findings.append(Finding(finding_id=f"finding-dalfox-{digest}", engine=Engine.HUNTER, engine_finding_id=str(raw.get("type") or "xss"), severity=_severity(raw), title=f"Dalfox XSS candidate: {raw.get('type', 'reflected')}", description="Dalfox reported a bounded XSS candidate; verify before confirmation.", affected=[url], evidence=[Evidence(evidence_id=f"ev-dalfox-{digest}", kind="scan_output", engine=Engine.HUNTER, payload={"url": url, "param": raw.get("param"), "payload": "[REDACTED]"})], context={"dalfox": {"type": raw.get("type"), "param": raw.get("param")}}))
    _record(policy, {"tool": "dalfox", "status": "executed", "url": target_url, "findings": len(findings)})
    return findings


probe = scan

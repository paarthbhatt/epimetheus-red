"""Offline-safe Nuclei adapter for Hunter URL findings."""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
from pathlib import Path
from typing import Any

from app.schema.models import Engine, Evidence, Finding, Severity
from app.runtime.sandbox import sandbox_kwargs


PLATFORM_DIR = Path(__file__).resolve().parents[3]
DEFAULT_BINARIES_DIR = PLATFORM_DIR / "bin"
_SEVERITIES = {
    "critical": Severity.CRITICAL,
    "high": Severity.HIGH,
    "medium": Severity.MEDIUM,
    "low": Severity.LOW,
    "info": Severity.INFO,
}
_SECRET_PATTERNS = (
    (re.compile(r"(?i)(bearer\s+)[^\s,;]+"), r"\1[REDACTED]"),
    (re.compile(r"(?i)((?:password|token|secret|authorization)\s*[=:]\s*)[^\s,;]+"), r"\1[REDACTED]"),
    (re.compile(r"(?i)(api[_-]?key\s*[=:]\s*)[^\s,;]+"), r"\1[REDACTED]"),
    (re.compile(r"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b"), "[REDACTED]"),
)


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


def _sanitize_extract(value: Any) -> str:
    if isinstance(value, list):
        text = "\n".join(str(item) for item in value)
    elif isinstance(value, dict):
        text = json.dumps(value, sort_keys=True)
    else:
        text = str(value or "")
    for pattern, replacement in _SECRET_PATTERNS:
        text = pattern.sub(replacement, text)
    return text[:200]


def _safe_context_line(raw_line: str, raw: dict[str, Any]) -> str:
    """Keep the native line unless an extract needs secret redaction/truncation."""
    safe = dict(raw)
    changed = False
    for key in ("extract", "extracted-results", "extracted_results", "extractor-results"):
        if key not in raw:
            continue
        value = raw[key]
        if isinstance(value, list):
            original = "\n".join(str(item) for item in value)
        elif isinstance(value, dict):
            original = json.dumps(value, sort_keys=True)
        else:
            original = str(value or "")
        sanitized = _sanitize_extract(value)
        if sanitized != original or len(original) > 200:
            safe[key] = sanitized
            changed = True
    if not changed:
        return raw_line
    return json.dumps(safe, separators=(",", ":"), ensure_ascii=False)


def _allows_info(policy: Any) -> bool:
    value = _value(policy, "allow_info")
    if value is None:
        value = _value(policy, "include_info", _value(policy, "allow_info_severity", False))
    return bool(value)


def _map_line(raw: dict[str, Any], raw_line: str) -> Finding:
    info = raw.get("info") if isinstance(raw.get("info"), dict) else {}
    template_id = str(raw.get("template-id") or raw.get("template_id") or "nuclei")
    name = str(info.get("name") or raw.get("name") or template_id)
    severity = _SEVERITIES.get(str(info.get("severity") or raw.get("severity") or "info").lower(), Severity.INFO)
    matched_at = str(raw.get("matched-at") or raw.get("matched_at") or raw.get("url") or raw.get("host") or "")
    extract = raw.get("extract")
    if extract is None:
        extract = raw.get("extracted-results") or raw.get("extracted_results") or ""
    matcher_detail = raw.get("matcher-name") or raw.get("matcher_name") or raw.get("matcher")
    if not matcher_detail:
        matcher_detail = info.get("description") or info.get("name") or "Nuclei matcher hit"

    evidence_payload = {
        "curl-command": str(raw.get("curl-command") or raw.get("curl_command") or ""),
        "matched-at": matched_at,
        "extract": _sanitize_extract(extract),
    }
    digest = hashlib.sha256(raw_line.encode("utf-8")).hexdigest()[:12]
    evidence = Evidence(
        evidence_id=f"ev-nuclei-{digest}",
        kind="scan_output",
        engine=Engine.HUNTER,
        payload=evidence_payload,
    )
    return Finding(
        finding_id=f"finding-nuclei-{digest}",
        engine=Engine.HUNTER,
        engine_finding_id=template_id,
        severity=severity,
        title=f"{template_id}: {name}",
        description=str(matcher_detail),
        affected=[matched_at] if matched_at else [],
        evidence=[evidence],
        context={"nuclei": _safe_context_line(raw_line, raw)},
    )


def _command(target_url: str, policy: Any, binaries_dir: Path) -> list[str]:
    command = [
        str(binaries_dir / "nuclei"),
        "-u",
        target_url,
        "-jsonl",
        "-silent",
        "-etags",
        "dos,intrusive",
        "-ni",  # never phone out-of-band interactsh callbacks to third parties
        "-tags",
        "cve,exposure,misconfig,default-login,takeover",  # bounded, high-signal set
        "-timeout",
        "120",
        "-rate-limit",
        # Scanner rate is separate from the polite probe budget: a template sweep
        # needs real throughput or it never finishes (live regression 2026-10-15:
        # rate_limit=1 -> 600s budget exhausted with no result).
        str(_value(policy, "nuclei_rate_limit", 50)),
    ]
    if not _allows_info(policy):
        command.extend(["-exclude-severity", "info"])
    return command


async def scan(target_url: str, policy: Any, binaries_dir: Path = DEFAULT_BINARIES_DIR) -> list[Finding]:
    """Run Nuclei for one URL and map JSONL output into unified findings."""
    binary = binaries_dir / "nuclei"
    if not binary.is_file():
        _record_degraded(policy, f"Nuclei binary missing: {binary}")
        return []

    try:
        scan_timeout = int(float(_value(policy, "nuclei_timeout_s", 600)))
    except (TypeError, ValueError):
        scan_timeout = 600
    try:
        completed = subprocess.run(
            _command(target_url, policy, binaries_dir),
            capture_output=True,
            text=True,
            timeout=scan_timeout,
            check=False,
            **sandbox_kwargs(),
        )
    except (FileNotFoundError, OSError, subprocess.TimeoutExpired) as exc:
        _record_degraded(policy, f"Nuclei unavailable: {exc}")
        return []
    if getattr(completed, "returncode", 0):
        detail = str(
            getattr(completed, "stderr", "") or getattr(completed, "stdout", "") or ""
        ).strip()[:500]
        _record_degraded(
            policy,
            f"Nuclei exited {completed.returncode}" + (f": {detail}" if detail else ""),
        )

    findings: list[Finding] = []
    for line in (completed.stdout or "").splitlines():
        raw_line = line.strip()
        if not raw_line:
            continue
        try:
            raw = json.loads(raw_line)
        except json.JSONDecodeError:
            continue
        if not isinstance(raw, dict):
            continue
        info = raw.get("info") if isinstance(raw.get("info"), dict) else {}
        severity = str(info.get("severity") or raw.get("severity") or "info").lower()
        if severity == "info" and not _allows_info(policy):
            continue
        findings.append(_map_line(raw, raw_line))
    return findings

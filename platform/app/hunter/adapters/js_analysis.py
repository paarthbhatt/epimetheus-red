"""Pure, conservative analysis of JavaScript served by a target."""
from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass

from app.schema.models import Engine, Evidence, Finding, Severity


@dataclass(frozen=True)
class _Detection:
    kind: str
    severity: Severity
    title: str
    description: str
    match: re.Match[str]

_SECRET_PATTERNS = (
    re.compile(r"AKIA[0-9A-Z]{16,}"),
    re.compile(r"sk-[A-Za-z0-9_-]{16,}"),
    re.compile(r"ghp_[A-Za-z0-9_-]{12,}"),
    re.compile(r"AIza[A-Za-z0-9_-]{16,}"),
)
_BEARER_PATTERN = re.compile(
    r"(?P<quote>[\"'`])(?P<prefix>Bearer\s+)"
    r"(?P<secret>[A-Za-z0-9._~+/=-]{8,})(?P=quote)",
    re.I,
)
_PRIVATE_KEY_PATTERN = re.compile(
    r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----.*?-----END [A-Z0-9 ]*PRIVATE KEY-----",
    re.I | re.S,
)
_INTERNAL_URL_PATTERN = re.compile(
    r"https?://(?:(?:internal|staging)(?:[.\-][A-Za-z0-9.-]+)?|[A-Za-z0-9-]+\.local)"
    r"(?::\d+)?(?:/[^\s\"'`<>)]*)?",
    re.I,
)
_SOURCEMAP_PATTERN = re.compile(r"(?:sourceMappingURL\s*=\s*[^\s\"']+?\.map(?:\b|$)|[^\s\"']+\.map\b)", re.I)
_JQUERY_PATTERN = re.compile(
    r"\bjquery\s*(?:[-_/ ]?\s*v?\s*)?(?P<version>\d+\.\d+\.\d+)", re.I
)
_ANGULAR_PATTERN = re.compile(
    r"\bangular(?:js)?\s*[\"']?\s*[:=]?\s*[\"']?\s*v?(?P<version>1\.\d+(?:\.\d+)?)",
    re.I,
)

def _engine() -> Engine:
    """Use Hunter when the integration wave adds it; remain model-compatible meanwhile."""
    try:
        return Engine("hunter")
    except ValueError:
        return Engine.GUARDIANT

def _mask(value: str) -> str:
    if len(value) <= 8:
        return "*" * len(value)
    return f"{value[:4]}...{value[-4:]}"

def _redact(text: str) -> str:
    for pattern in _SECRET_PATTERNS:
        text = pattern.sub(lambda match: _mask(match.group(0)), text)
    text = _BEARER_PATTERN.sub(
        lambda match: (
            f"{match.group('quote')}{match.group('prefix')}"
            f"{_mask(match.group('secret'))}{match.group('quote')}"
        ),
        text,
    )
    text = _PRIVATE_KEY_PATTERN.sub(lambda match: _mask(match.group(0)), text)
    return text

def _line_context(js_text: str, match: re.Match[str]) -> tuple[str, str, int]:
    line_start = js_text.rfind("\n", 0, match.start()) + 1
    line_end = js_text.find("\n", match.end())
    if line_end == -1:
        line_end = len(js_text)
    line = _redact(js_text[line_start:line_end])
    start = max(0, match.start() - 40)
    end = min(len(js_text), match.end() + 40)
    context = _redact(js_text[start:end])
    line_number = js_text.count("\n", 0, match.start()) + 1
    return line, context, line_number

def _finding(source_url: str, detection: _Detection, js_text: str, ordinal: int) -> Finding:
    line, context, line_number = _line_context(js_text, detection.match)
    engine = _engine()
    fingerprint = hashlib.sha256(
        f"{source_url}|{detection.kind}|{detection.match.start()}|{ordinal}".encode()
    ).hexdigest()[:16]
    evidence = Evidence(
        evidence_id=f"hunter-js-evidence-{fingerprint}",
        kind="scan_output",
        engine=engine,
        payload={
            "source_url": source_url,
            "line": line,
            "context": context,
            "evidence": f"line {line_number}: {line}\n{context}",
            "pattern": detection.kind,
        },
    )
    return Finding(
        finding_id=f"hunter-js-{fingerprint}",
        engine=engine,
        engine_finding_id=f"js-{fingerprint}",
        severity=detection.severity,
        title=detection.title,
        description=detection.description,
        affected=[source_url],
        evidence=[evidence],
        context={"source_url": source_url, "line": line_number, "pattern": detection.kind},
    )


def _detections(js_text: str) -> list[_Detection]:
    detections: list[_Detection] = []
    for pattern in _SECRET_PATTERNS:
        detections.extend(
            _Detection(
                "hardcoded-credential",
                Severity.HIGH,
                "Hardcoded credential-shaped token",
                "A credential-shaped value is embedded in served JavaScript. The value is masked in evidence; rotate or invalidate it if it is real.",
                match,
            )
            for match in pattern.finditer(js_text)
        )
    detections.extend(
        _Detection(
            "bearer-token",
            Severity.HIGH,
            "Hardcoded bearer token",
            "A bearer credential appears in a JavaScript string literal. The token is masked in evidence and should not be shipped to clients.",
            match,
        )
        for match in _BEARER_PATTERN.finditer(js_text)
    )
    detections.extend(
        _Detection(
            "private-key",
            Severity.CRITICAL,
            "Private key material in served JavaScript",
            "A private-key block is present in served JavaScript. This is a critical credential exposure and requires immediate revocation and rotation.",
            match,
        )
        for match in _PRIVATE_KEY_PATTERN.finditer(js_text)
    )
    detections.extend(
        _Detection(
            "internal-url",
            Severity.MEDIUM,
            "Absolute internal URL exposed",
            "Medium (CVSS-equivalent judgment): an internal, staging, or local URL is exposed to clients, disclosing deployment topology and possibly a reachable administrative surface.",
            match,
        )
        for match in _INTERNAL_URL_PATTERN.finditer(js_text)
    )
    detections.extend(
        _Detection(
            "source-map",
            Severity.INFO,
            "Source map reference exposed",
            "An information-only source-map reference is served. If the map is publicly reachable it may disclose original source and comments.",
            match,
        )
        for match in _SOURCEMAP_PATTERN.finditer(js_text)
    )
    for match in _JQUERY_PATTERN.finditer(js_text):
        version = tuple(int(part) for part in match.group("version").split("."))
        if version < (3, 5, 0):
            detections.append(
                _Detection(
                    "outdated-jquery",
                    Severity.MEDIUM,
                    "Outdated jQuery library marker",
                    "Medium (CVSS-equivalent judgment): jQuery versions below 3.5.0 include known client-side security fixes that are absent here; upgrade and retest dependent code.",
                    match,
                )
            )
    for match in _ANGULAR_PATTERN.finditer(js_text):
        detections.append(
            _Detection(
                "outdated-angular",
                Severity.MEDIUM,
                "Outdated Angular 1.x library marker",
                "Medium (CVSS-equivalent judgment): Angular 1.x is end-of-life and lacks current security maintenance; upgrade or isolate the legacy client.",
                match,
            )
        )
    return detections

def analyze_js(js_text: str, source_url: str) -> list[Finding]:
    """Analyze served JavaScript without I/O and return platform findings."""
    if not isinstance(js_text, str) or not js_text:
        return []
    return [
        _finding(source_url, detection, js_text, ordinal)
        for ordinal, detection in enumerate(_detections(js_text))
    ]

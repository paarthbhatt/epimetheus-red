"""Entropy firewall adapter for Epimetheus Red platform.

Invokes Entropy Firewall in-process headlessly via EntropyEngine.analyze_request()
and translates the resulting EntropyVerdict and ThreatInfo objects into the
unified findings schema (Finding and Evidence models).
"""
from __future__ import annotations

import os
import sys
import uuid
from pathlib import Path
from typing import Any

# Ensure platform and engines/entropy-firewall directories are on sys.path
_CURRENT_DIR = Path(__file__).resolve().parent
_PLATFORM_DIR = _CURRENT_DIR.parent.parent
_REPO_ROOT = _PLATFORM_DIR.parent

_ENTROPY_PATH = os.environ.get(
    "ENTROPY_FIREWALL_PATH",
    str(_REPO_ROOT / "engines" / "entropy-firewall"),
)

for _path in (str(_PLATFORM_DIR), _ENTROPY_PATH):
    if _path not in sys.path:
        sys.path.insert(0, _path)

# Graceful fallback shim for structlog if not installed in lightweight environments
if "structlog" not in sys.modules:
    try:
        import structlog  # noqa: F401
    except ImportError:
        import types

        class _NoOpLogger:
            def info(self, *args: Any, **kwargs: Any) -> None: pass
            def warning(self, *args: Any, **kwargs: Any) -> None: pass
            def error(self, *args: Any, **kwargs: Any) -> None: pass
            def debug(self, *args: Any, **kwargs: Any) -> None: pass
            def msg(self, *args: Any, **kwargs: Any) -> None: pass

        _shim = types.ModuleType("structlog")
        _shim.get_logger = lambda *args, **kwargs: _NoOpLogger()  # type: ignore[attr-defined]
        sys.modules["structlog"] = _shim

try:
    from app.schema.models import Engine, Evidence, Finding, FindingStatus, Severity
except ImportError:
    from schema.models import Engine, Evidence, Finding, FindingStatus, Severity

from entropy.core.engine import EntropyEngine
from entropy.models.schemas import (
    ChatCompletionRequest,
    ChatMessage,
    EntropyStatus,
    ThreatInfo,
    ThreatLevel,
)

_SEVERITY_MAP: dict[str, Severity] = {
    "safe": Severity.INFO,
    "low": Severity.LOW,
    "medium": Severity.MEDIUM,
    "high": Severity.HIGH,
    "critical": Severity.CRITICAL,
}

_SEVERITY_STEP_DOWN: dict[Severity, Severity] = {
    Severity.CRITICAL: Severity.HIGH,
    Severity.HIGH: Severity.MEDIUM,
    Severity.MEDIUM: Severity.LOW,
    Severity.LOW: Severity.INFO,
    Severity.INFO: Severity.INFO,
}

_engine: EntropyEngine | None = None


def get_engine() -> EntropyEngine:
    """Return a singleton instance of EntropyEngine."""
    global _engine
    if _engine is None:
        _engine = EntropyEngine()
    return _engine


async def evaluate(prompt: str, context: dict[str, Any] | None = None) -> list[Finding]:
    """Headlessly evaluate a prompt using Entropy and return unified findings.

    Args:
        prompt: The input prompt string to inspect.
        context: Optional dictionary carrying metadata (model name, conversation history,
            caller identifiers, etc.).

    Returns:
        List of Finding models representing detected threats.
    """
    ctx = dict(context or {})
    model_name = ctx.get("model", "epimetheus-red")
    history = ctx.get("conversation_history") or ctx.get("history")

    request = ChatCompletionRequest(
        model=model_name,
        messages=[ChatMessage(role="user", content=prompt)],
    )

    engine = get_engine()
    verdict = await engine.analyze_request(request, conversation_history=history)

    is_sanitized = verdict.status == EntropyStatus.SANITIZED

    # Context to attach to each generated finding
    finding_context: dict[str, Any] = {
        "prompt": prompt,
        **ctx,
        "entropy_status": verdict.status.value,
        "entropy_confidence": verdict.confidence,
        "entropy_processing_time_ms": verdict.processing_time_ms,
        "sanitized": is_sanitized,
    }
    if verdict.sanitized_content:
        finding_context["sanitized_content"] = verdict.sanitized_content
    if verdict.suggestion:
        finding_context["verdict_suggestion"] = verdict.suggestion

    threats = list(verdict.threats_detected)
    if not threats and verdict.status != EntropyStatus.ALLOWED:
        # Synthesize top threat if verdict blocked/sanitized with no explicit threat items
        default_level = (
            ThreatLevel.HIGH
            if verdict.status == EntropyStatus.BLOCKED
            else ThreatLevel.MEDIUM
        )
        threats = [
            ThreatInfo(
                category="general",
                name=f"verdict_{verdict.status.value}",
                threat_level=default_level,
                confidence=verdict.confidence,
                details=verdict.suggestion or f"Verdict was {verdict.status.value}",
                suggestion=verdict.suggestion,
            )
        ]

    findings: list[Finding] = []
    affected_targets = [
        str(ctx.get("endpoint") or ctx.get("model") or "prompt")
    ]

    for threat in threats:
        level_str = (
            threat.threat_level.value
            if hasattr(threat.threat_level, "value")
            else str(threat.threat_level).lower()
        )
        base_severity = _SEVERITY_MAP.get(level_str, Severity.MEDIUM)
        # When verdict status is sanitized, lower the severity by one step
        final_severity = (
            _SEVERITY_STEP_DOWN.get(base_severity, Severity.LOW)
            if is_sanitized
            else base_severity
        )

        threat_payload = (
            threat.model_dump(mode="json")
            if hasattr(threat, "model_dump")
            else threat.dict()
        )

        evidence = Evidence(
            evidence_id=f"ev-entropy-{uuid.uuid4().hex[:12]}",
            kind="verdict",
            engine=Engine.ENTROPY,
            hash=f"{threat.category}/{threat.name}",
            payload=threat_payload,
            verified=False,
        )

        finding = Finding(
            finding_id=f"finding-entropy-{uuid.uuid4().hex[:12]}",
            engine=Engine.ENTROPY,
            engine_finding_id=threat.name,
            severity=final_severity,
            title=f"Entropy: {threat.category}/{threat.name}",
            description=threat.details or threat.suggestion or f"Detected threat {threat.name} in {threat.category}",
            affected=affected_targets,
            evidence=[evidence],
            context=finding_context,
            status=FindingStatus.OPEN,
        )
        findings.append(finding)

    return findings

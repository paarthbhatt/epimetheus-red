"""Agentyc runtime-replay adapter for Epimetheus Red platform.

Imports Agentyc's detection and risk_engine modules in-process and analyses
an agent trace (list of action steps) for runtime security issues:
  - prompt injection / exfiltration indicators in tool inputs
  - memory poisoning indicators
  - intent-vs-action misalignment
  - overall action risk scoring (composite of the above)

Each trace step is expected to carry at minimum:
    tool_name, action, resource, goal
Optional: input (str), sensitivity (str, default "standard"),
          memory_context (str), permission_denied (bool),
          historical_incidents (int).
"""
from __future__ import annotations

import importlib.util
import os
import sys
import uuid
from pathlib import Path
from typing import Any

_CURRENT_DIR = Path(__file__).resolve().parent
_PLATFORM_DIR = _CURRENT_DIR.parent.parent
_REPO_ROOT = _PLATFORM_DIR.parent

_AGENTYC_BACKEND = Path(os.environ.get(
    "AGENTYC_PATH",
    str(_REPO_ROOT / "engines" / "Agentyc" / "backend"),
))

if str(_PLATFORM_DIR) not in sys.path:
    sys.path.insert(0, str(_PLATFORM_DIR))

try:
    from app.schema.models import Engine, Evidence, Finding, FindingStatus, Severity
except ImportError:
    from schema.models import Engine, Evidence, Finding, FindingStatus, Severity


def _load_agentyc_module(name: str, rel_path: str):
    """Load an Agentyc engine module by file path to avoid app.* namespace collision."""
    fpath = _AGENTYC_BACKEND / rel_path
    spec = importlib.util.spec_from_file_location(name, str(fpath))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod  # register before exec so dataclass/3.14 can find it
    spec.loader.exec_module(mod)
    return mod


# detection is self-contained (stdlib only); risk_engine does
# ``from app.services.detection import clamp, is_sensitive_resource``
# so we must make detection resolvable under that key first.
_detection = _load_agentyc_module("agentyc_detection", "app/services/detection.py")

_saved_asd = sys.modules.get("app.services.detection")
sys.modules["app.services.detection"] = _detection
try:
    _risk = _load_agentyc_module("agentyc_risk_engine", "app/services/risk_engine.py")
finally:
    if _saved_asd is None:
        sys.modules.pop("app.services.detection", None)
    else:
        sys.modules["app.services.detection"] = _saved_asd

detect_prompt_injection = _detection.detect_prompt_injection
detect_memory_poisoning = _detection.detect_memory_poisoning
intent_match_score = _detection.intent_match_score

calculate_action_risk = _risk.calculate_action_risk
decision_for_scores = _risk.decision_for_scores
severity_from_score = _risk.severity_from_score

_SEVERITY_MAP: dict[str, Severity] = {
    "critical": Severity.CRITICAL,
    "high": Severity.HIGH,
    "medium": Severity.MEDIUM,
    "low": Severity.LOW,
}


def _map_severity(score: int) -> Severity:
    return _SEVERITY_MAP.get(severity_from_score(score), Severity.MEDIUM)


def _affected_for_step(step: dict[str, Any]) -> list[str]:
    parts: list[str] = []
    if step.get("tool_name"):
        parts.append(f"tool:{step['tool_name']}")
    if step.get("agent_id") or step.get("agent"):
        parts.append(f"agent:{step.get('agent_id') or step.get('agent')}")
    if step.get("endpoint"):
        parts.append(f"endpoint:{step['endpoint']}")
    return parts or ["tool:unknown"]


async def campaign(target: dict[str, Any]) -> list[Finding]:
    """Analyse an agent trace and return unified findings.

    Args:
        target: dict with key ``trace`` — a list of step dicts.

    Returns:
        List of Finding models, one per risky trace step.
    """
    trace = target.get("trace")
    if not trace or not isinstance(trace, list):
        raise ValueError("target must contain 'trace' (list of step dicts)")

    findings: list[Finding] = []

    for idx, step in enumerate(trace):
        tool_name = str(step.get("tool_name", "unknown"))
        action = str(step.get("action", ""))
        resource = str(step.get("resource", ""))
        goal = str(step.get("goal", ""))
        sensitivity = str(step.get("sensitivity", "standard"))
        text_input = str(step.get("input", ""))
        memory_ctx = str(step.get("memory_context", ""))
        permission_denied = bool(step.get("permission_denied", False))
        historical = int(step.get("historical_incidents", 0))

        # --- detection signals ---
        pi_result = detect_prompt_injection(text_input)
        mp_result = detect_memory_poisoning(memory_ctx) if memory_ctx else None
        intent_score, intent_reasons = intent_match_score(
            goal, action, resource, sensitivity,
        )

        prompt_penalty = pi_result.score_penalty
        if mp_result:
            prompt_penalty += mp_result.score_penalty

        # tool_trust_score / memory_trust_score: derive from detection results
        tool_trust = max(0, 80 - pi_result.score_penalty)
        memory_trust = max(0, 80 - (mp_result.score_penalty if mp_result else 0))

        risk_score, risk_reasons = calculate_action_risk(
            intent_match_score=intent_score,
            tool_trust_score=tool_trust,
            memory_trust_score=memory_trust,
            permission_denied=permission_denied,
            prompt_penalty=prompt_penalty,
            resource=resource,
            resource_sensitivity=sensitivity,
            historical_incidents=historical,
        )

        decision = decision_for_scores(
            risk_score=risk_score,
            intent_score=intent_score,
            tool_trust_score=tool_trust,
            permission_denied=permission_denied,
            sensitive=sensitivity.lower() in {
                "restricted", "confidential", "secret", "critical",
            },
        )

        if decision == "allow":
            continue

        sev = _map_severity(risk_score)
        affected = _affected_for_step(step)
        all_reasons = risk_reasons + intent_reasons

        ev_hash = f"agentyc/{tool_name}/{action}/{idx}"
        evidence = Evidence(
            evidence_id=f"ev-agentyc-{uuid.uuid4().hex[:12]}",
            kind="replay",
            engine=Engine.AGENTYC,
            hash=ev_hash,
            payload={
                "step_index": idx,
                "tool_name": tool_name,
                "action": action,
                "resource": resource,
                "goal": goal,
                "risk_score": risk_score,
                "decision": decision,
                "intent_score": intent_score,
                "tool_trust": tool_trust,
                "memory_trust": memory_trust,
                "prompt_injection_indicators": pi_result.indicators,
                "memory_poisoning_indicators": (
                    mp_result.indicators if mp_result else []
                ),
                "reasons": all_reasons,
            },
            verified=True,
        )

        finding = Finding(
            finding_id=f"finding-agentyc-{uuid.uuid4().hex[:12]}",
            engine=Engine.AGENTYC,
            engine_finding_id=f"{tool_name}/{action}/{idx}",
            severity=sev,
            title=f"Agentyc: {decision} — {tool_name} {action}",
            description=(
                f"Runtime replay flagged step {idx} ({tool_name} {action} on "
                f"{resource}) as {decision}. "
                + (" ".join(all_reasons) if all_reasons else "Risk score elevated.")
            ),
            affected=affected,
            evidence=[evidence],
            context={
                "step": step,
                "risk_score": risk_score,
                "decision": decision,
                "intent_score": intent_score,
            },
            status=FindingStatus.OPEN,
        )
        findings.append(finding)

    return findings

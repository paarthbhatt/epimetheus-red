"""Pre-flight compliance and authorization gate for engagements.

Gates are sourced from the legal pack:
  - gtm/legal/01-rules-of-engagement.md  (RoE §1-§9)
  - gtm/legal/05-engagement-checklist.md  (Pre-Engagement Checklist §1-§9)
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

try:
    from app.claims import AUTHORIZATION_GATE_KEYS
except ImportError:  # pragma: no cover - flat-package fallback
    from claims import AUTHORIZATION_GATE_KEYS


class PreflightNotSatisfied(Exception):
    """Raised when required preflight gates are not met."""

    def __init__(self, blocking: list[str]):
        self.blocking = blocking
        super().__init__(
            f"Preflight blocked on {len(blocking)} required gate(s): {', '.join(blocking)}"
        )


@dataclass
class Gate:
    key: str
    description: str
    required: bool
    satisfied: bool = False
    evidence: str = ""

    def as_dict(self) -> dict[str, Any]:
        return {
            "key": self.key,
            "description": self.description,
            "required": self.required,
            "satisfied": self.satisfied,
            "evidence": self.evidence,
        }


# -- Default gate definitions (sourced from legal pack) -----------------------

def _default_gates() -> list[Gate]:
    """Return the declarative checklist of authorization gates.

    Every gate traces to a section in the legal pack:
      RoE  = gtm/legal/01-rules-of-engagement.md
      ECL  = gtm/legal/05-engagement-checklist.md
    """
    return [
        Gate(
            key="signed_roe",
            description="Rules of Engagement signed by authorized Client representative (RoE §9, ECL §1)",
            required=True,
        ),
        Gate(
            key="scope_defined",
            description="In-scope targets and permitted activities explicitly listed (RoE §2/§4, ECL §1)",
            required=True,
        ),
        Gate(
            key="out_of_scope_ack",
            description="Out-of-scope exclusions documented and acknowledged (RoE §3, ECL §1)",
            required=True,
        ),
        Gate(
            key="data_handling",
            description="Data-handling/storage agreement in place — evidence encryption, retention, destruction (RoE §7, ECL §4)",
            required=True,
        ),
        Gate(
            key="point_of_contact",
            description="Client primary and escalation contacts confirmed (RoE §6, ECL §6)",
            required=True,
        ),
        Gate(
            key="emergency_stop",
            description="Emergency-stop / kill-switch contact documented (RoE §6 Assessor Contact, ECL §6)",
            required=True,
        ),
    ]


class PreflightGate:
    """Declarative checklist of authorization gates that must pass before an engagement starts."""

    def __init__(self, gates: list[Gate] | None = None):
        self.gates: list[Gate] = gates if gates is not None else _default_gates()

    def _apply_evidence(self, evidence: dict[str, str]) -> None:
        for g in self.gates:
            value = evidence.get(g.key)
            g.evidence = value.strip() if isinstance(value, str) else ""
            g.satisfied = bool(g.evidence)

    def check(self, engagement_config: dict[str, Any]) -> dict[str, Any]:
        """Evaluate gates against the config and return the result dict."""
        evidence: dict[str, str] = engagement_config.get("preflight", {})
        self._apply_evidence(evidence)
        blocking = [g.key for g in self.gates if g.required and not g.satisfied]
        return {
            "passed": len(blocking) == 0,
            "gates": [g.as_dict() for g in self.gates],
            "blocking": blocking,
        }

    def assert_ready(self, engagement_config: dict[str, Any]) -> None:
        """Raise PreflightNotSatisfied if any required gate is unmet."""
        result = self.check(engagement_config)
        if not result["passed"]:
            raise PreflightNotSatisfied(result["blocking"])


def check_preflight(engagement_config: dict[str, Any]) -> dict[str, Any]:
    """Module-level convenience: evaluate default gates against *engagement_config*."""
    return PreflightGate().check(engagement_config)


def assert_ready(engagement_config: dict[str, Any]) -> None:
    """Module-level convenience: raise if any required default gate is unmet."""
    PreflightGate().assert_ready(engagement_config)


def authorization_receipt(engagement_config: dict[str, Any]) -> dict[str, Any]:
    """Hash the completed checklist without persisting contact/document text."""
    assert_ready(engagement_config)
    evidence = engagement_config.get("preflight", {})
    normalized = {
        key: str(value).strip()
        for key, value in sorted(evidence.items())
        if key in AUTHORIZATION_GATE_KEYS
        and isinstance(value, str)
        and value.strip()
    }
    blob = json.dumps(normalized, sort_keys=True, allow_nan=False).encode()
    return {
        "version": 1,
        "completed": True,
        "evidence_keys": sorted(normalized),
        "evidence_hash": "sha256:" + hashlib.sha256(blob).hexdigest(),
        "recorded_at": datetime.now(timezone.utc).isoformat(),
    }

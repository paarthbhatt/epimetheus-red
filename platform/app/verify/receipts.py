"""Canonical, hash-bound evidence receipts used by production code.

Adapters keep their native evidence payloads, but customer eligibility must not
depend on six subtly different receipt shapes.  This module adds the common
fields needed to independently bind an observation or replay to one finding,
campaign and target.  Synthetic/degraded inputs are marked explicitly and can
never become verified receipts.
"""
from __future__ import annotations

import hashlib
import json
from copy import deepcopy
from datetime import datetime, timezone
from typing import Any
import uuid

try:
    from app.schema.models import Evidence, Finding
except ImportError:  # pragma: no cover - direct-script fallback
    from schema.models import Evidence, Finding


INTEGRITY_VERSION = 1
_NON_OBSERVATION_KINDS = frozenset({
    "llm_verification", "hardening_delta", "policy_evaluation",
})
_UNTRUSTED_CONTEXT_KEYS = (
    "error", "backend_warning", "degraded", "mock", "simulated", "offline",
    "test_mode", "claim_scope_error", "claim_evidence_error",
)


def payload_hash(payload: dict[str, Any]) -> str:
    """Return the canonical sha256 digest used by all platform receipts."""
    blob = json.dumps(
        payload,
        sort_keys=True,
        default=str,
        allow_nan=False,
    ).encode()
    return "sha256:" + hashlib.sha256(blob).hexdigest()


def _synthetic_or_degraded(finding: Finding, payload: dict[str, Any]) -> bool:
    context = finding.context if isinstance(finding.context, dict) else {}
    if any(context.get(key) for key in _UNTRUSTED_CONTEXT_KEYS):
        return True
    if any(payload.get(key) for key in _UNTRUSTED_CONTEXT_KEYS):
        return True
    if context.get("guardiant_origin") == "static_fallback":
        return True
    mut = str(context.get("mut") or "").lower()
    return mut.startswith(("mock", "fake", "offline"))


def bind_observation_receipts(finding: Finding) -> int:
    """Canonicalize verified native observations on ``finding`` in place.

    The campaign runner calls this only after it has attached campaign and
    target identities.  Native payloads remain intact; common binding fields
    are additive.  A receipt produced from a synthetic/degraded path is kept as
    a diagnostic but is deliberately marked unverified.

    Returns the number of observation receipts bound.
    """
    if finding.evidence_kind != "target_verified":
        return 0
    context = finding.context if isinstance(finding.context, dict) else {}
    campaign_id = context.get("campaign_id")
    target_identity = context.get("target_identity")
    if not isinstance(campaign_id, str) or not campaign_id or not isinstance(target_identity, dict):
        context["claim_evidence_error"] = "target observation lacks campaign or target identity"
        finding.context = context
        return 0

    bound = 0
    canonical_receipts: list[Evidence] = []
    existing_ids = {evidence.evidence_id for evidence in finding.evidence}
    for evidence in list(finding.evidence):
        if evidence.kind in _NON_OBSERVATION_KINDS or not isinstance(evidence.payload, dict):
            continue
        if evidence.payload.get("integrity_version") == INTEGRITY_VERSION:
            continue
        # Only platform-produced target observations are eligible for binding.
        # The finding-level evidence_kind is set by the adapter after a real
        # target interaction; caller-supplied diagnostic receipts do not set it.
        payload = deepcopy(evidence.payload)
        execution = context.get("execution")
        trusted_execution = (
            isinstance(execution, dict)
            and execution.get("status") == "completed"
            and execution.get("isolation_satisfied") is True
            and execution.get("publishable") is True
        )
        source_verified = evidence.verified is True
        synthetic = _synthetic_or_degraded(finding, payload)
        completed = payload.get("completed", True)
        if type(completed) is not bool:
            completed = False
        payload.update({
            "integrity_version": INTEGRITY_VERSION,
            "completed": completed,
            "finding_id": finding.finding_id,
            "campaign_id": campaign_id,
            "target_identity": deepcopy(target_identity),
            "source_kind": evidence.kind,
            "source_verified": source_verified,
            "synthetic": synthetic,
            "execution": deepcopy(execution) if trusted_execution else None,
            "observed_at": payload.get("observed_at")
            or datetime.now(timezone.utc).isoformat(),
        })
        canonical_id = f"{evidence.evidence_id}-canonical-v{INTEGRITY_VERSION}"
        if canonical_id in existing_ids:
            continue
        canonical_receipts.append(Evidence(
            evidence_id=canonical_id,
            kind="target_verified",
            engine=finding.engine,
            payload=payload,
            hash=payload_hash(payload),
            verified=(
                source_verified
                and not synthetic
                and trusted_execution
                and payload["completed"] is True
            ),
        ))
        existing_ids.add(canonical_id)
        bound += 1

    finding.evidence.extend(canonical_receipts)

    if bound == 0:
        context["claim_evidence_error"] = "target observation has no canonical receipt"
    elif not any(
        evidence.verified
        for evidence in finding.evidence
        if evidence.kind == "target_verified"
    ):
        context["claim_evidence_error"] = (
            "target observation lacks verified source evidence or a publishable execution receipt"
        )
    else:
        context.pop("claim_evidence_error", None)
    finding.context = context
    return bound


def build_retest_receipt(
    finding: Finding,
    *,
    outcome: str,
    previous_status: str,
    target_identity: dict[str, Any],
    retest_target_identity: dict[str, Any],
    target_state_changed: bool,
    rerun_finding_count: int,
    rerun_matched: bool,
    detail: str,
    same_target: bool,
    synthetic: bool = False,
) -> Evidence:
    """Create the canonical replay receipt consumed by ``retest_receipt``."""
    context = finding.context if isinstance(finding.context, dict) else {}
    payload: dict[str, Any] = {
        "integrity_version": INTEGRITY_VERSION,
        "completed": True,
        "finding_id": finding.finding_id,
        "campaign_id": context.get("campaign_id"),
        "outcome": outcome,
        "previous_status": previous_status,
        "same_target": same_target,
        "target_identity": deepcopy(target_identity),
        "retest_target_identity": deepcopy(retest_target_identity),
        "target_state_changed": bool(target_state_changed),
        # Compatibility for older report renderers. Current validation uses the
        # generic state field and recomputes it from both target identities.
        "target_content_changed": bool(target_state_changed),
        "rerun_finding_count": int(rerun_finding_count),
        "rerun_matched": bool(rerun_matched),
        "detail": detail,
        "synthetic": bool(synthetic),
        "observed_at": datetime.now(timezone.utc).isoformat(),
    }
    return Evidence(
        evidence_id=f"ev-retest-{uuid.uuid4().hex[:12]}",
        kind="hardening_delta",
        engine=finding.engine,
        payload=payload,
        hash=payload_hash(payload),
        verified=not synthetic,
    )

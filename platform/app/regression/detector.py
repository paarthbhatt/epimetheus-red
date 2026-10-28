"""Evidence-scoped security comparisons; scanner absence is never fix proof."""
from __future__ import annotations

from pathlib import Path
from typing import Any

try:
    from app.claims import SEVERITY_WEIGHTS, customer_status, is_shipped, posture_score, retest_receipt
    from app.graph.store import load_campaign_snapshot
    from app.schema.models import Finding
    from app.verify.provenance import same_target
except ImportError:  # pragma: no cover - direct-script fallback
    from claims import SEVERITY_WEIGHTS, customer_status, is_shipped, posture_score, retest_receipt
    from graph.store import load_campaign_snapshot
    from schema.models import Finding
    from verify.provenance import same_target

SEVERITY_RANK = {"info": 0, "low": 1, "medium": 2, "high": 3, "critical": 4}


def load_campaign_findings(campaign_id: str, path: str | Path | None = None) -> list[Finding]:
    """Exactly the same scoped/hydrated rows that reports and APIs load."""
    return load_campaign_snapshot(campaign_id, path=path)["findings"]


def compute_posture_score(findings: list[Finding], *, all_tiers: bool = False) -> int:
    """Evidence-only arithmetic, not a campaign publication attestation.

    Callers displaying a customer score must first validate the persisted run.
    ``all_tiers`` is an explicit private diagnostic weighting, never clean proof.
    """
    if not all_tiers:
        return posture_score(findings)
    return max(0, 100 - sum(SEVERITY_WEIGHTS.get(f.severity.value, 0) for f in findings))


def finding_key(finding: Finding) -> str:
    """Stable rule identity; location distinguishes title-only fallback rows."""
    suffix = finding.engine_finding_id or f"{finding.title}:{'|'.join(sorted(finding.affected))}"
    return f"{finding.engine.value}:{suffix}"


def _keyed(findings: list[Finding]) -> tuple[dict[str, Finding], list[str]]:
    keyed: dict[str, Finding] = {}
    duplicates: list[str] = []
    for finding in findings:
        key = finding_key(finding)
        if key in keyed:
            duplicates.append(key)
        else:
            keyed[key] = finding
    return keyed, sorted(set(duplicates))


def compare_campaigns(
    baseline_campaign_id: str,
    candidate_campaign_id: str,
    path: str | Path | None = None,
) -> dict[str, Any]:
    """Compare publishable evidence, not raw scanner rows or cached posture.

    Missing/incomplete/degraded runs produce nullable scores and an inconclusive
    result. A finding absent on a later scan is merely *not observed*. Only a
    completed hashed same-target fixed receipt can claim resolved/improved.
    """
    baseline = load_campaign_snapshot(baseline_campaign_id, path=path)
    candidate = load_campaign_snapshot(candidate_campaign_id, path=path)
    base_assessment = baseline["assessment"]
    cand_assessment = candidate["assessment"]
    reasons = [f"baseline: {reason}" for reason in base_assessment["degraded_reasons"]]
    reasons.extend(f"candidate: {reason}" for reason in cand_assessment["degraded_reasons"])
    result: dict[str, Any] = {
        "baseline": baseline_campaign_id, "candidate": candidate_campaign_id,
        "new_findings": [], "resolved_findings": [], "persisted_findings": [],
        "not_observed_findings": [], "severity_regressions": [],
        "posture_delta": {"baseline_score": base_assessment["posture_score"],
                          "candidate_score": cand_assessment["posture_score"], "delta": None},
        "verdict": "inconclusive", "comparable": False,
        "publishable": bool(base_assessment["publishable"] and cand_assessment["publishable"]),
        "degraded_reasons": reasons,
    }
    if not result["publishable"]:
        return result
    base_findings = [f for f in baseline["findings"] if is_shipped(f)]
    cand_findings = [f for f in candidate["findings"] if is_shipped(f)]
    base_by_key, base_duplicates = _keyed(base_findings)
    cand_by_key, cand_duplicates = _keyed(cand_findings)
    if base_duplicates or cand_duplicates:
        reasons.append("ambiguous duplicate finding identities: " + ", ".join(sorted(set(base_duplicates + cand_duplicates))))
        return result
    base_keys, cand_keys = set(base_by_key), set(cand_by_key)
    common = base_keys & cand_keys
    for key in sorted(common):
        if not same_target(base_by_key[key].context.get("target_identity"), cand_by_key[key].context.get("target_identity")):
            reasons.append(f"target provenance changed for {key}; comparison is not same-target")
    if reasons:
        return result
    if base_assessment["posture_score"] is None or cand_assessment["posture_score"] is None:
        reasons.append("one or both campaigns have no measured customer posture")
        return result
    missing = sorted(base_by_key[key].finding_id for key in base_keys - cand_keys if customer_status(base_by_key[key]) != "fixed")
    new = sorted(cand_by_key[key].finding_id for key in cand_keys - base_keys if customer_status(cand_by_key[key]) != "fixed")
    persisted = sorted(cand_by_key[key].finding_id for key in common)
    resolved = sorted(base_by_key[key].finding_id for key in common
                      if customer_status(base_by_key[key]) != "fixed"
                      and retest_receipt(cand_by_key[key], "fixed") is not None)
    regressions = []
    for key in sorted(common):
        before, after = base_by_key[key], cand_by_key[key]
        if customer_status(after) == "fixed":
            continue
        if SEVERITY_RANK[after.severity.value] > SEVERITY_RANK[before.severity.value] or customer_status(before) == "fixed":
            regressions.append({"finding_key": key, "from": before.severity.value, "to": after.severity.value})
    base_score = base_assessment["posture_score"]
    cand_score = cand_assessment["posture_score"]
    result.update({"new_findings": new, "resolved_findings": resolved, "persisted_findings": persisted,
                   "not_observed_findings": missing, "severity_regressions": regressions})
    if missing:
        reasons.append("baseline findings not observed; scanner absence is not verified resolution")
        # Do not turn a smaller observed set into a positive posture delta.
        result["verdict"] = "regressed" if new or regressions else "inconclusive"
        return result
    result["comparable"] = True
    result["posture_delta"]["delta"] = cand_score - base_score
    if new or regressions or cand_score < base_score:
        result["verdict"] = "regressed"
    elif resolved:
        result["verdict"] = "improved"
    elif cand_score > base_score:
        result["verdict"] = "inconclusive"
        reasons.append("a lower severity/penalty alone is not completed fix proof")
    else:
        result["verdict"] = "unchanged"
    return result

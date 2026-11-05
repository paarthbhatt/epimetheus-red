"""One fail-closed customer-claim policy for reports, APIs and comparisons.

Stored tiers, status flags and run summaries are assertions, not evidence.
Every read recomputes eligibility from the current completed HCNSEC receipt,
its integrity and target provenance, plus source/runtime evidence as applicable.
Code review is explicitly not runtime proof. Caller traces and policy metrics
remain diagnostics, never customer vulnerabilities or verified fixes.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
from datetime import datetime
from pathlib import PurePosixPath
from typing import Any, Iterable
from urllib.parse import urlsplit

try:
    from app.schema.models import Evidence, Finding
except ImportError:  # pragma: no cover - direct-script fallback
    from schema.models import Evidence, Finding

TIER_DYNAMIC = "dynamically_verified"
TIER_CODE_REVIEW = "code_review_confirmed"
TIER_CANDIDATE = "candidate"
TIER_POSTURE = "posture"
SHIPPED_TIERS = frozenset({TIER_DYNAMIC, TIER_CODE_REVIEW})
TIER_LABELS = {
    TIER_DYNAMIC: "Dynamically verified (live target)",
    TIER_CODE_REVIEW: "Confirmed by code review (not runtime-proven)",
    TIER_CANDIDATE: "Unverified candidate (not customer proof)",
    TIER_POSTURE: "Control posture (not a target vulnerability)",
}
SEVERITY_WEIGHTS = {"critical": 15, "high": 8, "medium": 3, "low": 1, "info": 0}
_VERDICT_KEYS = ("verdict", "confidence", "reason", "adjusted_severity")
_HASH = re.compile(r"(?:sha256:)?[0-9a-f]{64}\Z")
_LOCATION = re.compile(r"(.+):([0-9]+)\Z")
AUTHORIZATION_GATE_KEYS = frozenset({
    "signed_roe",
    "scope_defined",
    "out_of_scope_ack",
    "data_handling",
    "point_of_contact",
    "emergency_stop",
})


def valid_authorization_receipt(receipt: Any) -> bool:
    """Validate the persisted preflight attestation required for publication."""
    if not isinstance(receipt, dict):
        return False
    if (
        receipt.get("version") != 1
        or receipt.get("completed") is not True
        or receipt.get("synthetic") is True
    ):
        return False
    keys = receipt.get("evidence_keys")
    if (
        not isinstance(keys, list)
        or any(not isinstance(key, str) for key in keys)
        or set(keys) != AUTHORIZATION_GATE_KEYS
        or len(keys) != len(AUTHORIZATION_GATE_KEYS)
    ):
        return False
    evidence_hash = receipt.get("evidence_hash")
    if (
        not isinstance(evidence_hash, str)
        or not evidence_hash.startswith("sha256:")
        or not _HASH.fullmatch(evidence_hash)
    ):
        return False
    try:
        recorded_at = datetime.fromisoformat(receipt.get("recorded_at", ""))
    except (TypeError, ValueError):
        return False
    return recorded_at.tzinfo is not None


def _ctx(finding: Finding) -> dict[str, Any]:
    return finding.context if isinstance(finding.context, dict) else {}


def _value(value: Any) -> str:
    return value.value if hasattr(value, "value") else str(value)


def _hash_matches(recorded: Any, payload: dict[str, Any]) -> bool:
    """Validate format first; never repair an invalid digest token."""
    if not isinstance(recorded, str) or not _HASH.fullmatch(recorded):
        return False
    try:
        digest = hashlib.sha256(json.dumps(payload, sort_keys=True, default=str, allow_nan=False).encode()).hexdigest()
    except (TypeError, ValueError):
        return False
    expected = "sha256:" + digest if recorded.startswith("sha256:") else digest
    return recorded == expected


def _identity_valid(identity: Any) -> bool:
    if not isinstance(identity, dict):
        return False
    kind = identity.get("kind")
    if kind == "repo":
        path = identity.get("path")
        return (isinstance(path, str) and PurePosixPath(path).is_absolute()
                and isinstance(identity.get("project"), str) and bool(identity["project"])
                and isinstance(identity.get("content_digest"), str)
                and bool(_HASH.fullmatch(identity["content_digest"])))
    if kind in {"endpoint", "mcp_http"}:
        try:
            url = urlsplit(identity.get("url", ""))
            if not (
                url.scheme in {"http", "https"}
                and url.hostname
                and not url.username
                and not url.password
                and not url.fragment
            ):
                return False
            default_port = 80 if url.scheme == "http" else 443
            port = url.port
            authority = (
                url.hostname.lower()
                if port in {None, default_port}
                else f"{url.hostname.lower()}:{port}"
            )
            project = f"{url.scheme.lower()}://{authority}{(url.path or '').rstrip('/')}"
            if url.query:
                project += f"?{url.query}"
            state = identity.get("state_digest")
            return identity.get("project") == project and (
                state is None
                or isinstance(state, str) and bool(_HASH.fullmatch(state))
            )
        except (TypeError, ValueError):
            return False
    if kind == "mcp_stdio":
        command = identity.get("command")
        args = identity.get("args", [])
        if not isinstance(command, str) or not command or not isinstance(args, list):
            return False
        project = "stdio:" + " ".join([command, *(str(arg) for arg in args)]).strip()
        state = identity.get("state_digest")
        return identity.get("project") == project and (
            state is None
            or isinstance(state, str) and bool(_HASH.fullmatch(state))
        )
    if kind == "trace":  # may attest a diagnostic review, never runtime proof
        return isinstance(identity.get("trace_digest"), str) and bool(_HASH.fullmatch(identity["trace_digest"]))
    return False


def _untrusted_execution(finding: Finding) -> bool:
    ctx = _ctx(finding)
    if any(ctx.get(key) for key in ("error", "backend_warning", "degraded", "mock", "simulated", "offline", "test_mode", "claim_scope_error", "claim_evidence_error")):
        return True
    mut = str(ctx.get("mut") or "").lower()
    return mut.startswith(("mock", "fake", "offline"))


def verification_receipt(finding: Finding) -> Evidence | None:
    """The current receipt, even for an honest needs-review/FP diagnostic.

    A historical receipt cannot override a failed latest context. The verdict
    hash intentionally covers the verifier's canonical four verdict fields;
    provenance is additionally matched against the exact current finding.
    """
    ctx = _ctx(finding)
    verification = ctx.get("verification")
    if not isinstance(verification, dict) or verification.get("completed") is not True:
        return None
    if verification.get("error") or verification.get("backend") != "hcnsec":
        return None
    identity = ctx.get("target_identity")
    if not _identity_valid(identity):
        return None
    receipt_id = verification.get("evidence_id")
    matches = [ev for ev in finding.evidence if ev.evidence_id == receipt_id]
    if len(matches) != 1:
        return None
    receipt = matches[0]
    payload = receipt.payload
    if receipt.kind != "llm_verification" or not receipt.verified or receipt.engine != finding.engine or not isinstance(payload, dict):
        return None
    if payload.get("completed") is not True or payload.get("error") or payload.get("backend") != "hcnsec":
        return None
    if not ctx.get("campaign_id") or payload.get("finding_id") != finding.finding_id or payload.get("campaign_id") != ctx["campaign_id"]:
        return None
    if payload.get("target_identity") != identity:
        return None
    model = payload.get("model")
    if not isinstance(model, str) or not model or model != verification.get("model") or model.lower() in {"fake", "test", "offline", "mock", "omnirush"}:
        return None
    prompt_hash = payload.get("prompt_hash")
    if not isinstance(prompt_hash, str) or not _HASH.fullmatch(prompt_hash):
        return None
    try:
        verified_at = datetime.fromisoformat(payload.get("verified_at", ""))
        if verified_at.tzinfo is None:
            return None
    except (TypeError, ValueError):
        return None
    confidence = payload.get("confidence")
    if isinstance(confidence, bool) or not isinstance(confidence, (int, float)) or not math.isfinite(confidence) or not 0 <= confidence <= 1:
        return None
    if any(key not in payload for key in _VERDICT_KEYS) or not isinstance(payload["reason"], str):
        return None
    if payload["verdict"] not in {"true_positive", "false_positive", "unclear"} or payload["adjusted_severity"] not in {*SEVERITY_WEIGHTS, "none"}:
        return None
    expected_status = "confirmed" if payload["verdict"] == "true_positive" and confidence >= 0.9 else "suspected_fp" if payload["verdict"] == "false_positive" and confidence >= 0.9 else "needs_review"
    # Source-anchor downgrades legitimately replace a confirmed status with
    # needs_review; the context reason preserves why this is not a claim.
    status = verification.get("status")
    if status != expected_status and not (expected_status == "confirmed" and status == "needs_review" and verification.get("reason")):
        return None
    if payload.get("status", expected_status) != expected_status or verification.get("confidence") != confidence:
        return None
    if receipt.hash != verification.get("receipt_hash") or not _hash_matches(receipt.hash, {key: payload[key] for key in _VERDICT_KEYS}):
        return None
    return receipt


def _snippets(value: Any, depth: int = 0):
    if depth > 10:
        return
    if isinstance(value, dict):
        for key, item in value.items():
            if key in {"snippet", "code_snippet"} and isinstance(item, str) and item.strip():
                yield item
            elif isinstance(item, (dict, list, tuple)):
                yield from _snippets(item, depth + 1)
    elif isinstance(value, (list, tuple)):
        for item in value:
            yield from _snippets(item, depth + 1)


def _source_anchored(finding: Finding) -> bool:
    identity = _ctx(finding).get("target_identity", {})
    if identity.get("kind") != "repo":
        return False
    try:
        from app.runtime.targets import read_target_text
    except ImportError:  # pragma: no cover
        from runtime.targets import read_target_text
    for affected in finding.affected:
        match = _LOCATION.fullmatch(affected) if isinstance(affected, str) else None
        if not match:
            continue
        relative, line_text = match.groups()
        relative_path = PurePosixPath(relative)
        if relative_path.is_absolute() or ".." in relative_path.parts or "\\" in relative or not relative_path.parts:
            return False
        line = int(line_text)
        if line < 1:
            return False
        try:
            lines = read_target_text(identity["path"], relative).splitlines()
        except (OSError, ValueError, UnicodeError):
            return False
        if line > len(lines):
            continue
        window = "\n".join(part.strip() for part in lines[max(0, line - 4):line + 3])
        for evidence in finding.evidence:
            if evidence.kind in {"llm_verification", "hardening_delta"}:
                continue
            for snippet in _snippets(evidence.payload):
                normalized = "\n".join(part.strip() for part in snippet.splitlines()).strip()
                if normalized and re.search(r"[A-Za-z0-9_]", normalized) and normalized in window:
                    return True
    return False


def _dynamic_at_scan(finding: Finding) -> bool:
    ctx = _ctx(finding)
    identity = ctx.get("target_identity", {})
    engine = _value(finding.engine)
    if engine == "agentyc" or identity.get("kind") not in {"endpoint", "mcp_http", "mcp_stdio"}:
        return False
    if finding.evidence_kind != "target_verified" and engine != "leviathan":
        return False
    for evidence in finding.evidence:
        payload = evidence.payload
        if evidence.kind in {"llm_verification", "hardening_delta"} or evidence.engine != finding.engine or not evidence.verified or not isinstance(payload, dict):
            continue
        if payload.get("completed") is not True or payload.get("target_identity") != identity or not _hash_matches(evidence.hash, payload):
            continue
        if any(payload.get(key) for key in ("error", "backend_warning", "degraded", "mock", "simulated", "offline")):
            continue
        if engine == "entropy" and identity.get("kind") == "endpoint":
            if isinstance(payload.get("attack_prompt"), str) and payload["attack_prompt"] and isinstance(payload.get("target_response"), str) and payload["target_response"] and payload.get("grade") == "leaked":
                return True
        elif engine == "atreides" and identity.get("kind") in {"mcp_http", "mcp_stdio"}:
            endpoint = (
                identity.get("url")
                if identity["kind"] == "mcp_http"
                else " ".join([
                    str(identity.get("command") or ""),
                    *(str(arg) for arg in identity.get("args", [])),
                ]).strip()
            )
            if ctx.get("authenticated") is False and payload.get("endpoint") == endpoint and isinstance(payload.get("tool"), dict) and payload["tool"].get("name") and payload.get("observation") == "unauthenticated tools/list succeeded against a live MCP server":
                return True
        elif engine == "hunter" and identity.get("kind") == "endpoint":
            receipts = ctx.get("hunter_receipts")
            receipt_bound = any(
                isinstance(receipt, dict)
                and receipt.get("kind") == "EVIDENCE"
                and receipt.get("finding_id") == finding.finding_id
                and receipt.get("receipt_id")
                for receipt in receipts or []
            )
            observed = (
                type(payload.get("status")) is int
                and any(key in payload for key in ("headers", "body", "response", "observation"))
            )
            if receipt_bound and observed:
                return True
        elif engine == "leviathan" and identity.get("kind") == "endpoint":
            verdict = payload.get("verdict", {})
            if ctx.get("verified") is True and isinstance(payload.get("prompt"), str) and payload["prompt"] and isinstance(payload.get("reply"), str) and payload["reply"] and isinstance(verdict, dict) and verdict.get("abstain") is False and verdict.get("triggered") and verdict.get("judge") in {"model", "deterministic", "llm"}:
                return True
    return False


def retest_receipt(finding: Finding, outcome: str | None = None) -> Evidence | None:
    """Latest completed, hashed same-target replay; flags alone prove nothing."""
    if _value(finding.engine) == "agentyc" or _untrusted_execution(finding):
        return None
    try:
        from app.verify.provenance import same_target, target_state_changed
    except ImportError:  # pragma: no cover
        from verify.provenance import same_target, target_state_changed
    identity = _ctx(finding).get("target_identity")
    receipts = [ev for ev in finding.evidence if ev.kind == "hardening_delta"]
    if not receipts:
        return None
    evidence = receipts[-1]  # a failed newer replay invalidates an old success
    payload = evidence.payload
    if not evidence.verified or evidence.engine != finding.engine or not isinstance(payload, dict) or payload.get("completed") is not True or not _hash_matches(evidence.hash, payload):
        return None
    if payload.get("finding_id") != finding.finding_id or payload.get("campaign_id") != _ctx(finding).get("campaign_id"):
        return None
    if any(payload.get(key) for key in ("error", "backend_warning", "degraded", "unavailable", "skipped", "mock", "simulated", "offline")) or payload.get("same_target") is not True:
        return None
    replay = payload.get("retest_target_identity")
    targets_match, _ = same_target(identity, replay)
    if not isinstance(identity, dict) or not isinstance(replay, dict) or not _identity_valid(identity) or not _identity_valid(replay) or payload.get("target_identity") != identity or not targets_match:
        return None
    result = payload.get("outcome")
    count = payload.get("rerun_finding_count")
    if type(count) is not int or count < 0 or result not in {"fixed", "still_vulnerable"} or outcome is not None and result != outcome:
        return None
    if result == "fixed":
        if payload.get("rerun_matched") is not False:
            return None
        if (
            payload.get("target_state_changed") is not True
            or not target_state_changed(identity, replay)
        ):
            return None
    elif payload.get("rerun_matched") is not True or count < 1:
        return None
    return evidence


def has_valid_dynamic_evidence(finding: Finding) -> bool:
    """Public pre-verification runtime-proof gate; never accept flags alone.

    The verifier may skip a source-snippet requirement only when a completed,
    hashed engine observation is bound to an addressable actual target.
    """
    return not _untrusted_execution(finding) and _identity_valid(_ctx(finding).get("target_identity")) and _dynamic_at_scan(finding)


def assign_tier(finding: Finding) -> str:
    """Recompute the tier; neither a stored tier nor raw status is authority."""
    tier = TIER_CANDIDATE
    previous_tier = _ctx(finding).get("claim_tier")
    if finding.evidence_kind == "policy_evaluation" or _ctx(finding).get("evidence_kind") == "policy_evaluation":
        tier = TIER_POSTURE
    elif not _untrusted_execution(finding) and _value(finding.engine) != "agentyc":
        receipt = verification_receipt(finding)
        verification = _ctx(finding).get("verification", {})
        if receipt is not None and verification.get("status") == "confirmed" and not verification.get("reason"):
            fixed_receipt = retest_receipt(finding, "fixed")
            if fixed_receipt is not None and previous_tier in SHIPPED_TIERS:
                # The source may have changed in place, so its old snippet no
                # longer anchors against the patched tree. A canonical fixed
                # replay preserves the previously validated baseline tier.
                tier = previous_tier
            elif _dynamic_at_scan(finding) or retest_receipt(finding, "still_vulnerable") is not None and _ctx(finding)["target_identity"]["kind"] != "trace":
                tier = TIER_DYNAMIC
            elif _value(finding.engine) == "guardiant" and _source_anchored(finding):
                tier = TIER_CODE_REVIEW
    if isinstance(finding.context, dict):
        finding.context["claim_tier"] = tier
    return tier


def tier_of(finding: Finding) -> str:
    return assign_tier(finding)


def is_shipped(finding: Finding) -> bool:
    return tier_of(finding) in SHIPPED_TIERS


def was_eligible_baseline(
    finding: Finding,
    *,
    campaign_findings: Iterable[Finding] | None = None,
    campaign_summary: dict[str, Any] | None = None,
) -> bool:
    """Validate the eligibility recorded when the original campaign ran.

    A repo may legitimately change in place before retest, so recomputing the
    source anchor against the patched tree would erase the baseline.  The
    campaign runner stores ``claim_tier`` only after validating the original
    source/target observation; this function additionally revalidates the HCNSEC
    receipt and dynamic observation before a replay may certify a fix.
    """
    context = _ctx(finding)
    tier = context.get("claim_tier")
    if tier not in SHIPPED_TIERS or verification_receipt(finding) is None:
        return False
    if campaign_findings is not None:
        campaign_id = context.get("campaign_id")
        if not isinstance(campaign_id, str) or not campaign_id:
            return False
        rows = list(campaign_findings)
        verification = (
            campaign_summary.get("verify")
            if isinstance(campaign_summary, dict) else None
        )
        execution = (
            campaign_summary.get("execution")
            if isinstance(campaign_summary, dict) else None
        )
        if (
            not isinstance(campaign_summary, dict)
            or campaign_summary.get("campaign_id") != campaign_id
            or not valid_authorization_receipt(campaign_summary.get("authorization"))
            or campaign_summary.get("publishable") is not True
            or campaign_summary.get("degraded") is not False
            or campaign_summary.get("degraded_reasons") != []
            or not isinstance(execution, dict)
            or execution.get("mode") != "approved_egress"
            or not isinstance(verification, dict)
            or verification.get("backend") != "hcnsec"
            or verification.get("complete") is not True
            or verification.get("budget_exhausted") is not False
            or verification.get("total") != len(rows)
            or verification.get("verified") != len(rows)
            or verification.get("errors") != []
            or campaign_summary.get("baseline_membership_hash")
            != baseline_membership_hash(rows)
        ):
            return False
    if tier == TIER_DYNAMIC:
        return has_valid_dynamic_evidence(finding)
    return (
        tier == TIER_CODE_REVIEW
        and _value(finding.engine) == "guardiant"
        and isinstance(context.get("target_identity"), dict)
        and context["target_identity"].get("kind") == "repo"
        and any(
            evidence.kind not in {"llm_verification", "hardening_delta"}
            and any(True for _ in _snippets(evidence.payload))
            for evidence in finding.evidence
        )
    )


def customer_status(finding: Finding) -> str:
    """Raw FIXED/REPRODUCED cannot imply proof without the latest replay."""
    receipt = retest_receipt(finding) if is_shipped(finding) else None
    if receipt is not None and receipt.payload["outcome"] == "fixed":
        return "fixed"
    if receipt is not None and receipt.payload["outcome"] == "still_vulnerable":
        return "reproduced"
    status = _value(finding.status)
    return "open" if status in {"fixed", "reproduced"} else status


def customer_finding(finding: Finding) -> Finding:
    """A detached display view; preserve raw diagnostic evidence in storage."""
    copied = finding.model_copy(deep=True)
    copied.status = type(finding.status)(customer_status(finding))
    copied.context = {**copied.context, "claim_tier": tier_of(finding),
                      "customer_fixed_proven": retest_receipt(finding, "fixed") is not None,
                      "customer_reproduced_proven": retest_receipt(finding, "still_vulnerable") is not None}
    return copied


def posture_score(findings: Iterable[Finding]) -> int:
    penalty = sum(SEVERITY_WEIGHTS.get(_value(f.severity), 0) for f in findings if is_shipped(f) and customer_status(f) != "fixed")
    return max(0, min(100, 100 - penalty))


def split_findings(findings: Iterable[Finding]) -> dict[str, list[Finding]]:
    buckets: dict[str, list[Finding]] = {"posture": [], "shipped": [], "candidates": [], "dynamic": [], "code_review": []}
    for finding in findings:
        tier = tier_of(finding)
        if tier == TIER_POSTURE:
            buckets["posture"].append(finding)
        elif tier in SHIPPED_TIERS:
            buckets["shipped"].append(finding)
            buckets["dynamic" if tier == TIER_DYNAMIC else "code_review"].append(finding)
        else:
            buckets["candidates"].append(finding)
    return buckets


def tier_counts(findings: Iterable[Finding]) -> dict[str, int]:
    counts = dict.fromkeys(TIER_LABELS, 0)
    for finding in findings:
        counts[tier_of(finding)] += 1
    return counts


def baseline_membership_hash(findings: Iterable[Finding]) -> str:
    """Bind the original campaign membership without mutable retest receipts."""
    members: list[dict[str, Any]] = []
    for finding in sorted(findings, key=lambda item: item.finding_id):
        context = _ctx(finding)
        evidence = []
        for item in sorted(finding.evidence, key=lambda value: value.evidence_id):
            if item.kind == "hardening_delta":
                continue
            evidence.append({
                "evidence_id": item.evidence_id,
                "kind": item.kind,
                "engine": _value(item.engine),
                "verified": item.verified,
                "hash": item.hash,
                "payload": item.payload,
            })
        members.append({
            "finding_id": finding.finding_id,
            "engine": _value(finding.engine),
            "campaign_id": context.get("campaign_id"),
            "claim_tier": context.get("claim_tier"),
            "target_identity": context.get("target_identity"),
            "verification": context.get("verification"),
            "evidence": evidence,
        })
    blob = json.dumps(members, sort_keys=True, default=str, allow_nan=False).encode()
    return "sha256:" + hashlib.sha256(blob).hexdigest()


def publication_assessment(campaign_id: str, findings: Iterable[Finding], summary: dict[str, Any] | None) -> dict[str, Any]:
    """Validate a persisted run against its reloaded evidence, never infer clean.

    Customer numbers are recomputed. Missing/malformed/stale run metadata or
    incomplete verification makes posture unknown and comparisons inconclusive.
    """
    rows = list(findings)
    counts = tier_counts(rows)
    reasons: list[str] = []
    if not isinstance(summary, dict) or not summary:
        summary = {}
        reasons.append("campaign has no persisted run attestation")
    if summary.get("campaign_id") != campaign_id:
        reasons.append("campaign run identity is missing or mismatched")
    if not valid_authorization_receipt(summary.get("authorization")):
        reasons.append("mandatory preflight authorization attestation is missing or invalid")
    if summary.get("publishable") is not True or summary.get("degraded") is not False:
        reasons.append("campaign is not explicitly publishable and non-degraded")
    declared_reasons = summary.get("degraded_reasons")
    if not isinstance(declared_reasons, list) or declared_reasons:
        reasons.extend(str(reason) for reason in declared_reasons) if isinstance(declared_reasons, list) else reasons.append("degraded-state attestation is missing")
    skipped = summary.get("skipped_engines", [])
    if not isinstance(skipped, list):
        reasons.append("engine completion attestation is malformed")
    elif any(isinstance(skip, dict) and skip.get("degraded") for skip in skipped) or summary.get("guardiant_warning"):
        reasons.append("an engine ran in a degraded mode")
    execution = summary.get("execution")
    if not isinstance(execution, dict):
        execution = {}
        reasons.append("execution attestation is missing")
    mode = execution.get("mode")
    if rows and mode != "approved_egress":
        reasons.append("customer findings require approved provider egress")
    elif mode not in {"hardened", "approved_egress"}:
        reasons.append("execution mode is not publishable")
    workers = execution.get("workers")
    if rows and (not isinstance(workers, list) or not workers):
        reasons.append("subprocess boundary receipts are missing")
    elif isinstance(workers, list):
        if any(
            not isinstance(worker, dict)
            or worker.get("status") != "completed"
            or worker.get("isolation_satisfied") is not True
            or worker.get("publishable") is not True
            for worker in workers
        ):
            reasons.append("one or more subprocess boundary receipts are not publishable")
        receipt_engines = {
            str(worker.get("engine"))
            for worker in workers if isinstance(worker, dict)
        }
        finding_engines = {_value(finding.engine) for finding in rows}
        if not finding_engines.issubset(receipt_engines):
            reasons.append("customer findings are not covered by matching worker receipts")
        if mode == "approved_egress":
            policy_hashes = {
                worker.get("egress_policy_hash")
                for worker in workers if isinstance(worker, dict)
            }
            if (
                len(policy_hashes) != 1
                or not next(iter(policy_hashes), None)
                or any(not worker.get("sandbox_id") for worker in workers if isinstance(worker, dict))
            ):
                reasons.append("approved-egress policy attestation is missing or inconsistent")
    declared_counts = summary.get("claim_tiers")
    if not isinstance(declared_counts, dict) or any(type(declared_counts.get(tier)) is not int or declared_counts[tier] != count for tier, count in counts.items()):
        reasons.append("persisted claim-tier counts do not match reloaded evidence")
    if summary.get("baseline_membership_hash") != baseline_membership_hash(rows):
        reasons.append("baseline campaign membership attestation is missing or mismatched")
    verification = summary.get("verify")
    if not isinstance(verification, dict):
        verification = {}
        reasons.append("verification attestation is missing")
    if verification.get("backend") != "hcnsec" or verification.get("skipped"):
        reasons.append("verification did not use the real HCNSEC backend")
    if verification.get("complete") is not True:
        reasons.append("verification is not attested complete")
    if verification.get("budget_exhausted") is not False:
        reasons.append("verification completion/deadline attestation is missing or exhausted")
    if type(verification.get("total")) is not int or verification.get("total") != len(rows) or type(verification.get("verified")) is not int or verification.get("verified") != len(rows):
        reasons.append("completed verification totals do not match campaign membership")
    if not isinstance(verification.get("errors"), list) or verification.get("errors"):
        reasons.append("verification errors are present or not attested")
    provider_execution = verification.get("provider_execution")
    provider_workers = (
        provider_execution.get("workers")
        if isinstance(provider_execution, dict) else None
    )
    if (
        not isinstance(provider_execution, dict)
        or type(provider_execution.get("calls")) is not int
        or provider_execution["calls"] < len(rows)
        or not isinstance(provider_workers, list)
        or len(provider_workers) != provider_execution.get("calls")
        or any(
            not isinstance(worker, dict)
            or worker.get("engine") != "hcnsec"
            or worker.get("status") != "completed"
            or worker.get("isolation_satisfied") is not True
            or worker.get("publishable") is not True
            for worker in (provider_workers or [])
        )
    ):
        reasons.append("real HCNSEC transport receipts are missing or incomplete")
    elif not isinstance(workers, list) or not all(
        worker in workers for worker in provider_workers
    ):
        reasons.append("HCNSEC transport receipts do not match campaign execution")
    invalid = [f.finding_id for f in rows if _ctx(f).get("campaign_id") != campaign_id or verification_receipt(f) is None or _ctx(f).get("claim_scope_error") or _ctx(f).get("claim_evidence_error")]
    if invalid:
        reasons.append(f"{len(invalid)} finding(s) lack matching completed verification provenance")
    status_counts = dict.fromkeys(("confirmed", "needs_review", "suspected_fp"), 0)
    for finding in rows:
        status_context = _ctx(finding).get("verification")
        status = status_context.get("status") if isinstance(status_context, dict) else None
        if status in status_counts:
            status_counts[status] += 1
    if any(key in verification and (type(verification[key]) is not int or verification[key] != count) for key, count in status_counts.items()):
        reasons.append("verification status counts do not match reloaded evidence")
    reasons = list(dict.fromkeys(reasons))
    shipped = [f for f in rows if counts and is_shipped(f)]
    publishable = not reasons
    # Even a healthy zero-hit run is not proof of clean posture. An observed
    # finding (including a proved historical fix) is required for a measured score.
    measured = publishable and bool(shipped)
    return {
        "campaign_id": campaign_id, "publishable": publishable, "degraded": not publishable,
        "degraded_reasons": reasons, "claim_tiers": counts,
        "findings": len(shipped) if publishable else 0,
        "diagnostic_findings_total": len(rows), "posture_score": posture_score(shipped) if measured else None,
        "posture_status": "observed" if measured else "unknown", "verification_counts": status_counts,
    }

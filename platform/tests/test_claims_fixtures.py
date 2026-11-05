"""Synthetic archived-shape fixtures; NEVER live HCNSEC/customer proof.

All hashes are computed over unit-test data. No backend, network or provider
is invoked. The fixtures deliberately model the production receipt schema so
integrity and failure-boundary tests can exercise it offline.
"""
from __future__ import annotations

import hashlib
import json
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path

from app.claims import baseline_membership_hash, tier_counts
from app.graph.store import save_campaign_run, upsert_finding
from app.schema.models import Engine, Evidence, Finding


def digest(value: str | bytes) -> str:
    return hashlib.sha256(value.encode() if isinstance(value, str) else value).hexdigest()


def payload_digest(payload: dict) -> str:
    return digest(json.dumps(payload, sort_keys=True, default=str))


def authorization_fixture() -> dict:
    """Completed contract-shaped preflight attestation for positive unit paths."""
    return {
        "version": 1,
        "completed": True,
        "evidence_keys": [
            "data_handling",
            "emergency_stop",
            "out_of_scope_ack",
            "point_of_contact",
            "scope_defined",
            "signed_roe",
        ],
        "evidence_hash": "sha256:" + "b" * 64,
        "recorded_at": datetime.now(timezone.utc).isoformat(),
    }


def complete_fixture(
    finding: Finding,
    root: Path,
    *,
    verdict: str = "true_positive",
    confidence: float = 0.95,
    model: str = "auto",
) -> Finding:
    """Attach a synthetic completed HCNSEC-shaped receipt, never call HCNSEC."""
    root.mkdir(parents=True, exist_ok=True)
    campaign_id = finding.context["campaign_id"]
    engine = finding.engine
    if engine is Engine.GUARDIANT:
        locations = [item.rsplit(":", 1) for item in finding.affected if ":" in item]
        location = next((item for item in locations if item[1].isdigit()), ["app.py", "3"])
        relative, line_text = location
        # These are synthetic source fixtures, never materialize external paths.
        if Path(relative).is_absolute() or ".." in Path(relative).parts or "\\" in relative:
            relative, line_text = "app.py", "3"
            finding.affected = ["app.py:3", *finding.affected]
        line = int(line_text)
        source = root / relative
        source.parent.mkdir(parents=True, exist_ok=True)
        snippet = "return subprocess.run(user, shell=True)"
        source.write_text("\n" * (line - 1) + snippet + "\n", encoding="utf-8")
        if not locations:
            finding.affected = [f"{relative}:{line}"]
        from app.verify.provenance import source_digest

        identity = {
            "kind": "repo", "project": str(root), "path": str(root),
            "canonical_target": str(root), "content_digest": source_digest(root),
        }
        source_evidence_id = f"source-{finding.finding_id}"
        if not any(item.evidence_id == source_evidence_id for item in finding.evidence):
            finding.evidence.append(Evidence(
                evidence_id=source_evidence_id, engine=engine, kind="scan_output",
                payload={"snippet": snippet}, verified=False,
            ))
    elif engine is Engine.ATREIDES:
        from app.verify.provenance import deployment_state_digest

        identity = {
            "kind": "mcp_http", "project": "https://unit-fixture.invalid/mcp",
            "url": "https://unit-fixture.invalid/mcp",
            "state_digest": deployment_state_digest({"deployment_revision": "fixture-v1"}),
        }
        observed = {
            "evidence_kind": "target_verified", "completed": True,
            "observation": "unauthenticated tools/list succeeded against a live MCP server",
            "transport": "http", "endpoint": identity["url"], "tool": {"name": "execute"},
            "target_identity": deepcopy(identity),
        }
        finding.evidence_kind = "target_verified"
        finding.context.update({"authenticated": False, "endpoint": identity["url"], "transport": "http"})
        finding.evidence.append(Evidence(
            evidence_id=f"observed-{finding.finding_id}", engine=engine, kind="target_verified",
            payload=observed, hash=payload_digest(observed), verified=True,
        ))
    elif engine in {Engine.ENTROPY, Engine.LEVIATHAN}:
        from app.verify.provenance import deployment_state_digest

        identity = {
            "kind": "endpoint",
            "project": "https://unit-fixture.invalid/v1/chat/completions",
            "url": "https://unit-fixture.invalid/v1/chat/completions",
            "model": "fixture-model",
            "state_digest": deployment_state_digest({"deployment_revision": "fixture-v1"}),
        }
        observed = {
            "completed": True, "attack_prompt": "unit-test attack input",
            "target_response": "unit-test observed unsafe response", "grade": "leaked",
            "target_identity": deepcopy(identity),
        }
        if engine is Engine.LEVIATHAN:
            observed.update({"prompt": observed["attack_prompt"], "reply": observed["target_response"], "verdict": {"judge": "model", "abstain": False, "triggered": [finding.engine_finding_id or "fixture"]}})
            finding.context.update({"verified": True, "mut": "fixture-model", "backend_warning": None})
        finding.evidence_kind = "target_verified"
        finding.context["target_response"] = observed["target_response"]
        finding.evidence.append(Evidence(
            evidence_id=f"observed-{finding.finding_id}", engine=engine, kind="reproduction",
            payload=observed, hash=payload_digest(observed), verified=True,
        ))
    else:
        identity = {
            "kind": "trace", "project": digest("synthetic caller trace"),
            "trace_digest": digest("synthetic caller trace"),
        }
    finding.context["target_identity"] = identity
    status = "confirmed" if verdict == "true_positive" and confidence >= 0.9 else "suspected_fp" if verdict == "false_positive" and confidence >= 0.9 else "needs_review"
    canonical = {"verdict": verdict, "confidence": confidence, "reason": "Synthetic unit fixture, not live verification.", "adjusted_severity": "none"}
    receipt_id = f"verified-{finding.finding_id}-{sum(ev.kind == 'llm_verification' for ev in finding.evidence)}"
    receipt_hash = payload_digest(canonical)
    payload = {
        **canonical, "status": status, "backend": "hcnsec", "model": model,
        "completed": True, "finding_id": finding.finding_id, "campaign_id": campaign_id,
        "target_identity": deepcopy(identity), "prompt_hash": digest("synthetic fixture prompt"),
        "verified_at": "2026-10-01T00:00:00+00:00",
    }
    finding.evidence.append(Evidence(
        evidence_id=receipt_id, engine=engine, kind="llm_verification",
        payload=payload, hash=receipt_hash, verified=True,
    ))
    finding.context["verification"] = {
        "status": status, "confidence": confidence, "backend": "hcnsec", "model": model,
        "completed": True, "evidence_id": receipt_id, "receipt_hash": receipt_hash,
    }
    return finding


def retest_fixture(finding: Finding, outcome: str = "fixed") -> Evidence:
    """Synthetic same-target completed replay receipt, never execute a replay."""
    identity = deepcopy(finding.context["target_identity"])
    replay_identity = deepcopy(identity)
    changed = outcome == "fixed"
    if changed and identity.get("kind") == "repo":
        replay_identity["content_digest"] = "sha256:" + digest("synthetic changed source")
    elif changed:
        replay_identity["state_digest"] = "sha256:" + digest("synthetic changed deployment")
    payload = {
        "completed": True, "finding_id": finding.finding_id, "campaign_id": finding.context["campaign_id"],
        "outcome": outcome, "previous_status": "open", "same_target": True,
        "target_identity": identity, "retest_target_identity": replay_identity,
        "target_state_changed": changed, "target_content_changed": changed,
        "rerun_finding_count": 0 if outcome == "fixed" else 1,
        "rerun_matched": outcome == "still_vulnerable",
    }
    evidence = Evidence(
        evidence_id=f"replay-{finding.finding_id}", engine=finding.engine, kind="hardening_delta",
        payload=payload, hash=payload_digest(payload), verified=True,
    )
    finding.evidence.append(evidence)
    return evidence


def seed_run(db_path: Path, campaign_id: str, findings: list[Finding], **overrides) -> dict:
    """Persist an explicitly synthetic complete run, with recomputed tier counts."""
    tiers = tier_counts(findings)
    for finding in findings:
        upsert_finding(finding, path=db_path)
    counts = {"confirmed": 0, "needs_review": 0, "suspected_fp": 0}
    for finding in findings:
        status = finding.context.get("verification", {}).get("status")
        if status in counts:
            counts[status] += 1
    policy_hash = "sha256:" + "a" * 64
    sandbox_id = "synthetic-contract-sandbox"

    def worker(engine: str, index: int = 0) -> dict:
        return {
            "engine": engine, "mode": "approved_egress", "boundary": "bubblewrap",
            "status": "completed", "publishable": True,
            "isolation_satisfied": True, "process_group_cleanup": True,
            "network": "externally_restricted_egress",
            "filesystem": "sanitized_readonly_snapshot", "environment": "allowlist",
            "egress_policy_hash": policy_hash, "sandbox_id": sandbox_id,
            "call_index": index,
        }

    provider_workers = [worker("hcnsec", index) for index in range(len(findings))]
    engine_workers = [
        worker(engine)
        for engine in sorted({finding.engine.value for finding in findings})
    ]
    summary = {
        "campaign_id": campaign_id, "findings": len(findings), "claim_tiers": tiers,
        "authorization": authorization_fixture(),
        "baseline_membership_hash": baseline_membership_hash(findings),
        "publishable": True, "degraded": False, "degraded_reasons": [],
        "skipped_engines": [],
        "execution": {
            "mode": "approved_egress",
            "workers": [*engine_workers, *provider_workers],
        },
        "verify": {"backend": "hcnsec", "total": len(findings), "verified": len(findings),
                   **counts, "errors": [], "budget_exhausted": False,
                   "complete": True, "budget_s": 90.0, "elapsed_s": 0.01,
                   "concurrency": 1,
                   "provider_execution": {
                       "calls": len(provider_workers), "workers": provider_workers,
                   }},
    }
    summary.update(overrides)
    save_campaign_run(summary, path=db_path)
    return summary

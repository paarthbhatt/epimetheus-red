"""Synthetic archived-shape fixtures; NEVER live HCNSEC/customer proof.

All hashes are computed over unit-test data. No backend, network or provider
is invoked. The fixtures deliberately model the production receipt schema so
integrity and failure-boundary tests can exercise it offline.
"""
from __future__ import annotations

import hashlib
import json
from copy import deepcopy
from pathlib import Path

from app.claims import tier_counts
from app.graph.store import save_campaign_run
from app.schema.models import Engine, Evidence, Finding


def digest(value: str | bytes) -> str:
    return hashlib.sha256(value.encode() if isinstance(value, str) else value).hexdigest()


def payload_digest(payload: dict) -> str:
    return digest(json.dumps(payload, sort_keys=True, default=str))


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

        identity = {"kind": "repo", "path": str(root), "canonical_target": str(root), "content_digest": source_digest(root)}
        finding.evidence.append(Evidence(
            evidence_id=f"source-{finding.finding_id}", engine=engine, kind="scan_output",
            payload={"snippet": snippet}, verified=False,
        ))
    elif engine is Engine.ATREIDES:
        identity = {"kind": "mcp_http", "url": "https://unit-fixture.invalid/mcp"}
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
        identity = {"kind": "endpoint", "url": "https://unit-fixture.invalid/v1/chat/completions", "model": "fixture-model"}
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
        identity = {"kind": "trace", "trace_digest": digest("synthetic caller trace")}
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
    changed = False
    if identity.get("kind") == "repo" and outcome == "fixed":
        replay_identity["content_digest"] = "sha256:" + digest("synthetic changed source")
        changed = True
    payload = {
        "completed": True, "finding_id": finding.finding_id, "campaign_id": finding.context["campaign_id"],
        "outcome": outcome, "previous_status": "open", "same_target": True,
        "target_identity": identity, "retest_target_identity": replay_identity,
        "target_content_changed": changed, "rerun_finding_count": 0 if outcome == "fixed" else 1,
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
    counts = {"confirmed": 0, "needs_review": 0, "suspected_fp": 0}
    for finding in findings:
        status = finding.context.get("verification", {}).get("status")
        if status in counts:
            counts[status] += 1
    summary = {
        "campaign_id": campaign_id, "findings": len(findings), "claim_tiers": tier_counts(findings),
        "publishable": True, "degraded": False, "degraded_reasons": [],
        "verify": {"backend": "hcnsec", "total": len(findings), "verified": len(findings),
                   **counts, "errors": [], "budget_exhausted": False,
                   "budget_s": 90.0, "elapsed_s": 0.01, "concurrency": 1},
    }
    summary.update(overrides)
    save_campaign_run(summary, path=db_path)
    return summary

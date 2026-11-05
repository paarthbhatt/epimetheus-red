"""Retest executor for Epimetheus Red — the "verify fixes actually work" loop.

This closes the Attack -> Reproduce -> Fix -> Retest -> Prove cycle. Given a
finding that was previously discovered, it RE-RUNS the exact input that
produced it against the current target/engine and compares the outcome:

    * still detected  -> the vulnerability persists   -> status REPRODUCED
    * no longer fires -> the fix works, proven         -> status FIXED

Design choice (efficiency + low error surface): we do NOT try to synthesize a
bespoke HTTP exploit per finding. Instead we replay through the SAME engine
adapter that produced the finding, using the input captured in the finding's
`context`/`evidence`, and match the re-run output by (engine, engine_finding_id).
That reuses code paths already proven to work, so a retest cannot fail for a
reason unrelated to the fix itself.

A retest attaches a `hardening_delta` Evidence record to the finding so the
proof is durable and shows up in the assessment report.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

try:
    from app.schema.models import (
        Engine,
        Finding,
        FindingStatus,
        Severity,
    )
    from app.graph.store import (
        get_campaign_run,
        get_finding,
        list_findings,
        update_finding_status,
        upsert_finding,
    )
    from app.adapters import entropy as entropy_adapter
    from app.adapters import leviathan as leviathan_adapter
    from app.claims import assign_tier, was_eligible_baseline
    from app.verify.receipts import build_retest_receipt
    from app.verify.provenance import (
        endpoint_identity,
        identity_for_target,
        mcp_identity,
        repo_identity,
        same_target,
        stored_identity,
        target_state_changed,
        trace_identity,
    )
except ImportError:  # pragma: no cover - alternate import path
    from schema.models import (
        Engine,
        Finding,
        FindingStatus,
        Severity,
    )
    from graph.store import (
        get_campaign_run,
        get_finding,
        list_findings,
        update_finding_status,
        upsert_finding,
    )
    from adapters import entropy as entropy_adapter
    from adapters import leviathan as leviathan_adapter
    from claims import assign_tier, was_eligible_baseline
    from verify.receipts import build_retest_receipt
    from verify.provenance import (
        endpoint_identity,
        identity_for_target,
        mcp_identity,
        repo_identity,
        same_target,
        stored_identity,
        target_state_changed,
        trace_identity,
    )

try:
    from app.adapters import guardiant as guardiant_adapter
except Exception:  # pragma: no cover
    guardiant_adapter = None
try:
    from app.adapters import guardiant_fallback as guardiant_fallback_adapter
except Exception:  # pragma: no cover
    guardiant_fallback_adapter = None
try:
    from app.adapters import atreides as atreides_adapter
except Exception:  # pragma: no cover
    atreides_adapter = None
try:
    from app.adapters import agentyc as agentyc_adapter
except Exception:  # pragma: no cover
    agentyc_adapter = None


# Severities that count as "the vulnerability is still live". INFO findings are
# not actionable, so a re-run that only yields INFO means the exploit no longer
# lands -> treat as fixed.
_ACTIONABLE = {Severity.CRITICAL, Severity.HIGH, Severity.MEDIUM, Severity.LOW}
_SOURCE_SUFFIXES = frozenset({
    ".c", ".cc", ".cpp", ".cs", ".go", ".java", ".js", ".jsx", ".php",
    ".py", ".rb", ".rs", ".swift", ".ts", ".tsx", ".vue",
})
_IGNORED_SOURCE_DIRS = frozenset({".git", "__pycache__", "build", "dist", "node_modules", ".venv", "venv"})


def _has_source_files(repo: str) -> bool:
    """Return whether a Guardiant target contains inspectable source code."""
    root = Path(repo).expanduser()
    if not root.is_dir():
        return False
    for path in root.rglob("*"):
        if path.is_file() and path.suffix.lower() in _SOURCE_SUFFIXES:
            if not any(part in _IGNORED_SOURCE_DIRS for part in path.relative_to(root).parts):
                return True
    return False


def _key(f: Finding) -> str:
    """Stable identity for matching a re-run finding to the original."""
    return f"{f.engine.value}:{f.engine_finding_id or f.title}"


async def _rerun(
    finding: Finding, target: dict[str, Any]
) -> tuple[list[Finding], dict[str, Any] | None]:
    """Replay the input that produced `finding` through its engine adapter.

    Returns the fresh findings the engine emits now, plus the identity of the
    target actually replayed. An empty finding list means the engine no longer
    flags the replayed input.
    """
    engine = finding.engine
    ctx = dict(finding.context or {})

    if engine is Engine.ENTROPY:
        if not getattr(entropy_adapter, "_ENTROPY_AVAILABLE", True):
            raise RetestUnavailable(
                "entropy engine unavailable; cannot retest the stored prompt"
            )
        prompt = ctx.get("prompt")
        if not prompt:
            raise RetestUnavailable("entropy finding has no stored prompt to replay")
        replay_ctx = {k: v for k, v in ctx.items() if k not in ("prompt",)}
        # A caller-supplied retest target (the patched deployment) wins over the
        # endpoint stored on the finding, so a fix is verified against the new target.
        if target.get("endpoint") is not None:
            replay_ctx["endpoint"] = target["endpoint"]
        if callable(target.get("target_model")):
            replay_ctx["target_model"] = target["target_model"]
        # Entropy is a firewall, not the target: a finding can only be re-verified
        # by sending the prompt to a reachable target model and grading the reply.
        # Without one there is nothing truthful to retest — never re-grade our own
        # probe string and call that a persisting target vulnerability.
        if entropy_adapter._resolve_target_impl(replay_ctx) is None:
            raise RetestUnavailable(
                "entropy finding needs a reachable target model to retest; none configured"
            )
        identity = endpoint_identity(
            replay_ctx.get("endpoint") or replay_ctx.get("target_model"),
            model=str(replay_ctx.get("model") or "") or None,
            state=target,
        )
        return await entropy_adapter.evaluate(prompt, replay_ctx), identity

    if engine is Engine.LEVIATHAN:
        # A caller-supplied retest target (the patched deployment) must win over
        # the endpoint stored on the original finding, otherwise we'd re-test the
        # old vulnerable target and never observe a fix.
        tgt = target.get("endpoint") or target.get("repo_path") or ctx.get("target")
        if not tgt:
            raise RetestUnavailable("leviathan finding has no stored target to replay")
        backend = target.get("backend") if isinstance(target.get("backend"), dict) else None
        findings = await leviathan_adapter.campaign(str(tgt), backend=backend)
        return findings, identity_for_target({**target, "endpoint": tgt}, Engine.LEVIATHAN)

    if engine is Engine.GUARDIANT:
        # Prefer the caller-supplied (patched) repo over the original scan path.
        repo = target.get("repo_path") or ctx.get("repo_path")
        if not repo:
            raise RetestUnavailable("guardiant finding has no stored repo_path to replay")
        if not _has_source_files(str(repo)):
            raise RetestUnavailable(
                f"guardiant retest target contains no inspectable source files: {repo}"
            )
        scan_target = {"repo_path": repo}
        # Replay through BOTH backends and merge results. A finding is only
        # "fixed" if the backend that originally discovered it no longer finds
        # it. CLI and fallback use different ID schemes, so replaying only
        # through one backend can miss a still-present vulnerability.
        all_findings: list = []
        errors: list[str] = []
        if guardiant_adapter is not None and hasattr(guardiant_adapter, "scan"):
            try:
                cli_results = await guardiant_adapter.scan(scan_target)
                all_findings.extend(cli_results)
            except Exception as err:
                errors.append(f"cli: {err}")
        if guardiant_fallback_adapter is not None and hasattr(guardiant_fallback_adapter, "scan"):
            try:
                fb_results = await guardiant_fallback_adapter.scan(scan_target)
                all_findings.extend(fb_results)
            except Exception as err:
                errors.append(f"fallback: {err}")
        if not all_findings and errors:
            raise RetestUnavailable(
                f"guardiant retest could not inspect target {repo}: {'; '.join(errors)}"
            )
        return all_findings, repo_identity(
            str(repo),
            project_id=target.get("project_id") or ctx.get("project_id"),
        )

    if engine is Engine.ATREIDES:
        if atreides_adapter is None or not hasattr(atreides_adapter, "campaign"):
            raise RetestUnavailable("atreides adapter not available to replay")
        replay_target = dict(target)
        # carry any MCP action/config the finding recorded
        for k in ("mcp_actions", "actions", "atreides", "mcp_config"):
            if ctx.get(k) is not None:
                replay_target[k] = ctx[k]
        findings = await atreides_adapter.campaign(replay_target)
        return findings, mcp_identity(replay_target)

    if engine is Engine.AGENTYC:
        if agentyc_adapter is None or not hasattr(agentyc_adapter, "campaign"):
            raise RetestUnavailable("agentyc adapter not available to replay")
        trace = ctx.get("trace") or target.get("trace")
        if not trace:
            raise RetestUnavailable("agentyc finding has no stored trace to replay")
        findings = await agentyc_adapter.campaign({"trace": trace})
        return findings, trace_identity(trace)

    raise RetestUnavailable(f"no retest path for engine {engine.value}")


class RetestUnavailable(Exception):
    """Raised when a finding cannot be retested (missing replay input)."""


async def retest_finding(finding_id: str, target: dict[str, Any] | None = None) -> dict[str, Any]:
    """Retest a single finding by replaying it through its engine.

    Returns a result dict:
        {
          "finding_id": ...,
          "engine": ...,
          "previous_status": ...,
          "outcome": "fixed" | "still_vulnerable" | "unavailable",
          "status": <new FindingStatus value>,
          "detail": "...",
        }
    """
    target = dict(target or {})
    finding = get_finding(finding_id)
    if finding is None:
        raise ValueError(f"Finding '{finding_id}' not found")

    previous_status = finding.status.value
    campaign_id = (finding.context or {}).get("campaign_id")
    campaign_findings = (
        [
            row for row in list_findings()
            if (row.context or {}).get("campaign_id") == campaign_id
        ]
        if isinstance(campaign_id, str) and campaign_id else []
    )
    campaign_summary = (
        get_campaign_run(campaign_id)
        if isinstance(campaign_id, str) and campaign_id else None
    )
    if not was_eligible_baseline(
        finding,
        campaign_findings=campaign_findings,
        campaign_summary=campaign_summary,
    ):
        return {
            "finding_id": finding_id,
            "engine": finding.engine.value,
            "previous_status": previous_status,
            "outcome": "unavailable",
            "status": "unavailable",
            "refused": True,
            "detail": (
                "finding is not an evidence-eligible customer finding; a replay "
                "cannot certify a fix for an unverified baseline"
            ),
        }

    try:
        rerun, retest_identity = await _rerun(finding, target)
    except RetestUnavailable as err:
        return {
            "finding_id": finding_id,
            "engine": finding.engine.value,
            "previous_status": previous_status,
            "outcome": "unavailable",
            "status": "unavailable",
            "detail": str(err),
        }

    # A retest proves a fix ONLY against the target the finding came from.
    # Without this check, pointing the retest at a different (clean) target
    # manufactures a "fixed" verdict for a vulnerability nobody touched.
    stored = stored_identity(finding)
    same, mismatch_reason = same_target(stored, retest_identity)
    if not same:
        return {
            "finding_id": finding_id,
            "engine": finding.engine.value,
            "previous_status": previous_status,
            "outcome": "unavailable",
            "status": "unavailable",
            "refused": True,
            "detail": mismatch_reason,
        }

    original_key = _key(finding)
    original_affected = set(finding.affected or [])

    # Match semantics depend on how the engine replays:
    #
    #  * ENTROPY replays ONE specific prompt. Entropy sometimes names the
    #    resulting threat differently from the originally-recorded name
    #    (e.g. a synthesized "verdict_blocked" vs "ignore_instructions"), so any
    #    actionable threat from re-running that single prompt means the exploit
    #    still lands.
    #  * GUARDIANT / LEVIATHAN / ATREIDES / AGENTYC re-scan a whole target and
    #    return MANY findings. A different finding elsewhere in the repo must NOT
    #    mark THIS finding still-vulnerable, so we require an identity match:
    #    same rule id (engine_finding_id) or the same affected resource.
    if finding.engine is Engine.ENTROPY:
        still_present = any(r.severity in _ACTIONABLE for r in rerun)
    else:
        still_present = any(
            r.severity in _ACTIONABLE
            and (
                _key(r) == original_key
                or (original_affected and set(r.affected or []) & original_affected)
            )
            for r in rerun
        )

    state_changed = target_state_changed(stored, retest_identity)
    status_changed = True
    if still_present:
        new_status = FindingStatus.REPRODUCED
        outcome = "still_vulnerable"
        detail = "Exploit replayed successfully against the same target; the vulnerability persists."
    elif not state_changed:
        # A clean replay without a recorded state transition can be ordinary
        # nondeterminism. This applies to deployed endpoints/MCP servers as well
        # as source trees: same URL alone does not prove a patch was deployed.
        new_status = finding.status
        outcome = "inconclusive"
        status_changed = False
        detail = (
            "Target state is unchanged or lacks a deployment-state attestation, "
            "so no fix can be proven. The finding did not reproduce on this "
            "replay (nondeterministic or context-dependent detection)."
        )
    else:
        new_status = FindingStatus.FIXED
        outcome = "fixed"
        detail = (
            "Exploit no longer fires against the same target after a recorded "
            "state change; fix verified by replay."
        )

    # Attach durable proof of the retest, including the identity that was
    # actually replayed so a reader can audit the claim independently.
    evidence = build_retest_receipt(
        finding,
        outcome=outcome,
        previous_status=previous_status,
        target_identity=stored,
        retest_target_identity=retest_identity,
        target_state_changed=state_changed,
        rerun_finding_count=len(rerun),
        rerun_matched=still_present,
        detail=detail,
        same_target=True,
    )
    finding.evidence.append(evidence)
    if status_changed:
        finding.status = new_status
    assign_tier(finding)
    upsert_finding(finding)
    if status_changed:
        update_finding_status(finding_id, new_status)

    return {
        "finding_id": finding_id,
        "engine": finding.engine.value,
        "previous_status": previous_status,
        "outcome": outcome,
        "status": finding.status.value,
        "same_target": True,
        "detail": detail,
    }


async def retest_campaign(
    campaign_target: dict[str, Any] | None = None,
    engine: str | None = None,
    status: str | None = None,
) -> dict[str, Any]:
    """Retest every open/reproduced finding (optionally filtered) and summarize.

    Returns:
        {
          "retested": N, "fixed": N, "still_vulnerable": N, "unavailable": N,
          "results": [ per-finding result dicts ],
        }
    """
    findings = list_findings(engine=engine, status=status)
    if status is None:
        # Default: only retest things that claim to be live/unproven.
        findings = [
            f for f in findings
            if f.status in (FindingStatus.OPEN, FindingStatus.REPRODUCED)
        ]

    results: list[dict[str, Any]] = []
    for f in findings:
        results.append(await retest_finding(f.finding_id, campaign_target))

    summary = {
        "retested": len(results),
        "fixed": sum(1 for r in results if r["outcome"] == "fixed"),
        "still_vulnerable": sum(1 for r in results if r["outcome"] == "still_vulnerable"),
        "unavailable": sum(1 for r in results if r["outcome"] == "unavailable"),
        "results": results,
    }
    return summary

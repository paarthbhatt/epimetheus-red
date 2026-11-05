"""Finding verification layer: thresholds + annotation (PLAN-PRECISION.md 1b).

Runs scanner findings through a VerifierBackend and annotates each finding:

    confirmed     high-confidence true positive
    needs_review  low-confidence or errored verification — human looks at it
    suspected_fp  high-confidence false positive (auto-triage candidate)

Thresholds below are NOT arbitrary: they are calibrated against the
external-validation corpus (external-validation/results/), 248 LLM-verified
verdicts from the proven omnirush configuration (0.93-0.95 mean confidence).
"""
from __future__ import annotations

import hashlib
import logging
import time
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Iterable

try:
    from app.schema.models import Evidence, Finding
    from app.claims import has_valid_dynamic_evidence
    from app.runtime.targets import read_target_text
    from app.verify.llm_verifier import (
        HcnsecBackend,
        _bounded_number,
        Verdict,
        VerifierBackend,
        VerifierError,
        build_verification_prompt,
        verdict_json_blob,
    )
except ImportError:  # direct-script execution fallback (repo convention)
    from schema.models import Evidence, Finding
    from claims import has_valid_dynamic_evidence
    from runtime.targets import read_target_text
    from verify.llm_verifier import (
        HcnsecBackend,
        _bounded_number,
        Verdict,
        VerifierBackend,
        VerifierError,
        build_verification_prompt,
        verdict_json_blob,
    )


# --------------------------------------------------------------------------
# Threshold constants — justified from the external-validation corpus
# --------------------------------------------------------------------------
#
# Corpus ground truth (external-validation/results/, Oct 2026 campaign):
#   * 248 successful verdicts: 212 burst + 36 postfix, ALL false_positive
#     (0 true positives on clean OSS repos — detector precision measured ~0).
#   * Confidence distribution of those 248 FPs:
#         227 at confidence >= 0.90  (91.5%)
#          21 at confidence <  0.90  (8.5%) — and every burst FP below 0.90
#                                    carries hedged reasoning ("does not
#                                    establish attacker control..."),
#                                    i.e. genuinely less-certain calls.
#   * FPs below 0.70 confidence: only 13/248 (5.2%).
#
# Consequences for calibration:
#   * CONFIRMED_MIN_CONFIDENCE = 0.90 — with the detector at ~0 precision on
#     clean repos, "confirmed" must mean "the verifier was as sure as it ever
#     gets": >= the band that captures 227/248 corpus verdicts. Setting it
#     lower would re-promote FPs into customer-visible "confirmed" findings —
#     the exact failure PLAN-PRECISION.md fixes. The cost of a missed TP is
#     only a needs_review row, never a lost finding.
#   * SUSPECTED_FP_MIN_CONFIDENCE = 0.90 — symmetric: 227/248 corpus FPs sit
#     at >= 0.90 and are safe to auto-triage; the 21 low-confidence FPs are
#     exactly the hedged ones, so they fall to needs_review instead of being
#     silently discarded.
#   * The 0.70-0.90 band is deliberately gray: corpus density there is thin
#     (2 verdicts in 0.7-0.85, 44 in 0.85-0.95) and the sub-0.90 FPs are the
#     hedged calls, so anything below 0.90 goes to a human (needs_review).
#
# These constants gate ANNOTATION ONLY — nothing is dropped, deleted, or
# hidden; every finding keeps its original severity/status.

CONFIRMED_MIN_CONFIDENCE = 0.90
SUSPECTED_FP_MIN_CONFIDENCE = 0.90

# Guard rail: a silently-kept invariant of the calibration above.
if SUSPECTED_FP_MIN_CONFIDENCE < CONFIRMED_MIN_CONFIDENCE:
    raise AssertionError(
        "suspected_fp threshold must be >= confirmed threshold: an "
        "auto-triaged FP needs at least as much confidence as an auto-confirmed TP"
    )

STATUS_CONFIRMED = "confirmed"
STATUS_NEEDS_REVIEW = "needs_review"
STATUS_SUSPECTED_FP = "suspected_fp"

EVIDENCE_KIND = "llm_verification"
SNIPPET_ANCHOR_FAILURE_REASON = "snippet-anchor validation failed"
DYNAMIC_EVIDENCE_FAILURE_REASON = "target-observation receipt validation failed"


def classify_verdict(v: Verdict) -> str:
    """Map a Verdict to a verification status via the corpus-calibrated thresholds."""
    if v.verdict == "true_positive":
        return STATUS_CONFIRMED if v.confidence >= CONFIRMED_MIN_CONFIDENCE else STATUS_NEEDS_REVIEW
    if v.verdict == "false_positive":
        return (
            STATUS_SUSPECTED_FP
            if v.confidence >= SUSPECTED_FP_MIN_CONFIDENCE
            else STATUS_NEEDS_REVIEW
        )
    return STATUS_NEEDS_REVIEW  # unclear/garbage verdicts always go to a human


def _iter_payload_snippets(payload: Any):
    """Yield non-empty snippets from the platform and native evidence shapes."""
    if isinstance(payload, dict):
        snippet = payload.get("snippet")
        if isinstance(snippet, str) and snippet.strip():
            yield snippet
        for nested in payload.values():
            if isinstance(nested, (dict, list, tuple)):
                yield from _iter_payload_snippets(nested)
    elif isinstance(payload, (list, tuple)):
        for item in payload:
            yield from _iter_payload_snippets(item)


def _finding_location(finding: Finding) -> tuple[str, int] | None:
    """Return the first parseable ``file:line`` location on a finding."""
    for affected in finding.affected:
        if not isinstance(affected, str) or ":" not in affected:
            continue
        file_name, line_text = affected.rsplit(":", 1)
        try:
            line = int(line_text)
        except ValueError:
            continue
        if file_name and line > 0:
            return file_name, line
    return None


def _has_snippet_anchor(finding: Finding, repo_path: str | None) -> bool:
    """Check that an evidence snippet is present at the cited source location.

    Snippets are compared using stripped line text and exact containment. The
    cited line and its three-line neighborhood are the only source text used;
    a snippet elsewhere in the file cannot make a finding shippable.
    """
    if not repo_path:
        return False
    location = _finding_location(finding)
    if location is None:
        return False
    file_name, line = location
    try:
        source_lines = read_target_text(repo_path, file_name, errors="strict").splitlines()
    except (OSError, UnicodeError, ValueError):
        return False

    start = max(0, line - 1 - 3)
    end = min(len(source_lines), line - 1 + 3 + 1)
    window = "\n".join(source_line.strip() for source_line in source_lines[start:end])
    for evidence in finding.evidence:
        for raw_snippet in _iter_payload_snippets(evidence.payload):
            snippet = "\n".join(part.strip() for part in raw_snippet.splitlines()).strip()
            if snippet and snippet in window:
                return True
    return False


class VerificationBatch(list[Finding]):
    """List-compatible diagnostics with an explicit completion attestation."""

    def __init__(self, findings: list[Finding], summary: dict[str, Any]) -> None:
        super().__init__(findings)
        self.summary = summary


def verify_findings(
    findings: Iterable[Finding],
    backend: VerifierBackend,
    repo_path: str | None = None,
    store_path: str | Path | None = None,
    batch: bool = True,
    *,
    budget_s: float | None = None,
    max_workers: int | None = None,
    progress_callback: Callable[[dict[str, Any]], None] | None = None,
) -> VerificationBatch:
    """Verify findings through `backend` and annotate them in place.

    Returns the same finding objects, each carrying:

        context['verification'] = {status, confidence, backend, [model], [error]}

    and — when store_path is given — an Evidence entry upserted into the
    Epimetheus Red graph store and mirrored on the finding:

        Evidence(kind='llm_verification',
                 hash=sha256(canonical verdict JSON),
                 payload=verdict fields + backend + model,
                 verified=True)

    batch=True (default): backend errors are contained per finding — the
    failed finding is annotated needs_review (error recorded in context)
    and the run continues. batch=False: strict mode, re-raises on the first
    failure for callers that want all-or-nothing verification.

    Findings are never dropped and severity/status are never rewritten:
    this layer annotates only (Finding schema backward-compatible).
    """
    # HCNSEC transport has a hard process timeout. Other backend hooks are
    # diagnostic/test seams only; they must never qualify customer findings.
    annotated = list(findings)
    if type(backend) is HcnsecBackend:
        backend.reset_transport_receipts()
    budget = _bounded_number("ER_VERIFY_BUDGET_S", budget_s, 240, 0.001, 600)
    concurrency = int(_bounded_number(
        "ER_VERIFY_CONCURRENCY", max_workers,
        3 if isinstance(backend, HcnsecBackend) else 1, 1, 4, integer=True,
    ))
    if not batch:
        concurrency = 1
    started = time.monotonic()
    deadline = started + budget
    logger = logging.getLogger(__name__)
    completed_indices: set[int] = set()
    budget_exhausted = False

    def emit(event: str, index: int | None = None, **details: Any) -> None:
        record: dict[str, Any] = {
            "event": event, "total": len(annotated),
            "processed": len(completed_indices), "backend": backend.name,
            "elapsed_s": round(time.monotonic() - started, 3), **details,
        }
        if index is not None:
            record.update(finding_id=annotated[index].finding_id, index=index + 1)
        logger.info("LLM verification %s finding=%s processed=%d/%d elapsed=%.2fs",
                    event, record.get("finding_id", "-"), record["processed"],
                    record["total"], record["elapsed_s"])
        if progress_callback is not None:
            try:
                progress_callback(record)
            except Exception:
                logger.warning("LLM verification progress callback failed")

    def request(index: int) -> tuple[str, Verdict]:
        prompt = build_verification_prompt(annotated[index], repo_path=repo_path)
        if time.monotonic() >= deadline:
            raise VerifierError("verification budget exhausted before request")
        verdict = (backend.verify(prompt, deadline=deadline)
                   if isinstance(backend, HcnsecBackend) else backend.verify(prompt))
        return prompt, verdict

    def record_error(index: int, error: Exception) -> None:
        finding = annotated[index]
        detail = str(error)
        secret = getattr(backend, "api_key", "")
        if secret:
            detail = detail.replace(secret, "[REDACTED]")
        finding.context = {**(finding.context or {}), "verification": {
            "status": STATUS_NEEDS_REVIEW, "completed": False,
            "backend": backend.name, "model": backend.model, "error": detail,
        }}
        completed_indices.add(index)
        if store_path is not None:
            upsert_finding(finding, path=store_path)
        emit("error", index)

    def record_verdict(index: int, prompt: str, verdict: Verdict) -> None:
        finding = annotated[index]
        if not isinstance(verdict, Verdict):
            raise VerifierError("backend returned a malformed verdict")
        status = classify_verdict(verdict)
        verified_at = datetime.now(timezone.utc).isoformat()
        blob = verdict_json_blob(verdict)
        receipt_hash = hashlib.sha256(blob.encode()).hexdigest()
        prompt_hash = hashlib.sha256(prompt.encode()).hexdigest()
        receipt_id = hashlib.sha256((blob + prompt_hash + verified_at).encode()).hexdigest()[:16]
        evidence_id = f"{finding.finding_id}-llm-verify-{receipt_id}"
        info: dict[str, Any] = {
            "status": status, "completed": True, "confidence": verdict.confidence,
            "verdict": verdict.verdict, "backend": backend.name, "model": backend.model,
            "evidence_id": evidence_id, "verified_at": verified_at,
            "prompt_hash": prompt_hash, "receipt_hash": receipt_hash,
        }
        if status == STATUS_CONFIRMED:
            identity = (finding.context or {}).get("target_identity", {})
            is_repo_finding = (
                isinstance(identity, dict) and identity.get("kind") == "repo"
            ) or (
                bool(repo_path)
                and getattr(finding.engine, "value", str(finding.engine)) == "guardiant"
            )
            if is_repo_finding:
                if not _has_snippet_anchor(finding, repo_path):
                    info.update(status=STATUS_NEEDS_REVIEW, reason=SNIPPET_ANCHOR_FAILURE_REASON)
            elif not has_valid_dynamic_evidence(finding):
                info.update(
                    status=STATUS_NEEDS_REVIEW,
                    reason=DYNAMIC_EVIDENCE_FAILURE_REASON,
                )
        evidence = Evidence(
            evidence_id=evidence_id, kind=EVIDENCE_KIND, engine=finding.engine,
            hash=receipt_hash, verified=True,
            payload={**verdict.to_json_dict(), "backend": backend.name, "model": backend.model,
                     "completed": True, "finding_id": finding.finding_id,
                     "campaign_id": (finding.context or {}).get("campaign_id"),
                     "prompt_hash": prompt_hash, "verified_at": verified_at,
                     "target_identity": (finding.context or {}).get("target_identity")},
        )
        finding.context = {**(finding.context or {}), "verification": info}
        finding.evidence = [*finding.evidence, evidence]
        completed_indices.add(index)
        if store_path is not None:
            upsert_finding(finding, path=store_path)
        emit("completed", index, status=info["status"])

    executor = ThreadPoolExecutor(max_workers=concurrency, thread_name_prefix="llm-verify")
    pending: dict[Any, int] = {}
    next_index = 0
    try:
        while next_index < len(annotated) or pending:
            while (next_index < len(annotated) and len(pending) < concurrency
                   and time.monotonic() < deadline):
                index = next_index
                next_index += 1
                emit("start", index)
                pending[executor.submit(request, index)] = index
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                budget_exhausted = True
                break
            if not pending:
                break
            done, _ = wait(pending, timeout=remaining, return_when=FIRST_COMPLETED)
            if not done or time.monotonic() >= deadline:
                budget_exhausted = True
                break
            for future in sorted(done, key=lambda item: pending[item]):
                index = pending.pop(future)
                try:
                    prompt, verdict = future.result()
                    record_verdict(index, prompt, verdict)
                except Exception as exc:
                    error = exc if isinstance(exc, VerifierError) else VerifierError(
                        f"verification failed: {type(exc).__name__}: {exc}")
                    if not batch:
                        raise error from exc
                    record_error(index, error)
        if budget_exhausted:
            emit("budget_exhausted")
            for index in range(len(annotated)):
                if index not in completed_indices:
                    record_error(index, VerifierError("verification budget exhausted; no verdict"))
            if not batch:
                raise VerifierError("verification budget exhausted; assessment incomplete")
    finally:
        for future in pending:
            future.cancel()
        # Never wait for obsolete transports or let late results annotate data.
        # Live HCNSEC subprocesses self-terminate by the same remaining deadline.
        executor.shutdown(wait=False, cancel_futures=True)

    errors = [{"finding_id": f.finding_id, "error": f.context["verification"]["error"]}
              for f in annotated if f.context.get("verification", {}).get("error")]
    verified = sum(f.context.get("verification", {}).get("completed") is True for f in annotated)
    status_counts = {
        STATUS_CONFIRMED: 0,
        STATUS_NEEDS_REVIEW: 0,
        STATUS_SUSPECTED_FP: 0,
    }
    for finding in annotated:
        status = (finding.context or {}).get("verification", {}).get("status")
        if status in status_counts:
            status_counts[status] += 1
    summary = {
        "backend": backend.name, "model": backend.model, "total": len(annotated),
        "verified": verified, "errors": errors, "budget_exhausted": budget_exhausted,
        "complete": not errors and verified == len(annotated),
        "budget_s": budget, "elapsed_s": round(time.monotonic() - started, 3),
        "concurrency": concurrency, **status_counts,
    }
    if type(backend) is HcnsecBackend:
        receipts = backend.transport_receipts()
        summary["provider_execution"] = {
            "calls": len(receipts),
            "workers": receipts,
        }
    emit("finished", verified=verified, errors=len(errors))
    return VerificationBatch(annotated, summary)


# store.py integration lives in app/graph/store.py (upsert_finding persists
# evidence[] + context verbatim); imported at the bottom to avoid any
# import-cycle ambiguity with package-relative fallbacks above.
try:
    from app.graph.store import upsert_finding
except ImportError:  # pragma: no cover
    from graph.store import upsert_finding

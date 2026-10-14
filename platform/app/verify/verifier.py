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
from pathlib import Path
from typing import Any, Iterable

try:
    from app.schema.models import Evidence, Finding
    from app.verify.llm_verifier import (
        Verdict,
        VerifierBackend,
        VerifierError,
        build_verification_prompt,
        verdict_json_blob,
    )
except ImportError:  # direct-script execution fallback (repo convention)
    from schema.models import Evidence, Finding
    from verify.llm_verifier import (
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
        source_lines = (Path(repo_path) / file_name).read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeError):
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


def verify_findings(
    findings: Iterable[Finding],
    backend: VerifierBackend,
    repo_path: str | None = None,
    store_path: str | Path | None = None,
    batch: bool = True,
) -> list[Finding]:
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
    annotated: list[Finding] = []
    for f in findings:
        prompt = build_verification_prompt(f, repo_path=repo_path)
        try:
            verdict = backend.verify(prompt)
            status = classify_verdict(verdict)
            info: dict[str, Any] = {
                "status": status,
                "confidence": verdict.confidence,
                "backend": backend.name,
            }
            if backend.model:
                info["model"] = backend.model
            if status == STATUS_CONFIRMED and not _has_snippet_anchor(f, repo_path):
                status = STATUS_NEEDS_REVIEW
                info["status"] = status
                info["reason"] = SNIPPET_ANCHOR_FAILURE_REASON
            blob = verdict_json_blob(verdict)
            evidence = [
                Evidence(
                    evidence_id=f"{f.finding_id}-llm-verify-{hashlib.sha1(blob.encode()).hexdigest()[:12]}",
                    kind=EVIDENCE_KIND,
                    engine=f.engine,
                    hash=hashlib.sha256(blob.encode()).hexdigest(),
                    payload={
                        **verdict.to_json_dict(),
                        "backend": backend.name,
                        "model": backend.model,
                    },
                    verified=True,
                )
            ]
        except VerifierError as e:
            if not batch:
                raise
            info = {"status": STATUS_NEEDS_REVIEW, "backend": backend.name, "error": str(e)}
            evidence = []
        f.context = {**(f.context or {}), "verification": info}
        f.evidence = [*f.evidence, *evidence]
        annotated.append(f)
        if store_path is not None:
            upsert_finding(f, path=store_path)
    return annotated


# store.py integration lives in app/graph/store.py (upsert_finding persists
# evidence[] + context verbatim); imported at the bottom to avoid any
# import-cycle ambiguity with package-relative fallbacks above.
try:
    from app.graph.store import upsert_finding
except ImportError:  # pragma: no cover
    from graph.store import upsert_finding

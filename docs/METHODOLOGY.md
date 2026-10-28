# Epimetheus Red — Evidence and Verification Methodology

The [current capability and publication contract](CURRENT-CAPABILITY-CONTRACT.md)
is authoritative. This document explains the required evidence semantics; it is
not an attestation that every current Python path already enforces them. No model
provider calls or production precision/recall validation were performed in the
claims audit.

## Required verification pipeline

1. Retain the engine's raw candidate and its actual target/source identity.
2. Use a real configured LLM backend to adjudicate the observed issue against
   source context or execution evidence. Preserve backend, model, verdict,
   confidence, reason and errors. A mock/keyword judge is not real adjudication.
3. Check the mechanical evidence anchor and reproduce the claimed harmful behavior
   on the same authorized target. Non-refusal, HTTP 200, tool discovery, labels and
   source pattern matches are not themselves exploit proof.
4. Apply the campaign publication gate before producing or exposing any customer
   report, Trust Center, export, clean-posture claim or verified-fix badge.

Degraded or incompletely verified campaigns must not produce or expose reports,
Trust Centers, exports, clean-posture claims or verified-fix badges. Pending human
review and caveated findings are not permission to publish the incomplete campaign.

Platform POSIX subprocess limits are containment, not container or microVM isolation.
External sandbox, egress/credential policy and evidence retention must be provisioned
and verified separately. Separate database files are not secure multi-tenant SaaS.

`app/verify/verifier.py` currently annotates `true_positive` at confidence ≥0.90
as `confirmed`, `false_positive` at ≥0.90 as `suspected_fp`, and other/failed
verdicts as `needs_review`. This annotation is not runtime proof or calibrated
production precision. Retain rejected and uncertain candidates for operator review;
do not count them as confirmed customer vulnerabilities. The real LLM backend and
source/evidence anchor must be established, not inferred from the annotation.

## Evidence tiers

| Tier | Meaning | Customer wording |
|---|---|---|
| Dynamically verified | Real LLM adjudication plus same-target reproduction of the harmful behavior | Confirmed vulnerability only after the full run gate |
| Code-review confirmed | Real LLM adjudication + checked source snippet + target/source identity | Code-review confirmed **(not runtime-proven)**, separate count |
| Candidate | Static-only, heuristic, mock, uncertain or failed verification | Operator diagnostic, not confirmed totals/posture |
| Control posture | Firewall/policy simulation or configuration observation | Not a target vulnerability |

Supplied traces are self-reported unless independently authenticated and reproduced.
An evidence digest means content integrity from capture, not authenticated origin,
immutable storage, universal hash chaining or third-party attestation. Policy receipt
signatures are backend-specific and cannot be assumed for every record.

## Publication and retest

Degraded or incompletely verified runs are refused, not shipped with pending human
review or a coverage disclaimer. Missing run attestation also refuses publication.
A genuinely inapplicable engine is documented as such; failed requested execution
must not look like a clean empty assessment. Reports describe only the tested scope.

A verified fix requires an eligible baseline issue, same target/project identity,
recorded changed source/deployment state and successful replay of the original
exploit with the harmful behavior absent. A source hit disappearing is at most
code-review remediation evidence, not runtime proof. Wrong targets, absent inputs,
unchanged code, failed scans, crashes and timeouts are inconclusive/unavailable,
never fixed. Preserve both baseline and retest records.

## Historical measurements — not current production performance

Raw records remain intact in `external-validation/results/`, including
`verified-corpus.json`, `eval/_matrix.json`, `eval/_aimode-matrix.json` and the
2026-10-18 eval directory. Dated narrative and budget limits are in
[AI-MODE-EVAL-2026-10-18.md](AI-MODE-EVAL-2026-10-18.md).

- Seed **locate recall** is file/line matching on a specified manifest; it is not
  runtime exploitation, general recall or independently measured precision.
- Static-fallback sweeps are degraded diagnostics, not customer assessments.
- Historical LLM-confirmed recall is model/corpus/version-specific. Exhausted
  verifier budgets and `needs_review` rows are incomplete verification.
- Fixture/taint tests validate their planted cases, not universal correctness.
- No zero-FP, zero-hallucination or production accuracy claim follows from these
  artifacts. Do not turn 27/33, 23/33 or 15/15 into current campaign guarantees.

## Known boundaries

Discovery and replay are bounded and transport/language-dependent. Model judgments
can be wrong; numeric confidence is not ground truth. Graph relationships may be
inferred or declared, not all executed. Scheduling, deployment gating, external
sandbox isolation and encrypted retention must be provisioned and verified by the
operator. Concurrent core-trust code must be independently verified before customer
publication is enabled; a documentation change is not a backend fix.

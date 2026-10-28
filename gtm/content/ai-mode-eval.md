# Historical AI-mode eval: seeded locations, incomplete verification

> **HISTORICAL DIAGNOSTIC — not a current capability attestation or publishable
> customer assessment.** The 2026-10-18 artifacts are preserved. This article is
> a bounded measurement summary, not a production precision/recall claim.

## What the historical record measured

The targets were intentionally vulnerable public applications with seed manifests:
`damn-vulnerable-MCP-server` and `vulnerable-node`. Locate recall used file/line
matching near a seed; it did not establish runtime exploitation. Stored result
metadata records Guardiant mode **`cli+fallback+taint`**, not proof that every
finding arose from successful real AI execution.

| Target | Raw annotations | Located seeds | Historical confirmed annotation recall |
|---|---|---|---|
| damn-vulnerable-MCP-server | 51 | 8/8 | 7/8 |
| vulnerable-node | 46 | 7/7 | Not established: seed verification budget incomplete |

The recorded 15/15 located seeds are a scoped historical location result, not
15 runtime-confirmed vulnerabilities, complete coverage or general production recall.

## Why this was not an eligible customer campaign

The stored verifier counts are **25 confirmed, 13 needs_review, 13 suspected_fp**
for the MCP target, and **0 confirmed, 39 needs_review, 7 suspected_fp** for Node.
The pair used a 60-call budget, with 51 calls on the first target and nine on the
continuation. Stored usage is 114,909 verifier tokens; scanner cost remains unknown.
The Node result explicitly records exhausted verification and a lower-bound annotation
score, not a fully measured confirmed recall.

Both legacy results nevertheless set `degraded: false` and the verify stage to
`completed`. Those labels do **not** establish completeness: fallback participation,
uncertain rows and the exhausted budget prevent this artifact from satisfying the
current publication contract. Do not reuse its old report/Trust Center exports as
customer assurance or extrapolate a zero-FP/zero-hallucination claim.

## Current required evidence policy

A customer confirmed vulnerability requires **real LLM adjudication plus same-target
reproduction** of the claimed harmful behavior and a complete eligible campaign.
Code-review confirmed issues are separately **not runtime-proven**, with checked
source snippets and target identity. Static-only hits, `needs_review`, policy posture,
mock judgments and supplied traces are not confirmed vulnerabilities.

A degraded or incompletely verified campaign must not produce or expose reports,
Trust Centers, exports, clean-posture claims or verified-fix badges. Pending human
review, a budget percentage or a caveat is not a waiver. A fix also needs an eligible
baseline, changed same-target state and completed original-exploit replay; vanished
source hits, absent targets and timeouts are not proof.

## Preserved research record

Raw files remain under `external-validation/results/eval/aimode-2026-10-18/`, including
`result.json`, `_aimode-2026-10-18.json` and the original bundles. The dated narrative
is [docs/AI-MODE-EVAL-2026-10-18.md](https://github.com/paarthbhatt/epimetheus-red/blob/master/docs/AI-MODE-EVAL-2026-10-18.md).
Original article prose is quarantined in `gtm/historical-samples/ai-mode-eval-legacy.md`.

No new provider calls, corpus sweep, accuracy measurement or core-trust acceptance
was performed for this claims correction. Future evidence must be independently
verified rather than inferred from these historical labels.

# Current capability and publication contract

**Status: required policy, not an end-to-end production attestation.** This is the
current source for Epimetheus Red product, operator and sales wording. Source code
or a passing fixture test establishes an implementation boundary; it does not
establish the outcome of a customer campaign. This claims audit made no model
provider calls and does not certify concurrent core-trust changes.

## What exists, and what it does not establish

Epimetheus Red is a single-operator assessment backend with a local dashboard,
CLI, unified finding/evidence model, SQLite graph and six adapter integrations:
Guardiant, Entropy, Leviathan, Atreides, Agentyc and Hunter. The five upstream
engines are Git submodules; Hunter is platform code. An adapter being present is
not evidence that it ran successfully, is applicable, or completely tests a target.

Discovery is bounded source/surface analysis. Graph edges may represent discovered
relationships, declared manifests or observed executions; connectivity alone is
not an independently reproduced exploit chain. Repeat campaigns and comparison
code exist; scheduling and deployment gates must be supplied and verified by the
operator. There is no promised always-on monitoring, complete coverage, hosted
multi-tenant SaaS, automatic patch PR service or certification.

Engine boundaries:

- **Guardiant:** source candidates from the CLI, AI scan and deterministic checks.
  Requested AI execution must actually complete; an environment flag or mode string
  alone is not proof. Static fallback or failed/partial AI execution is diagnostic,
  degraded output, never a substitute customer assessment.
- **Entropy:** firewall screening is control posture, not a target vulnerability.
  The inspected adapter uses a refusal-marker heuristic over a target reply. An
  observed non-refusal is not by itself proof that the attack objective succeeded;
  real LLM adjudication and target-bound reproduction are required before shipping.
- **Leviathan:** a live target backend and an actual model judge are required for
  customer claims. Mock/offline targets, keyword grading, abstentions and backend
  errors are diagnostic candidates, not verified model vulnerabilities.
- **Atreides:** tool discovery, policy decisions and receipts have different
  meanings. `tools/list` availability or a policy simulation does not prove an
  authorization bypass; impact and, for authz, two distinct principals must be
  demonstrated in the authorized target context. Signatures are not universal.
- **Agentyc:** supplied trace analysis is not instrumentation or proof of real agent
  execution. Hashing a submitted trace protects integrity after ingestion; it does
  not authenticate its origin or verify the described runtime action.
- **Hunter:** bounded, scope-checked URL reconnaissance and candidate playbooks.
  Receipts, mechanical anchors, real LLM adjudication and two-principal evidence
  where relevant are required. A declared H0–H7 phase or generated replay command
  does not mean the complete manual bug-bounty methodology was executed.

## Evidence tiers and customer finding eligibility

Customer-facing **confirmed vulnerability** wording requires all of:

1. Actual successful **real LLM adjudication** of the observed issue, with backend,
   model, verdict, confidence and evidence retained. `true_positive` at the current
   0.90 annotation threshold is a necessary signal, not ground truth or calibrated
   production precision. Missing, mock, failed, abstained or exhausted verification
   is not confirmation.
2. **Same-target reproduction** demonstrating the claimed bad behavior against the
   authorized target, with the actual target identity and request/response or
   equivalent execution evidence. A flag named `verified`, an HTTP 200, a generic
   non-refusal or a matching file location is insufficient.
3. A complete recorded campaign attestation satisfying the publication gate below.

A separately labelled **code-review confirmed (not runtime-proven)** issue may be
included as code-review evidence when real LLM adjudication, a mechanically checked
source snippet and the target/source identity are present. Never call it a
runtime-confirmed exploit, merge its count into dynamically verified totals, or
imply it reproduced. Static-only hits, `needs_review`, suspected false positives,
policy evaluations, mock judgments and self-reported traces remain candidates or
control posture. They do not count as confirmed vulnerabilities, improve a clean
posture score or certify a fix. Preserve diagnostic records for operator review.

## Fail-closed publication

A **degraded or incompletely verified campaign must not produce or expose customer
reports, Trust Centers, exports, clean-posture claims or verified-fix badges**.
A disclaimer, manual sign-off or a percentage of successful verdicts does not
repair missing execution/verification. No "ship with pending review" exception.

Before publication, inspect the persisted run and its evidence, not only CLI exit
status or renderer output. Require an explicit positive publication decision,
`degraded: false`, empty `degraded_reasons`, successful real AI/LLM work for the
requested scope, and complete verification/reproduction evidence for the claims.
Missing attestation is a refusal, not a legacy compatibility permission.

A genuinely inapplicable engine is **not applicable**, with a reason and scope
boundary; a requested engine that could not run is **degraded/failed**. Partial
coverage must not masquerade as an empty clean assessment. A complete assessment
with no eligible findings may describe only what was tested and observed, not
"no vulnerabilities" or guaranteed security. Raw diagnostics stay operator-only.

## What a verified fix means

`fixed` is a proof claim, not a triage button or a scanner match disappearing.
Require an originally eligible issue, the same project/target identity, a recorded
changed source/deployment state, and successful replay of the original exploit
with the harmful behavior absent. Retain baseline, patched target and replay
receipts separately, including how identity equivalence was established.

Wrong or absent targets, incomplete scans, timeouts, crashes, unreachable endpoints,
unchanged code and missing replay inputs are unavailable/inconclusive/refused;
never a verified fix. A successful HTTP refusal proves only that tested request
was refused in that context, not universal authorization or prompt-injection
protection. A source snippet change can support a code-review remediation note,
not runtime proof. Tamper-evident records are not immutable independent attestations.

## Containment versus isolation

`platform/app/runtime/executor.py` now fails closed around a Linux bubblewrap
user/PID/mount boundary, read-only target snapshots and an environment allowlist.
`hardened` denies network. `approved_egress` shares the disposable host's network
namespace only after validating a short-lived, permission-protected policy naming
exact target/provider hosts and an externally applied firewall ruleset. The
platform records that policy hash and ruleset identifier; it does **not** create or
independently verify the firewall. `local_unsafe` remains diagnostic-only.

This is not a container/microVM, encrypted retention, immutable storage or
per-customer security isolation. Separate DB files/registry rows are operational
separation, not hosted tenancy. A policy JSON without the named firewall actually
being active is a false operator attestation and must never be used for client work.

For real client work the operator must provision and verify an external disposable
sandbox, authorized staging scope, minimal credentials, explicit model routing and
budget, protected evidence storage and agreed retention/deletion. Never advertise
these requirements as verified controls merely because code/configuration exists.

## Historical research and samples

Dated evals, audits, dry runs, outreach and films are historical, not current
capability attestations. Raw benchmark/evidence artifacts remain unchanged.
Locate recall is file/line matching on a specified seeded corpus, not runtime
exploitability or production recall. A partially verified benchmark is not a
publishable customer campaign. No zero-FP, zero-hallucination or general accuracy
claim follows from those runs. The 27/33, 23/33 and 15/15 results remain historical
measurements with their original modes, scope and budget limitations.

The legacy SupportBot sample is a deterministic-stub demo. Its raw scanner findings,
posture deltas and legacy `fixed` receipt do not establish the current eligibility
contract. Its customer report and Trust Center metrics are withheld from the public
site. A historical demonstration may be labelled as such; it is not a customer
security assessment or proof that a real model executed the refund.

## Implementation anchors and limits of this audit

| Boundary | Source to inspect |
|---|---|
| Finding tier partitioning | `platform/app/claims.py`: `tier_of`, `split_findings` |
| LLM annotation + snippet anchor | `platform/app/verify/verifier.py`: `classify_verdict`, `verify_findings`, `_has_snippet_anchor` |
| Campaign/run attestation | `platform/app/campaign/runner.py`; `platform/app/graph/store.py`: `get_campaign_run` |
| Report gate | `platform/app/report/generator.py`: `_report_context`; `platform/app/report/html.py` |
| Trust Center gate | `platform/app/trust/center.py`; `platform/app/routes/findings.py` |
| Target identity and retest | `platform/app/verify/provenance.py`; `platform/app/retest/executor.py`: `retest_finding` |
| Execution boundary and approved egress | `platform/app/runtime/executor.py`; `platform/app/runtime/profile.py` |
| Engine semantics | `platform/app/adapters/{guardiant,entropy,leviathan,atreides,agentyc}.py`; `platform/app/hunter/` |

The receipt, verification, publication, lifecycle and retest paths now enforce this
contract in offline tests, including wrong-target, unchanged-state, synthetic
transport and incomplete-verification refusals. This is implementation evidence,
not a claim that a real provider-backed customer assessment has succeeded. Keep
customer publication blocked until the provider-gated reference run records a
positive persisted assessment through normal product code.

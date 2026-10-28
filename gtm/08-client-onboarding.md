# Client onboarding — required evidence gates

**Active policy.** Use
[docs/ONBOARDING-CHECKLIST.md](../docs/ONBOARDING-CHECKLIST.md) as the run card and
[CURRENT-CAPABILITY-CONTRACT.md](../docs/CURRENT-CAPABILITY-CONTRACT.md) as the contract.
Historical onboarding timelines and dry runs do not establish current enforcement.

## Client journey

1. Agree written authorization, target/project identity and state, actions,
   principal boundaries, out-of-scope list, synthetic staging data and dependencies.
2. Complete reviewed NDA/RoE/SOW, pricing/testing window, evidence retention,
   notifications and what happens if verification cannot finish. No guaranteed
   finding or report despite failed prerequisites.
3. Share minimal credentials privately. Provision and verify external disposable
   isolation, egress/credential controls and protected storage. Separate DB/workspace
   is operational separation, not hosted tenant security isolation.
4. Run applicable adapters with actual model/tool/execution receipts and explicit
   not-applicable reasons. A requested engine/backend that failed is degraded.
5. Require real LLM adjudication and same-target reproduction of claimed harm;
   separately label checked code-review evidence **not runtime-proven**.
6. Inspect the persisted complete positive publication attestation and evidence.
   If any relevant verification is incomplete or degraded, **do not produce or
   expose any customer report, Trust Center, export, clean-posture claim or fix badge**.
   Communicate a blocker and rerun; never ship pending human review or a disclaimer.
7. Walk through eligible evidence and reviewed guidance only. The client applies
   changes. Verify a fix only with eligible baseline, same identity, changed state
   and successful original-exploit replay. Missing/wrong target, unchanged source,
   failed scans, timeout or disappeared source hit is not fixed.
8. Revoke access and archive/delete evidence under the agreed policy. Record manual
   lifecycle progress where the platform does not implement it; no nonexistent
   tenancy state APIs, per-tenant billing or tokens promised.

## Required acceptance boundary

Customer publication remains blocked until the actual entry path's core-trust
implementation and persisted run evidence satisfy the contract. A docs edit,
successful renderer, registry row or `fixed` field does not certify that acceptance.
The old `sample-report.html` is a refusal page, not the canonical client deliverable.

## Mandatory evidence/publication policy

A customer confirmed vulnerability requires successful real LLM adjudication and
same-target reproduction of the claimed harm, with retained evidence and an
eligible complete campaign attestation. **Code-review confirmed (not runtime-proven)**
is a separate tier requiring real LLM adjudication, checked source snippet and
target identity. Static hits, `needs_review`, policy posture and self-reported
traces are diagnostics, not confirmed vulnerabilities.

A degraded or incompletely verified run must not produce or expose reports,
Trust Centers, exports, clean-posture claims or verified-fix badges. Disclosure,
pending human review and partial verification percentages are not waivers.
A verified fix requires an eligible baseline, same target, recorded changed state
and successful original-exploit replay. Scanner disappearance, unchanged source,
wrong/missing targets and timeouts are not proof.

Platform POSIX limits are containment, not container/microVM isolation. External
sandbox, credential/egress policy and protected evidence retention must be
provisioned and verified by the operator; DB/registry rows are not secure tenancy.

# Client Onboarding Checklist

Required run card. [Current capability/publication contract](CURRENT-CAPABILITY-CONTRACT.md)
overrides historical GTM timelines, dry runs and sample-report promises. An unticked
publication requirement is a blocker, not a report caveat.

**Client:** __________ **scope/project identity:** __________ **operator:** __________
**Agreed testing window:** __________ **workspace/DB:** __________

## A. Authorization and commercial scope

- [ ] Written target ownership/authorization, exact source SHA or deployment identity,
      permitted actions, third-party permissions and out-of-bounds list
- [ ] NDA, RoE and reviewed SOW with pricing, delivery dependencies, retention and
      notification channels agreed; no promised finding count or verified-fix outcome
- [ ] Staging/synthetic data only; no unauthorized production or financial mutations
- [ ] Client understands bounded coverage, no certification and no security guarantee

## B. Credentials, isolation and workspace

- [ ] Credentials exchanged through an approved private channel, never chat/shared logs
- [ ] Approved real AI/model/verifier routing and budget; no inherited unrelated keys
- [ ] External disposable sandbox, read-only scope where appropriate, credential/egress
      controls and protected evidence retention **provisioned and verified**
- [ ] Separate workspace and `ER_DB_PATH`, restricted operator key and local binding
- [ ] Understand POSIX limits are containment, not container or microVM isolation;
      DB/registry rows are not secure SaaS tenancy

## C. Execution and verification

- [ ] Applicable engines selected from real scope; actual execution and receipts recorded
- [ ] Not-applicable reasons distinguished from failed requested engines
- [ ] Requested Guardiant AI work actually completed; no static-fallback substitution
- [ ] Real model/verifier calls completed; no mock/heuristic/budget/error confirmation
- [ ] Each confirmed vulnerability has real LLM adjudication and same-target reproduction
- [ ] Code-review confirmed issues labelled **not runtime-proven**, source anchors checked
- [ ] Static hits, `needs_review`, suspected FPs, posture and self-reported traces kept
      as operator diagnostics, not confirmed totals or clean-posture claims

## D. Mandatory publication gate

- [ ] Persisted run attestation explicitly permits publication; missing attestation refuses
- [ ] `degraded: false`, empty `degraded_reasons` and complete verification of requested scope
- [ ] No unresolved core-trust enforcement gap in the actual entry path
- [ ] Evidence and actual target identities support every customer claim

**Degraded or incompletely verified campaign, or fail any gate: do not produce or expose reports, Trust Centers, exports,
clean-posture claims or verified-fix badges.** Never ship with pending human review
or "degraded but disclosed." Notify the client of the blocker and rerun when repaired.

## E. Walkthrough and retest

- [ ] Review only eligible evidence; remediation guidance is not an automatically merged patch
- [ ] A verified fix has an eligible baseline, same project/target identity, recorded
      changed state and successful original-exploit replay with harm absent
- [ ] Wrong/missing targets, unchanged source, timeouts, failed scans and disappeared
      static matches remain unavailable/inconclusive, never verified fixes
- [ ] Baseline, patched-state and replay receipts retained separately

## F. Teardown

- [ ] Operator credentials/access revoked; private credential shares removed
- [ ] Evidence archived/deleted under the agreed retention policy; client notified
- [ ] Workspace cleanup recorded; registry closure only if implemented, otherwise a
      manual engagement record — do not promise a nonexistent tenant lifecycle API

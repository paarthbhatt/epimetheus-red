# Epimetheus Red — Operations Runbook

Read [CURRENT-CAPABILITY-CONTRACT.md](CURRENT-CAPABILITY-CONTRACT.md) before any
campaign or publication. These are required operator gates, not a claim that all
legacy entry points enforce them. Historical sample output is diagnostic only.

## 1. Preflight — before execution

- Obtain written authorization, exact target identity/state and scope exclusions.
- Use an authorized staging target with synthetic data, not production financial
  or customer-data mutation paths.
- Provision and verify an external disposable sandbox with credential and egress
  policy. Platform POSIX resource limits are containment, **not isolation**.
- Protect evidence storage and agree retention/deletion; the platform does not
  automatically enforce encrypted retention or secure hosted tenancy.
- Configure approved real Guardiant AI/model/verifier routes and budgets privately.
  Never read or print keys into shared logs. `GUARDIANT_ENABLE_AI=1` is required for
  repository scans, but does not prove that AI calls completed successfully.
- Use a separate `ER_DB_PATH`/workspace per engagement and operator authentication.
  DB/registry separation is not a per-customer SaaS security boundary.

## 2. Lifecycle CLI

From `platform/`, after setup:

```bash
.venv/bin/python -m app.lifecycle_cli --help

# Example authorized repo scope; configure approved real AI/LLM backends privately.
.venv/bin/python -m app.lifecycle_cli \
  --repo /path/to/authorized-target \
  --db-path /path/to/engagement/epimetheus.db \
  --out-dir /path/to/engagement/lifecycle
```

Optional CLI inputs are `--url` (authorized staging URL), `--mcp-cmd` (approved
stdio command), and `--trace` (supplied JSON/JSONL trace). Select applicable engines
from the actual scope, not a universal six-engine campaign. A URL is not automatically
an MCP or model endpoint. Trace replay does not attest real runtime execution.

Do not interpret stage names, artifact filenames or exit 0 as proof of completed
AI verification or publication eligibility. Inspect the persisted run and evidence.

## 3. Ship/no-ship gate — no exceptions

- [ ] Explicit positive publication decision in the persisted campaign attestation
- [ ] `degraded: false` and empty `degraded_reasons`
- [ ] Requested AI/model/engine work actually succeeded; no static fallback, mock
      target/judge, suppressed backend error, unexecuted scope or exhausted verification
- [ ] Every confirmed vulnerability has **real LLM adjudication + same-target
      reproduction** of its claimed harm, with identity/execution evidence retained
- [ ] Code-review evidence is separately labelled **not runtime-proven**, with real
      LLM adjudication, checked source snippet and target identity
- [ ] Static candidates, `needs_review`, suspected FPs, posture and supplied traces
      are not counted as confirmed vulnerabilities or clean-posture proof
- [ ] Not-applicable engines have explicit scope reasons; requested failures are
      degraded, not coverage-neutral skips
- [ ] Every `fixed` claim satisfies Section 4

**Any degraded or incomplete verification blocks customer reports, Trust Centers,
exports, clean-posture claims and verified-fix badges.** A disclaimer, human review
queue or a successful-verdict percentage cannot waive the gate. Missing attestation
is a refusal. Raw bundles stay operator-only; never substitute a diagnostic report.

## 4. Retest

Keep the original campaign/evidence. Verify project identity equivalence, the actual
changed source/deployment state and replay inputs before retest. A verified fix
requires an eligible baseline issue and successful same-target replay of the original
exploit with harm absent. Record baseline and patched identities plus execution
receipts. Do not claim a source scanner no longer matching proves runtime remediation.

Wrong/absent targets, unchanged source, unreachable endpoints, failed scans, crashes,
timeouts and missing inputs are unavailable/inconclusive/refused, never fixed.
Operator triage or ticket closure cannot create a verified-fix claim.

## 5. Failures and watch

Stop publication on any relevant AI/verifier/engine failure. Preserve diagnostic
reasons, fix the cause and rerun the complete requested scope. Escalate delays to the
operator/platform owner and client contact; do not ship a late-stage degraded report.
`needs_review` is an operator queue, not permission to issue a pending-review report.

Repeat campaigns/comparison code exist, but cron/systemd scheduling and alerts are
external operator responsibilities. Confirm target comparability before quoting drift.
A disappearance or changed score is not automatically a verified fix. No always-on
monitoring, novel-zero-day detection or continuous deployment-gate guarantee.

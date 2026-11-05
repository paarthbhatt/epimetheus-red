# Epimetheus Red — Operations Runbook

Read [CURRENT-CAPABILITY-CONTRACT.md](CURRENT-CAPABILITY-CONTRACT.md) before any
campaign or publication. These are required operator gates, not a claim that all
legacy entry points enforce them. Historical sample output is diagnostic only.

## 1. Preflight — before execution

- Obtain written authorization, exact target identity/state and scope exclusions.
- Use an authorized staging target with synthetic data, not production financial
  or customer-data mutation paths.
- Provision a disposable Linux sandbox and apply an outbound firewall that permits
  only the authorized target and provider hosts. Record the firewall ruleset/change
  ID. The platform validates and records this attestation; it does not install the
  firewall for you.
- Protect evidence storage and agree retention/deletion; the platform does not
  automatically enforce encrypted retention or secure hosted tenancy.
- Configure approved real Guardiant AI/model/verifier routes and budgets privately.
  Never read or print keys into shared logs. `GUARDIANT_ENABLE_AI=1` is required for
  repository scans, but does not prove that AI calls completed successfully.
- Use a separate `ER_DB_PATH`/workspace per engagement and operator authentication.
  DB/registry separation is not a per-customer SaaS security boundary.

After the firewall is active, create a policy that expires within 24 hours:

```bash
python scripts/create-approved-egress-policy.py \
  --sandbox-id assessment-001 \
  --approved-by operator@example.com \
  --network-control external_firewall \
  --network-control-id fw-ruleset-001 \
  --target-host staging.example.com \
  --provider-host provider.example.com \
  --hours 8 \
  --output /secure/assessment-001-egress.json

export ER_EXECUTION_MODE=approved_egress
export ER_APPROVED_EGRESS_POLICY=/secure/assessment-001-egress.json
```

Do not use `approved_egress` on an ordinary workstation with unrestricted outbound
networking. The policy file is an attestation, not the firewall. `hardened` denies
network; `local_unsafe` can diagnose locally but can never publish. These controls
provide containment, not container/microVM isolation or hosted tenancy.

## 2. Lifecycle CLI

From `platform/`, after setup:

```bash
.venv/bin/python -m app.lifecycle_cli --help

# Example authorized repo scope; configure approved real AI/LLM backends privately.
# The six --preflight gates are mandatory: without them no campaign starts.
.venv/bin/python -m app.lifecycle_cli \
  --repo /path/to/authorized-target \
  --db-path /path/to/engagement/epimetheus.db \
  --out-dir /path/to/engagement/lifecycle \
  --preflight "signed_roe=RoE v3 signed by client CTO 2026-11-01" \
  --preflight "scope_defined=https://staging.example.com + repo main@a1b2c3d" \
  --preflight "out_of_scope_ack=production, billing and third-party SSO excluded" \
  --preflight "data_handling=mutual DPA 2026-09, evidence deleted after 30 days" \
  --preflight "point_of_contact=name/phone for client primary and escalation" \
  --preflight "emergency_stop=name/phone reachable within 15 minutes"
```

Optional CLI inputs are `--url` (authorized staging URL), `--mcp-cmd` (approved
stdio command), and `--trace` (supplied JSON/JSONL trace). Select applicable engines
from the actual scope, not a universal six-engine campaign. A URL is not automatically
an MCP or model endpoint. Trace replay does not attest real runtime execution.

Preflight evidence is hashed into the campaign's authorization attestation; the raw
contact and document text is not stored. Only the gate keys are checked, so paste
references (document IDs, dates, ticket numbers) rather than full agreements.
Exit code 3 means preflight blocked; nothing ran and nothing was written.

Do not interpret stage names, artifact filenames or exit 0 as proof of completed
AI verification or publication eligibility. Inspect `publication_assessment` and the
persisted run and evidence. A bundle with `status: diagnostic_only` is operator data,
not a customer deliverable, and contains no report or Trust Center artifact.

## 3. Ship/no-ship gate — no exceptions

- [ ] Explicit positive publication decision in the persisted campaign attestation
- [ ] Mandatory engagement preflight passed with non-empty authorization evidence
- [ ] Every adapter and HCNSEC call has a matching publishable execution receipt and
      one consistent approved-egress policy hash/sandbox ID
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

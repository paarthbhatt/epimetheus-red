# 08 — Client Onboarding Plan (design-partner → SaaS)

**Author**: Alfred (operations advisor)
**Date**: 2026-10-18
**Basis**: `gtm/07-ops-capital-roadmap.md` (engagement runbook, OPSEC), `gtm/05-compliance-legal.md`,
site promises in `gtm/site-app/src/pages/Assessment.jsx`, platform state (tenancy groundwork
`platform/app/tenancy.py`, auth gate `platform/app/main.py`, store switch
`platform/app/graph/store.py`), audit + QA record (`docs/AUDIT-2026-10-17.md`,
`docs/QA-VERIFY-2026-10-17.md`).
**Principle**: concierge (service-first) onboarding now; self-serve SaaS deferred until the
delivery loop is proven with paying design partners (07 §1 — unchanged).

---

## 1. What the client experiences (must match the site promise)

The Assessment page promises exactly three intake facts. Onboarding must keep all three:

| Site promise | Onboarding mechanic |
|---|---|
| "Reply with your scope. No meeting required to start." | Intake = email/form reply → we reply with a **one-page scope** within 48h ("If it is not a fit, we say so.") |
| "Ten business days" | Kickoff (Day 1, credentials in) → walkthrough (Day 10). See §4 timeline. |
| "custom scoped per organization" / "We confirm the target, deliverables and timing in writing before work begins" | One-page scope → NDA + RoE signature → priced quote → written kickoff confirmation. No work before signature. |

Funnel: `scope reply (≤48h) → one-page scope + quote → NDA/RoE signed → payment/invoice settled
or net-15 for design partners → kickoff confirmation with date → Day 1 credentials`.

## 2. Isolation model: instance-per-client (not shared tables)

Per 07 (§ "Isolated SQLite Storage"): **separate storage per engagement, never one shared DB.**

- Each engagement runs from its own workspace `~/engagements/<client-slug>-<YYYYMMDD>/` with its
  own DB path (platform default is `platform/data/epimetheus.db` — per-engagement override is a
  Phase-A platform item, §5).
- `platform/app/tenancy.py` (Tenant CRUD: `tenant_id`, `name`, `repo_path`) becomes the
  **registry** of engagements, not a shared-data partition scheme.
- Offboarding = delete workspace + revoke token. No row-level leak surface exists because no
  table ever holds two clients.
- Why not shared-table multi-tenancy now: solo operator, ~client-scale, audit already proves
  single-tenant honesty; tenant_id stamping everywhere is deferred to Phase B (§5) when volume
  justifies one shared instance.

## 3. Onboarding checklist (the artifact we run per client)

**A. Commercial (before any work)**
1. Scope reply (≤48h) with target boundaries from 07 Step 0: repo/commit SHA, endpoints, MCP
   servers, tools, DBs, webhooks — and explicit **out-of-bounds** (prod DBs, corporate IAM, third
   parties).
2. NDA + RoE signed (three non-negotiables from `05-compliance-legal.md`); written kickoff
   confirmation naming target, deliverables, dates.
3. Quote (custom) + payment: India rails (UPI/wire, GST position per `05-compliance-legal.md`),
   international (Wise/wire). Design partner: net-15.
4. Deliverables list agreed in writing: executive summary + technical report (platform report
   generator), reproduction steps for every confirmed finding, retest receipt on fix, walkthrough.

**B. Credentials & workspace (Day 1 morning, 07 Step 1)**
5. Secrets ONLY via vault secure-send (1Password/Bitwarden) — never email/Slack. Model-gateway
   keys get a **hard $50 budget cap**.
6. Read-only repo access at agreed SHA; staging endpoint + base URL + model id + auth scheme.
7. Workspace created: `~/engagements/<client-slug>-<date>/`; repo cloned read-only; engagement
   row created in `tenancy.py` registry (`tenant_id`, name, repo_path).
8. Per-engagement DB path set; platform instance launched with fresh `ER_API_KEY` (token scoped
   to this engagement's instance).

**C. Close-out (after walkthrough)**
9. Retest loop: client patches → deterministic re-run → verification receipt (Iron Law; false-`fixed`
   impossible as of `8fb78dd`).
10. Zero-trace teardown: revoke token, delete vault send, archive engagement DB + reports per
    retention agreement, delete workspace, registry entry marked `closed`.

## 4. Ten-business-day timeline (site promise, mapped to platform phases)

| Day | Client-facing step | Platform phase (H0–H7 / engines) |
|---|---|---|
| -5..-1 | scope, NDA/RoE, quote, written kickoff | — (no work yet) |
| 1 AM | credentials in, workspace, baseline | ingest + pre-flight |
| 1 PM–2 | full campaign runs, 6 engines | H0 scope → H1 recon → H2 active; Guardiant/Entropy/Leviathan/Atreides/Agentyc/Hunter |
| 3–5 | triage: FP pruning, manual verification of every confirmed finding, chain linkage | H3 surface → H4 playbooks → H5 chains → H6 PoC |
| 6–7 | draft report → internal honesty pass (`degraded_reasons` empty or disclosed) | H7 verify + report generator |
| 8 | client reviews draft, questions answered | — |
| 9 | final exec + tech report delivered | report render from stored JSON |
| 10 | walkthrough call; remediations agreed; retest scheduled | walkthrough (60–90 min) |
| post | client patches → retest receipt → close/teardown | retest executor (`retest/executor.py`) |

Any degraded run (missing backend, skipped engine) is **disclosed in the report**, never
papered over — the audit's honesty layer is a sales asset, keep it visible.

## 5. Platform work to enable onboarding (phased)

**Phase A — works this week, ~3 lines + launcher (zero architecture change)**
- `ER_DB_PATH` env read in `platform/app/graph/store.py` at import (today `_DB_PATH` is only a
  runtime setter — tests monkeypatch it; env wiring makes it launcher-settable per engagement).
- Launcher wrapper `scripts/engage.sh <client-slug>`: creates workspace dir, exports
  `ER_DB_PATH=<workspace>/epimetheus.db`, new `ER_API_KEY` (openssl rand), starts uvicorn on
  127.0.0.1:<port>, echoes the intake block (registry row, token, paths).
- Onboarding checklist from §3 lands as `docs/ONBOARDING-CHECKLIST.md` (generated from this plan).

**Phase B — after 2–3 design partners (~2–3 days)**
- Per-tenant scoped tokens: extend auth gate in `main.py` from single `ER_API_KEY` to
  token→`tenant_id` map backed by `tenancy.py` (constant-time compare stays; read-only GETs stay
  public or move behind token per tenant policy).
- `tenant_id` stamped on campaigns/findings/reports so a single shared instance can later serve
  multiple clients without breaking instance-per-client (registry is already the source of truth).
- Engagement status lifecycle (`invited → scoped → credentialed → running → reporting → retest →
  closed`) on the tenant record; status surfaced via existing GET routes.
- Intake endpoint `POST /tenants` (behind auth gate) so the site form can create the registry row.

**Phase C — deferred (SaaS self-service)**
- Accounts, billing, self-service repo connection, usage metering. Explicitly out of scope until
  07's milestone ("land ONE external AI application, uncover a high-impact vulnerability, owner
  verifiably fixes it") is met with a paying client.

## 6. Definition of done — onboarding v1

- [ ] Scope reply sent ≤48h for every inbound; "not a fit" answered honestly when it is.
- [ ] No credentials received before NDA/RoE + written kickoff.
- [ ] Day-1 credentials → campaign running in ≤2h (launcher wrapper, no manual wiring).
- [ ] Every report: all engines listed with honest skip/degrade reasons; zero fabricated findings
      (structurally guaranteed: `EmptyReportError` + demo/retest audit fixes).
- [ ] Retest receipt for every client fix claim.
- [ ] Teardown verified: token revoked, workspace deleted, DB archived, registry `closed`.

## 7. Open decisions (founder)

1. Payment rails: Razorpay vs direct wire (GST/LUT position — `05-compliance-legal.md`, confirm
   with CA).
2. Design-partner pricing: net-15 vs paid-up-front for first three.
3. Report template: ship the current `sample-report.html` as the canonical deliverable, or add
   a branded PDF pass first.
4. Whether inbound intake becomes a site form (needs Phase B `POST /tenants`) or stays
   mailto-for-now (zero code, matches "reply with your scope").

# Client Onboarding Checklist

Per-client run card. Source: `gtm/08-client-onboarding.md` §3–§4. Tick every box or record why
not — an unticked box with no reason is a failed onboarding.

**Client**: ____________________  **slug**: `__________`  **tenant_id**: `__________`
**Kickoff (Day 1)**: __________  **Walkthrough (Day 10)**: __________

## A. Commercial — before any work
- [ ] Scope reply sent (≤48h of inbound) with in-scope targets **and** out-of-bounds list (repo SHA, endpoints, MCP tools, DBs, webhooks; prod DB / corporate IAM / third parties excluded)
- [ ] NDA + RoE signed (three non-negotiables per `05-compliance-legal.md`)
- [ ] Written kickoff confirmation: target, deliverables, dates, price (custom)
- [ ] Payment: invoice sent / rails confirmed (design partner: net-15)
- [ ] Deliverables agreed: exec + tech report, repro steps per confirmed finding, retest receipt, walkthrough

## B. Credentials & workspace — Day 1 morning
- [ ] Secrets via vault secure-send ONLY (1Password/Bitwarden) — never email/Slack
- [ ] Model-gateway key budget cap set ($50)
- [ ] Read-only repo access at agreed SHA; staging base URL + model id + auth scheme received
- [ ] Workspace created: `~/engagements/<client-slug>-<date>/`; repo cloned read-only
- [ ] Registry row created (`tenancy.py`): tenant_id, name, repo_path
- [ ] Per-engagement DB set (`ER_DB_PATH=<workspace>/epimetheus.db`); fresh `ER_API_KEY` issued; instance on 127.0.0.1

## C. Execution — Day 1 PM → Day 2
- [ ] Full campaign: 6 engines, all receipts present
- [ ] Any degraded/skipped engine recorded (disclosed in report, never silent)

## D. Triage & report — Day 3–9
- [ ] Every confirmed finding manually verified; repro steps written
- [ ] Honesty pass: `degraded_reasons` empty or explicitly disclosed
- [ ] Day 8: draft to client; Day 9: final exec + tech report delivered

## E. Walkthrough & retest — Day 10 → post
- [ ] Walkthrough call held; remediations agreed in writing
- [ ] Client patches → retest run → verification receipt issued (outcome: fixed / still_vulnerable / unavailable — never guessed)

## F. Teardown — close
- [ ] `ER_API_KEY` revoked; vault send deleted
- [ ] Engagement DB + reports archived per retention agreement
- [ ] Workspace deleted; registry entry marked `closed`

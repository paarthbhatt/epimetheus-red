# Epimetheus Red — Actionable Objectives

**Generated**: 2026-09-15T12:55:00.000000
**Company**: Epimetheus Red — two service lines under one brand

---

## Company: Secrets Governance (Entropy + SecretVault)

### North Star Metric
**$30k ARR by Month 3** (3 pilot agreements at $10k avg)

### Phase 0: Foundation (Weeks 1-4)
| # | Objective | Owner | Success Criteria |
|---|-----------|-------|------------------|
| V0.1 | SLSA Level 2 build provenance (sigstore/cosign) | LUCIUS FOX | `cosign verify` passes on every release artifact |
| V0.2 | Tamper-evident log format (Merkle tree + periodic anchoring) | BATWOMAN | Log entry tampering detected in <1s; anchored to git commit |
| V0.3 | Secret Detection Rules Catalog template (CWE + OWASP LLM Top 10) | RED ROBIN | Template with 20 example rules, each with CWE + LLM Top 10 tag |
| V0.4 | Incident Response Playbook template (detect → contain → rotate → notify → postmortem) | BATWOMAN | Playbook executable as a runbook; tested on a simulated leak |
| V0.5 | Map 20 core detection rules to CWE + OWASP LLM Top 10 | RED ROBIN | Spreadsheet: rule_id, pattern, CWE, LLM_Top10, test_case, expected_fp_rate |
| V0.6 | Publish Agent Incident Tracker (public, weekly, sourced by Nightwatch) | THE QUESTION | Live at `tracker.epimetheus-red.com`; 10 incidents documented; RSS feed |
| V0.7 | Open-source the recorder SDK (Entropy-based) | LUCIUS FOX | `pip install vaultline-recorder`; 5-min quickstart; MIT license |

### Phase 1: First Pilots (Weeks 5-12)
| # | Objective | Owner | Success Criteria |
|---|-----------|-------|------------------|
| V1.1 | Close 3 pilot agreements at $10-15k each | NIGHTWING | 3 signed LOIs; $30-45k committed; 4-week timeline each |
| V1.2 | Deliver pilot #1: IDE + CI integration + PR bot + SARIF export | LUCIUS FOX | Pilot customer scans repo, gets PR comments on secrets, zero false positives on their test corpus |
| V1.3 | Deliver pilot #2: Pre-commit hook + CI/CD + rule pack versioning | LUCIUS FOX | Pre-commit blocks secret; CI publishes SARIF; rule pack pinned to v1.0.0 |
| V1.4 | Deliver pilot #3: SecretVault integration (agent identity + scoped creds) | LUCIUS FOX | Agent spins up, gets scoped cred, scanner uses it, cred rotated post-scan |
| V1.5 | Convert 2/3 pilots to paid ($10-15k/yr each) | NIGHTWING | 2/3 signed annual contracts; $20-30k ARR |
| V1.6 | Publish first benchmark report (FP/FN rates on 10k real AI-generated files) | RED ROBIN | PDF published; FP <5%; FN <2% on OWASP LLM Top 10 test set |

---

## Company: AI Red-Teaming (Attack Catalog + Automation Harness)

### North Star Metric
**$40k ARR by Month 2** (2 pilot engagements at $20k each)

### Phase 0: Foundation (Weeks 1-4)
| # | Objective | Owner | Success Criteria |
|---|-----------|-------|------------------|
| M0.1 | Open-source the attack catalog (47 patterns, 7 categories, MIT) | BATWOMAN | GitHub repo: 47 patterns, each with `repro.py`, `evidence_schema.json`, `fix_guidance.md` |
| M0.2 | Build the automation harness (62% fully auto, 28% semi-auto) | BATWOMAN | `epimetheus scan --target <url>` runs 29 automated patterns; emits findings JSON |
| M0.3 | Reporting format insurers accept (finding + evidence + reproduction + fix) | BATWOMAN | Template accepted by 1 insurer pilot; emits PDF + JSON |
| M0.4 | Publish attack catalog as OSS (MIT) + blog post | THE QUESTION | 500+ GitHub stars in 30 days; 50 newsletter signups |
| M0.5 | Engage 1 insurer for pilot (format validation) | NIGHTWING | Insurer confirms format works for underwriting; LOI for $15k/qtr |

### Phase 1: First Pilots (Weeks 5-12)
| # | Objective | Owner | Success Criteria |
|---|-----------|-------|------------------|
| M1.1 | Close 2 pilot engagements at $20k each | NIGHTWING | 2 signed LOIs; $40k committed; 4-week engagements |
| M1.2 | Deliver pilot #1: Full red-team on customer's LLM app (fintech) | BATWOMAN | 47-pattern scan; report with 15 findings; 12 auto-reproduced; evidence pack |
| M1.3 | Deliver pilot #2: Retained quarterly (insurer channel) | BATWOMAN | First quarterly scan delivered; insurer accepts format; $15k/qtr LOI |
| M1.4 | Convert pilot #1 to retained quarterly ($30k/qtr) | NIGHTWING | Signed 1-year retained agreement; $120k ARR |
| M1.5 | Publish first State of AI Red-Teaming report (from pilot data) | THE QUESTION | PDF downloaded 500+ times; cited by 2 industry blogs |

---

## Shared Infrastructure (Amortized Across Both)

| # | Objective | Owner | Deadline | Benefits Both |
|---|-----------|-------|----------|---------------|
| S0.1 | Entropy scanner core (regex + tree-sitter + LLM classifier) | LUCIUS FOX | Month 1 | Scanner engine for secrets + attack patterns |
| S0.2 | SecretVault (agent identity + scoped creds + rotation) | LUCIUS FOX | Month 1 | Agent auth for both service lines |
| S0.3 | Atreides runtime (state, replay, compaction) | LUCIUS FOX | Month 2 | Runtime for both |
| S0.4 | Nightwatch intel pipeline (already live) | ORACLE | Done | Market intel for both |
| S0.5 | Batcomputer console (timeline, replay, agent inventory) | BATWOMAN | Month 2 | Console for both |
| S0.6 | Always-on runtime (cloud VM, $500/mo) | ALFRED | Month 1 | Daemon survives dual-boot |

---

## Decision Gates

| Gate | Criteria | If Not Met |
|------|----------|------------|
| **Month 1** | 3 pilot prospects signed (combined) | Re-focus on one service line; pause the other |
| **Month 3** | $30k secrets governance ARR + $40k red-teaming ARR | Double down on whichever hit target; adjust pricing/conversion on the other |
| **Month 6** | $50k combined ARR + 2 retained clients | Raise pre-seed to hire; or stay profitable solo |
| **Month 12** | $150k combined ARR + proven unit economics | Scale delivery team; formalize pricing tiers |

---

## Resource Allocation (Solo Founder)

| Week | Secrets Governance | AI Red-Teaming | Shared Infra | You (External) |
|------|--------------------|----------------|--------------|----------------|
| 1-4  | 30%                | 30%            | 20%          | 60% BD/standards |
| 5-12 | 40%                | 40%            | 20%          | 60% sales/partnerships |
| 13+  | 40%                | 30%            | 20%          | 60% partnerships/growth |

**Agents carry execution**; you carry trust, sales, standards, partnerships.

---

*Generated: 2026-09-15T12:55:00.000000*
*Archive: `~/company/intel/epimetheus-red/OBJECTIVES.md`*
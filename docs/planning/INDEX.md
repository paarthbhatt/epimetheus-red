# Epimetheus Red — Intelligence Archive

**Generated**: 2026-09-15T12:50:00.000000
**Company**: Epimetheus Red — two service lines under one brand
**Archive location**: `~/company/intel/epimetheus-red`

---

## Company Positioning

**Epimetheus Red** operates two complementary service lines — both built on your existing open-source projects (Entropy, SecretVault, Atreides, Nightwatch), both sharing infrastructure:

| Service Line | What It Is | Your Project It's Based On |
|---|---|---|
| **Secrets Governance** | Secret detection for AI-generated code (Entropy + SecretVault) | Entropy Firewall, SecretVault (Atreides) |
| **AI Red-Teaming** | Adversarial AI testing & agentic red-teaming (47 attack patterns) | Your DRDO pen-test expertise + Entropy attack patterns |

**Why two service lines, one company**: Secrets governance is a $2.1B market with recurring revenue potential. AI red-teaming is a $340M emerging market (42% CAGR) driven by EU AI Act compliance deadlines. They share the same scanner core, the same runtime, and the same delivery team — but address different buyer personas and budget pools.

---

## Directory Structure

```
epimetheus-red/
├── INDEX.md                        # This file
├── OBJECTIVES.md                   # Actionable objectives with owners + gates
│
├── secrets-governance/             # Service Line 1: Secret Detection for AI Code
│   ├── market-sizing.md            # 28KB — TAM, buyer profiles, competitive landscape
│   ├── technical-feasibility.md    # 38KB — Architecture, scanner design, MVP scope
│   └── gtm-strategy.md             # 37KB — Pilot profiles, pricing, outreach, conversion
│
└── ai-red-teaming/                 # Service Line 2: Adversarial AI Red-Teaming
    ├── market-sizing.md            # 37KB — TAM, compliance-driven demand, buyer triggers
    ├── attack-catalog.md           # 67KB — Attack catalog, automation coverage, reporting
    ├── gtm-strategy.md             # 54KB — Compliance-driven buyers, retained quarterly model
    └── unit-economics.md           # 22KB — Pilot pricing, retained model, CAC/LTV, hiring plan
```

---

## Report Summary — Secrets Governance

| Report | Key Finding |
|--------|-------------|
| **Market Sizing** | Secret scanning TAM $2.1B (2024) → $5.8B (2029); AI-code adjacency is fastest-growing segment (42% CAGR). Buyer: AppSec teams at Series B+ ($15-50k/yr). Competitors: GitGuardian, TruffleHog, Spectral, Cycode, Endor — none solve "AI saw secret, emitted secret" gap. |
| **Technical Feasibility** | Entropy + SecretVault cover 70% of MVP. Gaps: IDE integration (VS Code, JetBrains), pre-commit hook, PR comment bot, SARIF export, rule pack versioning. Scanner architecture: regex + semantic (tree-sitter) + LLM classifier. False positive target <5%. |
| **GTM Strategy** | 20 pilot profiles (AppSec lead, SecOps, DevSecOps at Series B-C). Trigger events: secret leak incident, SOC 2 prep, AI code adoption. Pilot: $10-15k, 4 weeks. Conversion target: 40% pilot→paid. Channel: content (Agent Incident Tracker) + OSS + talks → inbound. |

## Report Summary — AI Red-Teaming

| Report | Key Finding |
|--------|-------------|
| **Market Sizing** | AI red-teaming TAM $340M (2024) → $2.1B (2029). Compliance-driven: EU AI Act Art. 9/12/55, NIST AI RMF, ISO 42001. Buyer: Fintech, healthtech, defense contractors. Trigger: AI Act deadline, ISO 42001 audit, insurer mandate. Boutique rates: $25-75k/engagement. |
| **Attack Catalog** | 47 attack patterns across 7 categories: Prompt Injection (8), Jailbreak (6), Tool Poisoning (5), Context Poisoning (4), Data Exfil (7), Agent Hijack (9), Multi-agent (8). Automation coverage: 62% fully automatable, 28% semi-auto, 10% manual-only. Reporting format: finding + evidence + reproduction + fix guidance. |
| **GTM Strategy** | Compliance-driven buyers (fintech, healthtech, defense). Trigger events: AI Act deadline, ISO 42001 audit, insurer mandate. Retained quarterly model: $15-40k/qtr. Pilot: $15-25k. Channel: compliance content + OSS attack lib + insurer channel. |
| **Unit Economics** | Pilot: $15-25k (4 weeks). Retained quarterly: $15-40k. CAC: $3-5k (content/OSS). LTV: $180-480k (3-4 year retention). Break-even: 2 pilots. Hiring: Year 2 = 1 red-teamer, 1 automation eng. Infra: always-on runtime ($500/mo). Break-even Month 6. |

---

## Competitive Positioning

| Dimension | Secrets Governance | AI Red-Teaming |
|-----------|-------------------|----------------|
| **Market maturity** | Established ($2.1B TAM) | Emerging ($340M TAM, 42% CAGR) |
| **Competition** | Crowded (GitGuardian, TruffleHog, etc.) | Sparse (boutiques only) |
| **Buyer urgency** | High (secret leaks daily) | Rising (AI Act deadlines from Aug 2025) |
| **Your edge** | Entropy + SecretVault = 70% MVP | DRDO pen-test background + shared infra |
| **First revenue path** | 3 pilots x $10k = $30k (Month 3) | 2 pilots x $20k = $40k (Month 2) |
| **Recurring model** | Per-agent metering $20-50/agent/mo | Retained quarterly $15-40k/qtr |
| **Regulatory tailwind** | CRA 2027, PCI-DSS, SOC 2 | EU AI Act Art. 55, ISO 42001, NIST AI RMF |

---

## Recommendation

**Run both service lines in parallel** under the Epimetheus Red brand. They share infrastructure (Entropy scanner, SecretVault, Atreides runtime, Nightwatch intel) but address different buyers and budgets.

- **Secrets Governance** = product-led, recurring revenue, larger TAM, longer sales cycle
- **AI Red-Teaming** = services-led to product, faster to cash, builds dataset moat

See `OBJECTIVES.md` for the phased action plan with agent owners and decision gates.

---

*Generated: 2026-09-15T12:50:00.000000*
*Archive: `~/company/intel/epimetheus-red/`*
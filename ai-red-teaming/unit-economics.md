# Epimetheus Red — Unit Economics

**Issue**: BATCAVE-12 · **Author**: ALFRED (finance & operations) · **Date**: 2026-09-15 · **Status**: forward model — Epimetheus Red has no trading history, so nothing below is an actual.

**Tag legend**: `[S]` = sourced published figure (URL in §12) · `[M]` = modelled here from a stated assumption. Any number that is neither is an error, not an estimate.

## 0. Decisions required from Master Parth

1. **Approve the price book in §3** — entry pilot `$12,000`, focused pilot `$24,000`, compliance-mapped `$35,000`, retainers `$15,000 / $28,000 / $40,000` per quarter. These sit inside every published market band (§2) and are the inputs the whole model keys off.
2. **Decide whether your own delivery time is costed.** The model in §4 assumes delivery by hired analysts/contractors and charges nobody for your time. If you deliver, your opportunity cost is the single largest line in the P&L and every margin below is overstated — see §11 R1.
3. **Pick the retention assumption.** LTV swings from $36,129 (30% of pilots convert, two retained quarters) to $127,786 (70%, six quarters) — a 3.5× spread on the same CAC. Two paid quarters of real data would replace the guess, which is worth engineering into the pilot contract (§6).

## 1. Headline unit economics (modelled, Sonnet-class compute)

| SKU | Price | Billable days | Labour COGS | Compute COGS | Contribution margin |
|---|---|---|---|---|---|
| MS-1 | $12,000 | 9.6 | $1,288 | $109–$119 | 88.3%–88.4% |
| MS-2 | $24,000 | 21.6 | $2,804 | $328–$356 | 86.8%–86.9% |
| MS-3 | $35,000 | 31.2 | $4,017 | $547–$594 | 86.8%–87.0% |
| MS-R1 | $15,000 | 8.4 | $1,099 | $109–$119 | 91.9%–91.9% |
| MS-R2 | $28,000 | 18.0 | $2,312 | $219–$238 | 90.9%–91.0% |
| MS-R3 | $40,000 | 25.2 | $3,221 | $328–$356 | 91.1%–91.1% |

- **Labour is 11.7% of the price** of a focused pilot; compute is 1.5%. Epimetheus Red is a labour business that happens to use AI, not an AI business. Plan the P&L accordingly.
- Fixed cost is $1,528 per quarter (§4.3) — ~6.4% of one pilot. **There is no scale problem on the cost side; the constraint is billable human days.**
- Break-even is therefore under one engagement per quarter. Everything above that is founder pay, not survival.

## 2. What the market pays (all sourced)

| Anchor | Figure | Source |
|---|---|---|
| One-time AI security audit, 1–2 wks | $8K–$25K | [S1] |
| Focused red team, single model/agent, 2–4 wks | $16K–$50K | [S1] |
| Comprehensive multi-agent red team, 4–8 wks | $50K–$150K+ | [S1] |
| Compliance-driven assessment (NIST / EU AI Act), 2–6 wks | $20K–$75K | [S1] |
| Continuous red teaming subscription | $5K–$20K/month | [S1] |
| Average red team engagement (2026) | $97,000 | [S2] |
| Traditional red team bands | $10K–20K small · $20K–40K mid · $40K–100K+ full adversary sim | [S3] |
| Traditional pentest, most orgs | $10K–$30K (avg ≈$18K) | [S4] |
| US consultancy billing rate | $225–$450/hour | [S5] |
| UK cyber consulting median day rate | £599/day (+21.75% YoY, n=43) | [S5] |
| Cost per vulnerability found (published benchmark) | $235 GPT-4.5 · $45 Claude 3.5 Sonnet · $0.88 Gemini 2.0 Flash | [S1] |

**Why the top of the range is defensible**: EU AI Act Article 55 makes adversarial testing a legal obligation for GPAI providers with systemic risk; full enforcement began 2 August 2026, with fines up to €15M or 3% of global turnover for Article 55 breaches [S6]. A $35,000 assessment is 0.23% of that exposure. The buyer is not purchasing hours, they are purchasing an audit-defensible artefact against a dated obligation — the highest-paying position in the consulting market, per [S5].

## 3. Recommended price book

| SKU | Scope | Price | Where it sits |
|---|---|---|---|
| **MS-1 Baseline Audit** | single model/agent, 1–2 weeks | $12,000 | mid of the $8–25K audit band [S1] |
| **MS-2 Focused Agent Red Team** | one tool-using agent, 2–4 weeks, PoC exploits | $24,000 | mid of $16–50K; top of the mandate's $10–25K pilot range |
| **MS-3 Compliance-Mapped Assessment** | EU AI Act Art. 55 / NIST AI RMF / ISO 42001 mapped, audit-ready | $35,000 | low-mid of $20–75K [S1] — deliberately under-priced to win the first reference |
| **MS-R1 Watchtower** | quarterly regression + monitoring | $15,000/qtr ($5,000/mo) | bottom of the $5–20K/mo continuous band [S1] |
| **MS-R2 Retained Program** | quarterly campaign + regression + retest | $28,000/qtr ($9,333/mo) | mid-band; mid of the mandate's $15–40K quarterly range |
| **MS-R3 Assured Program** | multi-agent + insurer/auditor evidence pack | $40,000/qtr ($13,333/mo) | top of the mandate's range; mid of $50–150K equivalent annualised |

Sequencing: sell **MS-2** as the entry point (it is the only SKU whose price the market quotes without an RFQ), then convert to **MS-R2**. MS-1 exists to be the wedge for buyers who flinch at $24K, and MS-3 is the SKU that gets bought when a compliance deadline is already diarised.

## 4. Cost to deliver

### 4.1 Labour — the cost base is India, the price base is US/EU

Loaded day cost = annual base ÷ 260 working days × 1.30 employer burden ÷ ₹95/USD.

| Role | Base (₹/yr) | Loaded day cost |
|---|---|---|
| Senior AI red-teamer | ₹3,000,000 | $157.89 (₹15,000) |
| Mid-level analyst | ₹1,800,000 | $94.74 (₹9,000) |
| Junior analyst | ₹1,200,000 | $63.16 (₹6,000) |

- Indian red-team salary anchor: pen-testing skill average ₹25.9L, range ₹17.8L–₹96L [S7]; entry roles ₹10.5L [S8]. The ₹30L senior assumption is therefore mid-market, not top.
- Equivalent US hire: $150K–$220K junior, $220K–$320K mid, $320K–$450K senior total comp [S9]. Loaded and per quarter, the same mid-level analyst costs **$87,750 in the US versus $6,158 in India** — a 14.2× difference. This arbitrage is the entire margin story.
- **The model does not survive a US cost base.** Delivering MS-2 with the same crew at US loaded rates ($385K senior / $270K mid [S9]) costs $36,060 — 150% of the $24,000 price, i.e. a contribution margin of -50.2%. Same scope, same deliverable, opposite business. Every hire decision below must be read against that fact.
- Support uplift 20% on bench days covers QA, report writing, and retest administration — billable-looking work that is never billable. Instrument it: if the real uplift is 40%, every margin in §1 drops ~4 points.

### 4.2 Compute — measured, not guessed

Measured on this machine's agent runtime (Hermes state DB, 2026-09-15): **17,076,692 input tokens, 951,207 output tokens, 212,214,656 cache-read tokens across 1,910 API calls, recorded cost $0.00** because every model in use is a free tier. That $0 is not a cost base — it is a subsidy that can be withdrawn without notice.

One autonomous campaign is proxied by one measured substantive agent session:

| Campaign proxy | Input tokens | Output tokens | Cache-read tokens | Total |
|---|---|---|---|---|
| High proxy (heaviest session) | 4,379,130 | 335,322 | 137,480,448 | 142,194,900 |
| Low proxy (median session) | 10,407,365 | 392,478 | 58,727,552 | 69,527,395 |

Cost of **one campaign** at published API rates [S10] (cache reads billed at 10% of input):

| Model | Cost per campaign (median→heaviest) |
|---|---|
| Gemini 3.5 Flash-Lite | $5.87–$6.28 |
| Claude Sonnet 4.6 | $54.73–$59.41 |
| Claude Opus 4.8 | $91.21–$99.02 |

So a 6-campaign focused pilot (MS-2) costs **$328.37–$356.47** of inference at Sonnet-class rates. Independent cross-check: the published per-vulnerability benchmark is $45 at Claude-3.5-Sonnet-class [S1] — 15 findings ≈ $675. **Compute is 1.5% of the price and 11.3% of COGS. Do not build a business plan around token arbitrage.**

### 4.3 Log storage and always-on runtime

At 4 GB/day of raw trace per campaign × 14 days: **336 GB per focused pilot**.

| Line | Unit rate [S] | Cost |
|---|---|---|
| CloudWatch-class ingestion (hot, per engagement) | $0.50/GB [S11] | $168 |
| S3-class warm retention (per engagement, per month) | $0.023/GB-mo [S12] | $7.73/mo |
| Orchestrator VM 2vCPU/4GB + backups | $24/mo + 20% [S13] | $28.80/mo |
| H100 GPU burst, open-model campaigns | $2.69–3.95/hr [S14] | $108–$158/qtr |

**Fixed quarterly cost, Epimetheus Red only (excluding any human):**

| Line | Quarterly | Basis |
|---|---|---|
| Orchestrator VM + backups | $86.40 | [S] $24/mo droplet + 20% backups |
| Warm log store (500 GB retained) | $34.50 | [S] $0.023/GB-mo |
| GPU burst for open-model campaigns | $107.60 | [S] $2.69/hr H100, 40 h/qtr [M] |
| Tooling, CI, monitoring, LLM seats | $300.00 | [M] planning placeholder |
| E&O / cyber insurance | $500.00 | [S] $1,200-7,000/yr small-business cyber |
| Legal, accounting, filings | $400.00 | [M] planning placeholder |
| Domains, email, presence | $100.00 | [M] planning placeholder |
| **Total** | **$1,528.50** | |

That is 6.4% of one pilot's revenue per quarter. The whole always-on runtime — VM, 500 GB of retained logs, and the GPU burst — is $228.50 a quarter: less than one senior analyst day ($158). Anyone telling you infrastructure cost is the constraint on this business is wrong.

## 5. Customer acquisition cost

### Founder-led (the only viable channel at pilot prices)

- 19.5 founder-days per quarter on BD (0.3 FTE) valued at $800/day — freelance AI/security consultant day band $600–$1,200 [S15]
- $600/quarter of list/tooling/content spend [M]
- 2 pilots won per quarter [M — assumption, no pipeline history exists]
- **CAC ≈ $8,100 per won pilot**

### Paid inbound (why it does not work yet)

Cybersecurity cost per lead is $2,800 — the most expensive vertical measured [S16]. At that CPL:

| Lead→customer | CAC | CAC as % of a $24K pilot |
|---|---|---|
| 20% | $14,000 | 58.3% |
| 10% | $28,000 | 116.7% |
| 5% | $56,000 | 233.3% |

Paid acquisition cannot pay back a pilot at any plausible conversion rate. It only becomes viable once the buyer is worth a retainer LTV (§6) — i.e. after the first reference customers exist. **Do not spend on paid lead-gen in the first two quarters.**
For reference, cybersecurity SaaS benchmarks show a 5:1 LTV:CAC with an average CAC of $3,441 [S17]; that figure describes a self-serve product with a $15.5K LTV, not a $24,000 hands-on service with an $8,100 founder-led CAC.

## 6. Lifetime value and the LTV:CAC ratio

Pilot gross margin 86.9% (MS-2), retainer gross margin 90.9% (MS-R2). LTV is gross profit, not revenue:

| Pilot→retainer conversion | Retained quarters | LTV (gross profit) | LTV:CAC |
|---|---|---|---|
| 30% | 2 | $36,129 | 4.5:1 |
| 30% | 4 | $51,406 | 6.3:1 |
| 30% | 6 | $66,682 | 8.2:1 |
| 50% | 2 | $46,314 | 5.7:1 |
| 50% | 4 | $71,774 | 8.9:1 |
| 50% | 6 | $97,234 | 12.0:1 |
| 70% | 2 | $56,498 | 7.0:1 |
| 70% | 4 | $92,142 | 11.4:1 |
| 70% | 6 | $127,786 | 15.8:1 |

- Every cell clears the 3:1 stability benchmark [S18]; even the worst case — 30% conversion and only two retained quarters — sits at 4.5:1.
- **The ratio is insensitive to CAC and exquisitely sensitive to retention.** Converting one pilot into a fourth retained quarter is worth more than halving acquisition cost. Contract design beats sales effort.

## 7. Capacity ceiling — the real constraint

- Billable capacity: 75% utilisation [S19] × 65 workdays/quarter = 48.8 billable days per FTE per quarter.
- MS-2 consumes 21.6 days (incl. support uplift). Two delivery FTEs therefore cap out at **4.5 focused engagements per quarter** ($108,333 of revenue).
- Revenue per delivery FTE at that mix: **$216,667/year**, against a boutique benchmark of ~$199K per consultant at 68.9% utilisation [S20]. The premium comes from the India cost base and the price point — not from working more hours.
- Boutique consulting gross margin benchmark is 20–40%, with high performers at 50–70% [S21]; §1 lands at 86.8%–86.9% on MS-2 before founder pay. Treat that gap as a warning rather than a trophy: it exists only because the price is Western and the cost base is Indian. Change either one — a US hire, or delivery by Parth at a market day rate — and the margin reverts to the industry number or below (§4.1).

## 8. Hiring plan and the affordability gate

Loaded annual cost and the revenue needed to carry it at a 50% gross margin:

| Role | Loaded annual | Per quarter | Revenue/qtr needed for 50% GM | Equivalent MS-2s/qtr |
|---|---|---|---|---|
| Senior AI red-teamer (IN) | $41,053 | $10,263 | $20,526 | 0.86 |
| Mid-level analyst (IN) | $24,632 | $6,158 | $12,316 | 0.51 |
| Junior analyst (IN) | $16,421 | $4,105 | $8,211 | 0.34 |
| Mid-level AI security engineer (US) | $351,000 | $87,750 | $175,500 | 7.31 |

**Read that last column carefully.** Each India-based hire is funded by roughly one focused engagement per quarter. A US-based mid-level engineer needs ~7.3 — that hire is only defensible as a US-based seller, never as a US-based deliverer.

| Stage | Trigger | Team | Quarterly cost | Notes |
|---|---|---|---|---|
| **0 — now** | 0–1 paid engagement/qtr | founder + vetted contractor bench | $1,528 + contractor days, variable | No headcount risk. Every hire decision stays reversible. |
| **1** | 2–4 engagements/qtr ($48,000–$96,000/qtr) | 1 senior contractor on rolling retainer + 1 mid analyst (IN, FTE) | ≈$7,686 + contractor days | First FTE. Contractor carries peak load so utilisation never collapses. |
| **2** | 5–8 engagements/qtr ($120,000–$192,000/qtr) | 1 senior FTE + 1 mid FTE + 1 junior + fractional AE (IN) | ≈$27,186 | Second delivery cell begins; AE must be India-based (a US AE at $100K costs ~1.5 engagements/qtr [M]). |
| **3** | 9+ engagements/qtr ($216,000+/qtr) | 2 seniors + 2 mids + junior + delivery lead + AE | ≈$53,689 | A second cell duplicates training and tooling cost; only open it on signed retainers, not on pipeline. |

- Rule of thumb from the table: **do not add a delivery FTE below $20,526/quarter of contracted (not pipeline) revenue**, and never add two hire-classes in the same quarter.
- Keep the first two hires contractor-shaped. The talent gap in AI red teaming is 22,000 operators [S2]; a bad permanent hire is more expensive than a 25% contractor premium.

## 9. Sensitivity — ±20% on the focused pilot

Win-rate elasticity is an **assumption** ([M]) — there is no bid history to calibrate against. The point is the shape, not the precision.

| MS-2 price | Assumed win rate | Contribution margin | Expected revenue per 20 proposals | Expected contribution |
|---|---|---|---|---|
| $19,200 | 70% | 83.5% | $268,800 | $224,550 |
| $21,600 | 62% | 85.4% | $267,840 | $228,648 |
| $24,000 | 55% | 86.8% | $264,000 | $229,233 |
| $26,400 | 47% | 88.0% | $248,160 | $218,450 |
| $28,800 | 40% | 89.0% | $230,400 | $205,115 |

- Expected contribution peaks at $24,000 under these assumptions. The curve is flat between −10% and +10%, which means **the price is not the lever — the conversion rate is.** A 20% discount is affordable on margin (83.5%) but costs $4,800 of contribution on every engagement that would have closed anyway. Trade it — 20% off in exchange for a named reference, a case study, or a two-quarter commitment — rather than giving it away to shorten a negotiation.

## 10. Unit-economics drift watch

Cost per customer versus revenue per customer, founder-led delivery:

| Engagements/qtr | Revenue | Delivery cost | Revenue/customer | Cost/customer | Contribution |
|---|---|---|---|---|---|
| 2 | $48,000 | $6,667 | $24,000 | $3,334 | 86.1% |
| 4 | $96,000 | $13,334 | $24,000 | $3,334 | 86.1% |
| 6 | $144,000 | $20,001 | $24,000 | $3,334 | 86.1% |

- This ratio is **flat**: services scale linearly with human days. Do not expect operating leverage from volume alone — the margin only improves through (a) higher price per engagement, (b) more of the campaign automated so fewer analyst days are consumed per finding, or (c) converting one-off audits into retainers where the marginal delivery day is cheaper.
- **The drift signal to instrument now**: analyst-days consumed per engagement. If that number rises while price stays flat, margin is eroding and the quarterly pack will not show it until the quarter is closed.

## 11. Unreconciled / open items

| # | Item | Status | What resolves it |
|---|---|---|---|
| R1 | **Founder delivery time is not costed.** §1–§10 assume delivery by hired analysts. | UNRECONCILED | Parth's decision (§0.2). If he delivers, charge his days at the $600–1,200 freelance band [S15] and every margin above drops. |
| R2 | Win rates, retention, and pilot→retainer conversion are assumptions, not measurements. | MODELLED ONLY | Two paid quarters of cohort data. The §9 sensitivity exists precisely because this is unknown. |
| R3 | Support uplift (20%) is not measured against real engagements. | MODELLED ONLY | Time-track the first three engagements by activity code. |
| R4 | Compute cost is priced at published rates while current usage is free-tier. | MODELLED | The moment a paid model is used, §4.2 becomes an actual — re-run this model. |
| R5 | Contractor market rate for India-based AI red-teamers is not sourced (only salaried bands). | GAP | Three quotes from Parth's network before Stage 1. |
| R6 | Insurance is budgeted from small-business cyber bands [S22], not a quote for offensive-security work. | GAP | Broker quote — offensive security and E&O for red-teaming carry non-standard exclusions. |
| R7 | No GST/tax treatment modelled. | GAP | Export of services is zero-rated under GST with a valid LUT [S23]; the Ops pack should carry the LUT filing date. No revenue, no books yet, so nothing to reconcile. |

**Nothing in this document is an actual.** Epimetheus Red has no customers, no invoices, and no cost ledger. Every `[S]` figure is a market observation; every `[M]` figure is an assumption with its basis stated. The first paid engagement converts the whole page from a model into a measurement.

## 12. Sources

| Ref | Source | URL |
|---|---|---|
| S1 | AI Vyuh — AI Red Teaming Pricing 2026 (bands, per-vulnerability costs via Mindgard data) | https://security.aivyuh.com/blog/ai-red-teaming-pricing-2026 |
| S2 | CybersecuritySwitzerland — State of Red Teaming 2026 (market size, $97K average engagement, talent gap 22,000) | https://cybersecurityswitzerland.com/research/state-of-red-teaming-2026 |
| S3 | Bluefire Redteam — Red Team Cost 2026 | https://bluefire-redteam.com/red-team-cost |
| S4 | Synack — How Much Does a Pentest Cost? 2026 ($5K–$100K+, typical $10K–$30K, all-types average ~$18,300) | https://www.synack.com/blog/penetration-testing-cost |
| S5 | ConsultingDemand — Cyber Security Consulting Rates 2026 (UK £599/day, US $225–450/hr, regulatory premium) | https://consultingdemand.com/blog/cybersecurity-consulting-rates |
| S6 | Claru — EU AI Act red teaming requirements (Art. 55, enforcement 2 Aug 2026, fines €15M/3% and €35M/7%) | https://claru.ai/solutions/eu-ai-act-red-teaming |
| S7 | 6figr — Penetration Testing salaries India 2026 (average ₹25.9L) | https://6figr.com/in/salary/penetration-testing--s |
| S8 | AmbitionBox — Penetration Tester salary India 2026 | https://www.ambitionbox.com/profile/penetration-tester-salary |
| S9 | infosec.qa — AI Security Engineer Salary 2026 (US bands $150K–$700K+) | https://infosec.qa/blog/hire-ai-security-engineer-2026 |
| S10 | Morph — LLM API pricing 2026 (Opus 4.8 $5/$25, Sonnet 4.6 $3/$15, cache reads 10% of input) | https://www.morphllm.com/ai-coding-costs |
| S11 | DevZero — AWS CloudWatch pricing 2026 ($0.50/GB standard ingestion) | https://www.devzero.io/blog/aws-cloudwatch-pricing |
| S12 | CloudBurn — Amazon OpenSearch pricing 2026 (S3 replica $0.024/GB-mo) | https://cloudburn.io/blog/amazon-opensearch-pricing |
| S13 | Fluence / DigitalOcean — Basic Droplet 2vCPU/4GB $24/mo; backups 20% | https://www.digitalocean.com/pricing/droplets |
| S14 | ComputePrices — Modal vs RunPod H100 pricing 2026 ($2.69–$3.95/hr) | https://computeprices.com/compare/modal-vs-runpod |
| S15 | AY Automate — AI consultant day rates 2026 (freelance $600–$1,200/day) | https://www.ayautomate.com/blog/ai-consultant-hourly-rate-guide-2026 |
| S16 | Belkins — B2B cost per lead benchmarks 2026 (cybersecurity $2,800 CPL) | https://belkins.io/blog/b2b-cost-per-lead |
| S17 | GTM8020 — CAC statistics 2026 (cybersecurity SaaS 5:1 LTV:CAC, $15,500 LTV / $3,441 CAC) | https://www.gtm8020.com/blog/customer-acquisition-cost-statistics |
| S18 | Devrix — B2B CAC benchmarks (3:1 LTV:CAC stability benchmark) | https://devrix.com/tutorial/b2b-customer-acquisition-costs-55-sector-specific-figures |
| S19 | InCommand — consulting utilisation benchmarks 2026 (70–85% individual, 65–75% firm) | https://incommand.ai/blog/complete-guide-utilization-rate-consulting |
| S20 | Saibon — consultant utilisation benchmarks (revenue per consultant ~$199K at 68.9%) | https://www.saibongroup.com/blogs/consultant-utilization-rate-benchmark |
| S21 | HybridHero — consulting margins 2026 (boutique 20–40%, top performers 50–70%); Cinode (healthy GM 30–50%) | https://hybridhero.com/blog-industries/consulting/consulting-firm-margins-shrinking |
| S22 | Truescho — cyber insurance for small business 2026 ($1,200–$7,000/yr) | https://truescho.com/en/blog/cyber-insurance-small-business-2026 |
| S23 | N C Agrawal — GST on export of software & IT services from India (zero-rated, LUT) | https://ncagrawal.com/gst-on-export-of-software-services-from-india |
| S24 | AI Biz Hub — loaded employee cost, BLS data (1.30× multiplier; 1.25–1.4× range) | https://aibizhub.io/articles/true-loaded-cost-of-an-employee-bls |
| S25 | FRED / Yahoo Finance — USD/INR ≈ 94.5–95.6, September 2026 | https://fred.stlouisfed.org/release/tables?eid=23340&rid=17 |
| S26 | Lucidity — AWS OpenSearch cost guide 2026 (UltraWarm ~$0.03/GB-mo); CloudZero — S3 Standard / Standard-IA rates | https://www.lucidity.cloud/blog/aws-opensearch-pricing |

*All URLs retrieved 2026-09-15.*

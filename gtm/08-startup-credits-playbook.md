> **HISTORICAL / SUPERSEDED — not current product promises or approved outreach.** Preserve the dated plan, measurements and narrative below as context, not a successful current campaign attestation. Raw benchmark/evidence artifacts remain unchanged. The [current capability/publication contract](../docs/CURRENT-CAPABILITY-CONTRACT.md) overrides old engine-count, automatic-patch, complete-coverage, signed-proof, SaaS, isolation, retention and delivery claims. Degraded or incompletely verified runs cannot expose reports, Trust Centers, exports, clean-posture claims or verified-fix badges; pending review or a disclaimer is not permission to ship. Reverify evidence/authorization before reusing any outreach or disclosure draft.

# Epimetheus Red — Startup Programs & Credits Playbook

Purpose: where to get compute/API resources as a pre-seed, solo-founder AI-security
startup in India, in priority order, with the actual eligibility gates.
Last compiled: 2026-09-30. Verify terms on the official pages before applying —
these programs change faster than any editorial write-up tracks them.

---

## 0. Bottom line

- **Claude for Startups (Standard tier): we are a strong product-fit applicant, but
  the gate is paperwork, not product.** We get in *if* we are an incorporated entity
  with a company-domain email. Unincorporated → automatic rejection.
- **Microsoft Founders Hub is the easiest high-value win today** — free, no equity,
  no investor needed, global incl. India.
- **AWS Activate has a specific India path** (DPIIT / Startup India recognition).
- Stack them: Anthropic explicitly permits combining its credits with AWS Activate,
  Google for Startups Cloud, and Vercel for Startups.

---

## 1. Anthropic — Claude for Startups (the priority)

Apply: https://www.anthropic.com/startups  (form at claude.com/programs/startups)

### 1.1 Tiers (2026)

| Tier     | Credits      | How you get it                                   | Notes                          |
|----------|--------------|--------------------------------------------------|--------------------------------|
| Standard | $5,000       | Direct application, no VC/accelerator needed     | Where we realistically land    |
| Partner  | $25,000      | Referral code from an Anthropic VC/accelerator   | Apply cold = capped at Standard |
| Premium  | up to $100,000 | Anthropic discretion, top-tier-VC-backed only  | Not our lane yet               |

All tiers: 12 months, Claude API usage only, non-transferable. Awarded startups also
get Anthropic's highest public API rate limits and founder events/workshops.

### 1.2 Eligibility gates (the actual bar)

- ✅/❌ **Registered, incorporated business entity.** Anthropic will not award
  credits to an unincorporated side project or pre-incorporation idea. HARD GATE.
- **Company email address** (domain email, e.g. founders@epimetheus-red.dev).
- **Specific, genuine Claude use case** — not a placeholder.
- Founded within the last 4 years.
- No prior Anthropic startup credit award to the same company (one-time program).
- VC backing is NOT required to apply for Standard. It only unlocks Partner/Premium.

### 1.3 How to apply

1. Confirm incorporation status; have the entity registration details ready.
2. Create a Claude Console account; note the API **organization UUID** (form asks for it).
3. If any VC/accelerator contact holds an Anthropic partner referral code, get it
   BEFORE submitting (applying cold caps you at Standard).
4. Write the specific use-case answer (see 1.4).
5. Submit; expect processing longer than same-day; no published appeal process.

### 1.4 The use-case answer — how we position (honest, specific)

Claude is not an afterthought in our product — state exactly where it sits:

- **Leviathan (our red-team engine) uses Claude as the judge model** that grades
  whether an AI app's model was actually jailbroken vs held. This is the LLM-gateway
  dependency we have been running on unstable third-party gateways all along; Claude
  credits make it permanent and reliable.
- Our product = **continuous security testing for AI apps & autonomous agents**:
  we attack the target and verify the fix actually works.
- Verifiable substance to cite (all true, all in the repo): 5 wired engines, the
  cross-engine correlation graph, the fix-retest loop, and **4 externally validated,
  independently reproduced findings** in real OSS MCP servers.
- **Do NOT claim traction we don't have** (customers, revenue, funding). In a program
  run by the company whose models we invoke, a fabricated metric is the fastest way
  to lose credibility. Specificity and honesty are the levers.

### 1.5 Why this is a good fit for Anthropic

AI security / AI safety tooling is squarely adjacent to Anthropic's stated mission,
and we build *on* Claude, not around it. That is a genuinely favorable profile for
this program — the risk is not "wrong startup," it is "wrong paperwork."

---

## 2. The prerequisite (do this first regardless)

The Claude application, and most programs below, need:

- [ ] **A registered entity.** Options: Indian Pvt Ltd / LLP, or a US Delaware
      C-Corp (Stripe Atlas, Clerky). Any incorporated entity works for the programs.
- [ ] **A real domain** (e.g. epimetheus-red.dev) — we currently only have
      epimetheus-red.vercel.app, which is not a company domain.
- [ ] **A company-domain email** on that domain (founders@ / hello@ ).
- [ ] DPIIT recognition (Startup India) — unlocks the India-specific AWS path below.

Nothing below can be fully claimed without the first three. This is the real
critical path, not more product work.

---

## 3. The other programs (organised comparison)

| Program | Value | Equity | Investor needed? | India? | Effort | Best for |
|---|---|---|---|---|---|---|
| **Microsoft for Startups Founders Hub** | up to $150K Azure; entry ~$1–5K self-serve | None | No for entry; yes for top $100–150K tier | Yes (global) | Low — apply today | Azure + Azure OpenAI + GitHub Enterprise + M365 in one bundle |
| **AWS Activate** | Founders $1K; Portfolio $10K–100K; up to $200K provider-backed | None | Only for Portfolio tier | Yes — **DPIIT startups get $5K directly**; NASSCOM 10K / T-Hub / CIIE.CO provide larger | Medium | Broadest cloud + can run Claude via Bedrock |
| **Google for Startups Cloud** | $2K MVP; $200K standard; up to $350K AI track (Seed–Series A) | None | Partner access often needed | Yes | Medium | AI-first track fits us; also Google for Startups Accelerator: India is equity-free |
| **NVIDIA Inception** | Credits, tech support, go-to-market | None | No | Yes (global) | Low | Free AI-startup membership; no equity |
| **Vercel for Startups** | Platform credits on a stack we already use | None | No | Yes | Very low | We already host on Vercel — free to grab |
| **OpenAI** | No open public startup-credit program in 2026 | — | — | — | — | Practical path is Azure OpenAI via Founders Hub |

Notes:
- **Stacking is allowed.** Anthropic's own guidance permits combining its credits
  with AWS Activate, Google for Startups Cloud, and Vercel for Startups.
- **India-specific AWS lever:** DPIIT-recognised (Startup India) startups get $5,000
  in AWS Activate credits directly; approval also requires a working company website
  and a company founded within 10 years.
- **Google for Startups Accelerator: India** runs on a cohort cycle (June–Sept in
  2026); equity-free; offers cloud credits subject to review.

---

## 4. Recommended sequence

1. **This week — unblock the prerequisite.** Confirm/complete incorporation, buy the
   domain, stand up the company email, start DPIIT recognition. Nothing else in this
   document matters until this is done.
2. **Apply Microsoft Founders Hub immediately** (free, instant, no gate) — gets us
   Azure + Azure OpenAI + GitHub Enterprise now.
3. **Apply Claude for Startups Standard** once the entity + domain email exist.
   Ask around for a partner referral code first.
4. **Grab the easy ones:** Vercel for Startups, NVIDIA Inception.
5. **AWS Activate via DPIIT** ($5K) — also covers Claude via Bedrock.
6. **Google for Startups Cloud (AI track)** — target the next India cohort.
7. Stack whatever is awarded; use the Claude credits specifically to make Leviathan's
   judge path permanent instead of depending on flaky third-party gateways.

---

## 5. Open assets to produce (next actions)

- [ ] Claude application use-case answer (draft from repo, honest, specific).
- [ ] Microsoft Founders Hub application (short).
- [ ] One-paragraph company blurb usable across all applications.
- [ ] Confirm entity + domain email status with founder.

---

## 6. The fastest incorporation path (India, solo founder, 2026)

Status as of 2026-09-30: not incorporated. This is the critical path — no program
grants credits to a pre-incorporation company, so this block comes FIRST.

### 6.1 Structure decision (the only real choice)

| Structure | People needed | Timeline | Cost | Verdict for us |
|---|---|---|---|---|
| **OPC** (One Person Company) | 1 member + 1 nominee (paper-only) | ~10-15 working days incl. DSC | ~₹999-2,000 via registrar (DIY ~₹5k all-in) | Fastest solo option, but caps: paid-up cap ₹50L / turnover ₹2cr, awkward for VC later |
| **Pvt Ltd** | 2 directors + 2 shareholders (family member can be 2nd) | ~10-15 working days real; ROC 2-10 working days processing | ₹3,000-10,000 via registrar | Best long-term: VC-ready, DPIIT-friendly, no caps. Marginal extra effort |
| **LLP** | 2 partners min | 7-15 working days | ~₹2,000-6,000 | Not recommended — cannot raise equity funding |

Decision rule:
- Someone (parent/sibling) willing to be a 1%-share second director → **Pvt Ltd**. The
  right destination anyway; don't pay twice by converting OPC later.
- Nobody available → **OPC now, convert to Pvt Ltd before any raise**.

### 6.2 The 7 steps (Pvt Ltd / OPC path)

1. **Get Class 3 DSC** (digital signature cert) for the director(s). 1-2 days, ₹1-2k.
   (OPC: 1 DSC. Pvt Ltd: 2.)
2. **SPICe+ Part A — name reservation** on MCA V3 portal. 2-4 days. Have 2-3 name
   choices in mind (e.g. "Epimetheus Red Technologies Pvt Ltd" + variants).
3. **SPICe+ Part B — incorporation filing.** Draft MOA/AOA, attach identity+address
   proof (PAN, Aadhaar, bank statement/utility bill, passport photo). Includes PAN
   and TAN allotment in the same form. ROC clears in 2-10 working days.
4. **Certificate of Incorporation + CIN** issued. You are now an incorporated entity.
5. **Open a current account** in the company name (required for Founders Hub
   verification and AWS). 2-5 days; e-KYC banks are fastest.
6. **Files reserved: domain + company email.** Candidate domains checked
   2026-09-30, all unregistered: epimetheus-red.dev, epimetheusred.dev,
   epimetheusred.ai, epimetheus-red.ai, epimetheus.red (RDAP 404; confirm at
   purchase). Buy one (~₹1-1.5k/yr) + Zoho Mail free tier for the company domain
   (or Google Workspace ₹135/user/mo).
7. **DPIIT recognition** on startupindia.gov.in / NSWS. Free, ~1-4 weeks after
   incorporation. Unlocks: AWS Activate $5,000 DPIIT path, Startup India tax
   benefits, and credibility with every other program.

### 6.3 Realistic timeline

- Week 1: DSC + name reservation + SPICe+ Part B filing.
- Week 2: incorporation certificate, current account, domain + email live.
- Week 2-3: DPIIT application in.
- Week 3-4: Claude for Startups + Founders Hub applications submitted (DPIIT
  running in parallel — not a blocker for Claude).

Total: **~3 weeks to submission**, ~₹7-15k in fees depending on structure and
registrar. Using a registrar (Vakilsearch/IndiaFilings/RegisterKaro) is worth the
₹2-5k premium over DIY for error-free filing — a rejected SPICe+ form is the most
common source of delay.

### 6.4 Pre-step to check (do not skip)

DRDO engagement terms: if Parth's DRDO SAG internship agreement restricts outside
business activity (government-adjacent roles often do), confirm whether the
restriction applies to interns, and get a read on it before registering. This is a
2-minute check that prevents a much larger problem later.

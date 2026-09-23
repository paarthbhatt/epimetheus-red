# GTM Research: Sales Motion & Customer Acquisition

**File:** `/home/batman/company/intel/epimetheus-red/gtm/03-sales-acquisition.md`
**Company & Product:** Epimetheus Red — continuous AI security testing, service-first
**Author:** NIGHTWING (sales/acquisition)
**Execution Context:** Solo founder (Parth Bhatt); milestone = land ONE external AI app and produce a finding the owner fixes. Positioning line: *"Epimetheus Red continuously attacks your AI application and verifies that your fixes actually work."*
**Tone:** concrete, honest, zero hype. Every claim below is something a solo founder can execute this month. Pricing is directional, not market-verified — treat it as a starting band, not evidence.

---

## 1. The sales motion, staged

The motion is deliberately staged to match how the company is actually sold today. The product is the proof vehicle, not the pitch.

| Stage | What it is | Who it's for | How it converts |
|---|---|---|---|
| **0. Baseline assessment** (now) | Low-friction fixed-price "AI security baseline" on a repo + one staging endpoint | Technical founders pre-product/investment | One visible finding the owner fixes = proof of the whole motion |
| **1. Full assessment** (standard) | Deeper fixed-scope engagement, wider surface, formal report | Founders post-funding / pre-procurement | Baseline find → deeper/more surfaces → upsell |
| **2. Continuous retainer** (milestone +1) | Monthly campaigns against their stack + fix verification on every change | Anyone who fixed something real during baseline/full | "Your security regresses silently; we prove fixes stay fixed" |
| **3. Self-serve SaaS** (deferred) | Productized scanning portal | Anyone | Only after stages 0–2 have built the evidence library and benchmarks |

Rule of the whole motion: **never sell the platform, sell one verifiable finding, then sell the loop that keeps it closed.**

### 3.0 The first-customer offer ("AI security baseline")

**What it includes** (written into a one-page SOW, 45 minutes of the founder's time maximum):

1. Read-only source scan of one repository (Guardiant engine).
2. Prompt/LLM layer tests against one staging endpoint (Entropy engine).
3. Adversarial attempts against the same scope (Leviathan engine).
4. Campaign of the live attack patterns from the catalog (6 classes, 47+ patterns, mapped to MITRE ATLAS / OWASP LLM Top 10) — automated + human-confirmed.
5. **A short written report, not a dashboard:** top findings with reproduction steps, the exact payload, and a one-line fix recommendation per finding.
6. **Fix verification:** you patch, we re-run the identical attack in the identical harness and show `Blocked` or `Still exploitable`. This is the differentiator and it ships inside the baseline, not as a premium extra.
7. A 30-minute readout call to walk the findings and the fix diff.

**Turnaround:** 10 business days from signed SOW. Findings are staged to the founder at day 7 so their team can start patching while the report is written. A baseline that drags past 2 weeks kills the momentum — hard deadline, no exceptions.

**Explicitly excluded (say it in the SOW, saves you from scope creep):** production traffic, multi-tenant prod data, code changes by us, and "certification" of any kind. The deliverable is evidence and a verified fix, not a guarantee.

**Price point logic:** US$2,500 fixed. Low enough that a funded technical founder approves it without a procurement process and without a security team; high enough to filter tire-kickers and to cover ~4–6 focused days of real work. It is deliberately underpriced relative to value on purpose — the margin is captured on the *next* sale (retainer or full assessment at the standard band, see §2), and the baseline itself generates a case study you could not buy for $2,500.

**What you ask for in return (negotiate at the SOW, never later):** the customer agrees at signature that, if they fix at least one finding, Epimetheus Red may publish an anonymized case study (their name, finding class, fix diff, retest result — full approval gate on the text) plus one line of testimonial, and they intro you to one peer founder running a similar stack. Asking up front converts an awkward post-delivery favor into a contractual clause; asking afterward is begging.

---

### 2.1 Outreach: cold vs warm without sounding like a vendor

**The core rule — be useful, not interested.** Vendors say "I'd love to connect / align / add value." That language alone is the tell. Instead: name *their* app, show *your* evidence, and ask a *specific* question. Never pitch the platform in the first touch; pitch one finding or one risk.

**Warm approach (you share prior surface):** they replied to your thread, starred your repo, you found a bug in their repo last month, an incident in your tracker matches their stack. Warm beats cold 10:1 — go warm first every time. The message opens with *that shared artifact*, not with your existence.

**Cold approach:** only with a *reason* — a public launch, a tool/MCP integration you can see in their changelog, a recent incident near their stack, a compliance question in their community. If you have no reason, you have no message; wait and find one.

**Sequence (both modes):**

1. **Touch 1 — the artifact.** DM / email / reply with one concrete observation or teardown. No ask except attention. (A teardown of an app they run, or of *their* app, is the single strongest opener this business has.)
2. **Touch 2 (3–5 days later) — the question.** One specific question about their surface ("do you gate tool calls behind user approval?"). No link, no CTA.
3. **Touch 3 (3–5 days later, only if there was a reply) — the offer.** "If you want, I'll run the baseline on your staging scope. You keep the findings either way; if you patch one, I re-run the attack to prove it's closed. That's the whole offer."
4. **Failsafe (day 7, no reply):** one last note that closes the loop and stops. *"Assume not a fit — replying 'later' or 'no' is equally fine so I stop writing."* Respecting a no is itself a selling point for a security vendor.

**Do-not list (from the brand doc, §5):** no hype words, no urgency/fear fabrication, no "military-grade", no "let's hop on a quick call" in the first message, no mass-blast copy, no attachment without permission.

### 3 message templates (tuned to the positioning line)

**Template A — DM (X), warm, after a shared artifact**

> Hey [name] — the [tool type] you shipped last sprint is the exact surface where I keep finding [prompt-injection / BOLA / tool-authz / secret] issues. I broke one in a similar app in [7 lines — link to teardown writeup], root cause [one clause], fix is a [one-line] patch.
>
> Do you gate [tool call / endpoint] behind a user check today, or is it open to whoever reaches the endpoint? Curious because it decides whether that class applies to you.

Why it works: names their app, shows work, asks a real technical question with only two possible answers. No pitch, no link spam, no calendar.

**Template B — cold email, specific, evidence-first**

> Subject: [app name] — found [risk class] pattern while looking at it
>
> Hi [name],
>
> Pointed my security harness at [app name]/[the stack you could actually see] and got one reproducible hit in [surface]: [2–3 concrete lines: what an attacker does, what happens, what data/tool is reachable]. Everything else was clean — I'm not sending you a laundry list.
>
> The interesting part is the fix: [one-line patch]. I don't stop at the finding. If you apply it, I re-run the same attack and show whether it's actually closed — the recheck is the part scanners skip.
>
> If you want, I'll run the full baseline on a staging scope: fixed price, findings are yours either way, no meeting required — reply "yes" or "tell me the scope". If it's not a fit, "no" works and I'll drop it.
>
> — Parth

Why it works: it's a report, not a pitch; the "no meeting required" and "reply no" lines remove the two friction points technical founders feel.

**Template C — X reply (to their launch / thread / changelog post)**

> Nice launch. The [tool/MCP integration] is exactly where "[we verify your fixes work]" has to hold — I've seen this class of [risk] pop up right after [a feature like theirs] ships, because [one-line mechanism]. Curious whether [specific Q about their guard]. Ran similar apps through my harness if that's useful: [link].

Why it works: a reply-thread touch reads as public commentary, not a pitch; it seeds the fix-verification point inside *their* conversation, and passersby see it.

---

### 2.2 Objection handling: top 5

Structure for every objection: **honor what's true in it, then reframe around the differentiator.** No arguing, no fear-mongering.

**1. "We have a scanner / we use Promptfoo/Garak/guardrails."**

> Honest: good, and you should. A scanner tests inputs and writes a report. My difference is upstream of the report: I re-run the same exploit against the patched build and prove it fails. When your last finding was fixed, did you replay the identical attack to confirm? That's not a nicety — it's the step that makes remediation real instead of a Jira status. Scanners also test one layer; your agent failure is usually a *chain* through code → authz → tool → data, which is what I correlate. Keep the scanner. Add the loop.

**2. "Too early — we're pre-launch."**

> Pre-launch is the cheapest moment this class of bug ever gets fixed — one staging endpoint, no production risk, no customers already holding the poisoned input, no procurement. You're not "paying for a scan now"; you're buying a **fix list before your app has users**. And you keep the findings either way. The baseline is 10 days; the alternative is inheriting the same bugs with an incident attached. That said, if you genuinely have zero tool/data surface yet — no MCP, no tool calls — I'll tell you plainly to wait, because there's nothing to attack yet. That honesty is why you can trust the report when I do find something.

**3. "We'll do it later."**

> Later is a fine answer if there's no exposure *today*. So let's define the event that makes it "now": the first customer with real data, the first tool call without human approval, the first procurement questionnaire, the first agent in production. Pick one and I'll calendar a 10-day baseline for the week before it. The cost of "later" isn't the $2,500 — it's that the fix list arrives *after* the surface exists, when it's 10x harder. If you tell me the trigger, I'll stop emailing and show up when it fires.

**4. "What do you actually find?"**

> Don't take my word — here's the catalog: 6 attack classes, 47+ reproducible patterns, each mapped to MITRE ATLAS and OWASP LLM Top 10 (link to repo). Concretely, the things that come up most: injected system prompts leaking secrets, tool calls authorized without a human check (BOLA/IDOR), agent-visible secrets in code, and chains — a poisoned document forcing the agent to reach a tool it shouldn't. Example from an assessment last month: [teardown name/one-liner]. And the honest answer for *your* app: I don't know until I run it. That's why the baseline is low-friction — you find out in 10 days and keep everything it surfaces.

**5. "AI security isn't real — it's just FUD."**

> I'd say the same if I couldn't show a payload. So: it's application security over an unfamiliar interface. Your agent reads untrusted text and then decides whether to call a tool on your data — that's the same authorization bug your web app has, plus one new channel: instructions embedded in the input the model can't distinguish from its own. The failures are ordinary and reproducible, not mystical: I can show you a one-page teardown of [their stack class] where [concrete consequence]. Real as a misconfigured S3 bucket, just easier to miss. If it weren't real, my catalog would be empty — it's not.

---

## 2. Price & packaging (service stage)

Directional bands anchored to what the market clears and to the brand doc's published ranges (`04-marketing-brand.md` §4: assessment $5k–10k; continuous $1,500–3,000/mo). Verify against live comps before quoting, but these are defensible starting points.

| Package | Price | Scope | Turnaround | Converts to |
|---|---|---|---|---|
| **AI security baseline** (on-ramp) | **$2,500 fixed** | 1 repo + 1 staging endpoint; 6 attack classes; written report + fix verification | 10 business days | Full assessment or retainer |
| **Full assessment** (standard) | **$5k–10k fixed** | Deeper scope: multiple endpoints, MCP/tool-adjacency maps, runtime behavior, formal PDF report, direct access to the founder during the engagement | 3–4 weeks | Retainer |
| **Retainer — Starter** | **$1,500–2,000/mo** | Monthly campaign on the baseline surface + fix verification on every change, one SLA'd turnaround per month | monthly | Upgrade tier |
| **Retainer — Continuous** | **$2,500–4,000/mo** | Weekly campaigns, posture *deltas per change* (new model, prompt, tool, permission triggers a regression run), quarterly executive readout | rolling | Standards/insurer channel |

**What triggers an upsell (be explicit, put it in the SOW so it's a natural step, not a chase):**

1. Baseline found ≥1 exploitable chain → the fix-verification retainer sells itself: *"you fixed it once; here's how you keep it fixed as your stack changes."*
2. Customer adds a new endpoint, tool, or MCP server mid-engagement → expand scope, not good will.
3. Customer hires for AI roles or gets a procurement questionnaire → they now have budget branded "AI security"; price to the standard assessment.
4. Real incident or near-miss during our tenure → the "continuous" argument is instant; offer the retainer the same week, not after.
5. Baseline produced a *repeatable* finding class (not a one-off) → that's a code smell worth a full assessment, not a patch.

**Pricing honesty rules:** fixed price, published, no per-seat nonsense; every quote says what's excluded in the same sentence as what's included; the baseline number only drops (never raises) if you want a specific case-study discount — which is a sales decision, not a negotiation.

---

## 3. The 30-day acquisition plan (goal: engagement #1 + a finding the owner fixes)

Working assumption: one person, outreach is a slice of the day, and the single win condition is **#1 baseline sold, run, and one finding patched with a verified retest.** Compete with the 90-day content sprint in `04-marketing-brand.md` — this plan borrows its teardown cadence.

### Week 1 — Arsenal and first warm shots
- Pick the **10 warmest** targets (start from `02-icp-targets.md` first-10, drop anyone too big/unreachable for a week-1 touch; keep the ones running a stack you can actually see). Record the trigger event for each.
- Productize the offer: write the one-page baseline SOW (scope, exclusions, fix-verification clause, case-study clause), the sample report artifact, and a 3-question discovery checklist. Ship the pricing page using §2 bands.
- **Publish teardown #1** of an open-source AI app in the ICP stack (from the `04-marketing-brand.md` table), with an upstream PR carrying the fix. This is the artifact every warm touch opens with.
- Send touches (Template A) to your **first 3 warm targets.** Concrete ask: none, just the artifact + one question.

### Week 2 — Obsess, don't blast
- **Teardown #2** published (different engine/attack class than #1 so the portfolio shows range).
- Send Template A/B to the **next 5–7** targets (warm first, cold only with a documented trigger). Track every reply in the sheet — five columns "conversation → offer → baseline → finding-patched → referral" (§4).
- Any reply at all → Template C-style follow-up in 3–5 days, then the baseline offer on reply (never before).
- Offer **one free 48-hour drive-by** on a single staging endpoint for the 1–2 most promising no-reply/borderline targets *only if* they have a real attack surface. Findings stay theirs; the teaser is one screenshot. (Offering this to everyone devalues the $2,500 package — ration it.)

### Week 3 — Run, don't sell
- **First live baseline starts.** Day 1–2: SOW signed (case-study clause in), scope locked, harness pointed at staging. Founder gets staged findings by day 7.
- Parallel: publish teardown #3 (or the live engagement's anonymized finding with the owner's permission) — recruiting material for the rest of the month.
- Book the readout call for day ~8–10. Nobody signs a retainer this week; the product of the week is the readout date.

### Week 4 — Close the loop (literally)
- Deliver the report. Walk the top finding, the fix diff, and the retest. **The milestone closes when the owner applies the fix and you re-run the attack to `Blocked` — make the retest the visual end of the readout.**
- Execute the SOW's return clause the same day: publish the anonymized case study, collect the testimonial, take the one referral intro, and (where viable) pitch the Starter retainer as the follow-on to the fix they just verified.
- Follow up on every open thread: offer-replied → baseline slot; baseline-run → retainer; retainer-no → calendar the trigger event (§2.2 objection #3).

**Where the plan can break (and the fix):** no teardown shipped → no artifact, cold reads as vendor spam (fix: week 1 teardown is non-negotiable); too much selling too early → touches turned into pitches (fix: the 3-template discipline); the baseline runs but the owner won't fix → the milestone fails even with revenue (fix: screen in the SOW for "will they patch?" via the case-study clause — a founder who won't sign it usually won't fix either).

---

## 4. Metrics that matter at this stage

Not SaaS metrics. The pipeline is conversations, not visitors. One spreadsheet, five columns, updated daily — no CRM.

| Metric | Definition | Stage target (30 days) | Why it matters / watch-out |
|---|---|---|---|
| **Conversations started** | Distinct founders who replied (any reply, even "no") | **15** | Volume kill-metric. If zero, the artifact or the list is wrong, not the offer. A "no" counts — it's signal. |
| **Baseline offers accepted → baselines run** | Signed SOWs + scans actually executed | **2–3 offered, ≥1 run** | Milestone engine. Everything after this is empty without a real assessment. |
| **Findings found** | Verified, reproducible findings across all baselines | ≥3 total, any severity | Watch-out: a baseline with zero findings fails as marketing — the first one must be scoped where something real lives. |
| **Findings owner agreed to fix** | Explicit commitment to patch at least one finding | **1** | The milestone's middle. Agreement is a conversation win even before the patch lands. |
| **Fixes verified** (retest passed) | Patch applied, same attack re-run, exploit blocked | **1** | The milestone. One patched, verified finding = the case study + the whole positioning line proved. |
| **Referrals / case studies** | Warm intros secured + published artifacts | 1 intro, 1 case study | The compounding asset — each converts the next baseline's ask into repeatable asking. |
| **Time from offer to decision** | Days between offer sent and yes/no | ≤7 days | If it exceeds 7, chase once and park it; don't nurture stalled deals at this stage. |

**Weekly operating rhythm:** every Friday, update the five columns, and answer one question — *"did this week make the milestone more or less likely, and what exactly did I do about it?"* Fifteen conversations, one baseline, one verified fix: that is the whole quarter's job, compressed to a month.

---

## Bottom line

Sell the **baseline** as a low-friction, fixed-price proof: one repo, one endpoint, 10 days, $2,500, negotiable-for-testimonial — and put the fix-verification retest *inside* the first offer, because it's the entire differentiator and it must survive its first real outing. Approach warm with an artifact, cold only with a documented trigger, and never pitch. Convert assessment → retainer in $1,500–4,000/mo bands, with upsell triggers written into the SOW. The 30-day plan is one teardown a week, one offer wave, one live baseline, and one verified fix at the end. Judge the month by conversations started → baselines run → fixed findings, not by traffic or pipeline volume.
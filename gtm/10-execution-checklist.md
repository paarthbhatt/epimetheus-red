# Epimetheus Red — Founder execution checklist (handoff)

Everything below is actionable from your side. Order matters; do not skip ahead.

---

## WEEK 1 — Foundations (₹1,500, ~3 hours total)

### Day 1
- [ ] Read your DRDO internship agreement for an outside-business-activity clause.
      2 minutes. If it restricts you, note it and pause incorporation (not outreach —
      outreach as an individual researcher is fine either way).
- [ ] Buy `epimetheus-red.dev` (~₹1,000-1,500/yr). It was unregistered when checked.
      Registrar options: Namecheap, Porkbun, GoDaddy (avoid renewal upsells).
- [ ] Create Zoho Mail free plan → `founders@epimetheus-red.dev` (or your name@).
      Zoho Mail free tier: 5 users, custom domain, 25GB each. 5-minute setup, MX records
      are on their setup wizard. No Gmail — Gmail is a documented AWS rejection reason.

### Day 2
- [ ] Microsoft for Startups Founders Hub: https://startups.microsoft.com
      - Sign in, "idea-stage" founder path (no incorporation required — verified).
      - Claim Azure credits (starts small, grows as you progress), Azure OpenAI,
        GitHub Enterprise.
      - Uses your founders@epimetheus-red.dev email.
      - ~15 minutes. Free. No equity. India eligible.
- [ ] AWS Activate Founders: https://aws.amazon.com/activate
      - Create AWS account with the company email.
      - Founders tier ($1,000 credits) — solo founders accepted; a live site +
        domain email helps approval.
      - Do NOT spend time on Portfolio tier yet (needs accelerator).

### Day 3
- [ ] Responsible disclosure: file all 3 advisories from
      `gtm/outreach/responsible-disclosure-drafts.md` via each repo's
      Security → Report a vulnerability tab. ~30 min. This is the ethical gate
      before anything public. Then set a calendar reminder: "30-day window" (day 33
      from filing) = earliest date for public write-up/X thread if no reply.

---

## WEEK 1-2 — X/Twitter

### Before posting
- [ ] Clean your profile: remove political hot takes, party/edgy content. Bio →
      "Building Epimetheus Red — AI agent security. Security intern @ DRDO.
      4x hackathon, 9 certs. I find real vulns and prove the fixes."
- [ ] Pin the product intro video.

### Posting schedule (from gtm/content/x-posts.md)
- [ ] Day ~4 (after disclosure filed): post Set A thread (6 posts), 8-9 AM EST,
      Tue or Wed. Space posts 2-3 days apart if you split.
- [ ] Day ~7: Set B (video intro post) or Set C (credibility) — whichever you
      didn't lead with.
- [ ] Respond to every reply within 24h. Repost good replies.

---

## WEEK 2 — Outreach emails (the money path)

### Send order (from gtm/outreach/company-specific-emails.md)
- [ ] Day 8: Vespper → founders@vespper.com (verified). Subject:
      "a verified path-traversal in a DOCX MCP — reachable in yours?"
- [ ] Day 8-9: AgentMail → support@agentmail.cc (ask to forward to founding team).
- [ ] Day 9: Mem0 → founders@mem0.ai (verified).
- [ ] Day 9-10: Keycard → X DM to @KeycardLabs / @ianlivingstone first; email
      (ian@keycard.ai) ONLY after verification.
- [ ] Day 10: Agentcard → X/LinkedIn DM to Karen Serfaty first; email
      (karen@agentcard.sh) ONLY after verification.

### Tracking (fill in gtm/outreach/tracking-sheet.md)
- [ ] After each send: target, address, date, follow-up date (day +4).
- [ ] Follow-up exactly once at day +4 using the follow-up line in the email file.
      Then stop. No third touch.

### Goal
- [ ] One reply → one 20-minute discovery call (script: gtm/outreach/discovery-call-script.md).
- [ ] From that call, one design partner: "run Epimetheus against your app, free,
      in exchange for honest feedback."

---

## MONTH 2+ — Only after a trigger

### Incorporate ONLY when one of these hits
- [ ] A design partner says yes and wants to invoice/NDA.
- [ ] A paid engagement is on the table (₹10k+).
- [ ] An investor conversation is scheduled.
- [ ] You need Claude for Startups specifically.

How (from gtm/09-founder-action-plan.md):
- [ ] Decide: Pvt Ltd (parent/sibling holds 1% as 2nd director — VC-ready, prefer)
      vs OPC (truly solo — cheaper, convert before any raise).
- [ ] Class 3 DSC → SPICe+ Part A (name) → Part B (incorporation, includes PAN+TAN).
- [ ] Company current account → domain + email already done.
- [ ] DPIIT recognition on startupindia.gov.in (free) → unlocks AWS $5k + tax benefits.

### Then apply to credit programs in order
- [ ] Claude for Startups: claude.com/programs/startups — ASK any accelerator/VC
      contact for a partner referral code FIRST ($25k tier vs $5k direct).
      Use-case answer: Leviathan judge + red-team tooling built on Claude.
- [ ] NVIDIA Inception (free, no equity, AI startups global).
- [ ] Vercel for Startups (you're already on Vercel).
- [ ] Google for Startups Cloud AI track (Seed-AI-first).

---

## Standing rules (do not break)

1. Never claim the engines found the 4 findings — they scored 0/4. The repo says
   so. Manual verification + the fix-retest loop found them. That's the honest
   claim and it's strong enough.
2. Only cite findings marked `target_verified` in gtm/external-validation/.
   The SSRF/path-write findings are reproduced but NOT fix-verified yet — the
   emails only cite the Word-MCP finding (the fix-verified one). Correct.
3. One follow-up per contact, then stop. No fake urgency, no "revolutionary."
4. Pre-revenue is stated, not hidden, in every message.
5. When you sign an NDA or take money, incorporate that week — don't let
   paperwork block a rupee.

## What I'm still holding for you
- [ ] When you get a design-partner yes: tell me, and I'll prepare the engagement
      packet (scope, NDA template, evidence packaging) the same day.
- [ ] If you want: I can draft the Claude for Startups application answers from
      the repo now, so the form is a copy-paste the day you're incorporated.
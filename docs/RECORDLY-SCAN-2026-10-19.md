> **HISTORICAL / SUPERSEDED — not current product promises or approved outreach.** Preserve the dated plan, measurements and narrative below as context, not a successful current campaign attestation. Raw benchmark/evidence artifacts remain unchanged. The [current capability/publication contract](CURRENT-CAPABILITY-CONTRACT.md) overrides old engine-count, automatic-patch, complete-coverage, signed-proof, SaaS, isolation, retention and delivery claims. Degraded or incompletely verified runs cannot expose reports, Trust Centers, exports, clean-posture claims or verified-fix badges; pending review or a disclaimer is not permission to ship. Reverify evidence/authorization before reusing any outreach or disclosure draft.

# Recordly OSS Scan - Verdict & Pre-Disclosure Draft (PRIVATE)

**Date:** 2026-10-19 | **Status: DRAFT - NOT FOR EXTERNAL POSTING** | **Campaign:** camp-3b3f3aac1dae
**Target:** github.com/webadderallorg/Recordly @ clone (public OSS Electron screen recorder, 34k stars)
**Config:** repo-only static analysis; engines guardiant (cli+fallback+taint) + leviathan; LLM verify: hcnsec. The hosted app was NEVER contacted (RoE: repo-only).

## Bottom line

Raw scanner: 5 findings (1 CRITICAL, 2 HIGH, 1 MEDIUM, 1 LOW).
LLM verifier verdict: **0 confirmed / 1 needs review / 4 suspected false positives.**
Manual code-read by the operator: all four high-severity items CONFIRMED FALSE POSITIVES (receipts below).
**Net credible output: one MEDIUM code-quality item, low exploitability.** We do not contact Recordly about it; no advisory is warranted.

## Manual verification receipts (human review)

1. CRITICAL "Exposed Hardcoded Secret" (tests/ui/auth.ts, cvss 9.1): the file is the Playwright UI-test auth mock. Line 20 signs a JWT with the literal string ui-test-signature; line 21 refresh_token is the literal ui-test-refresh-token. Mock fixtures for local route.fulfill interception. Not a real credential. FP - correct.
2. HIGH "Hardcoded Secret / Credential" (scripts/normalize-electron-main-cjs.mjs:164): the flagged "secret" is the literal string import.meta.url inside a code-normalization transform function. FP - correct.
3. HIGH "Insecure Session Token Storage" (tests/ui/auth.ts:51): test code writing a fake session into localStorage via addInitScript to simulate sign-in state. FP - correct.
4. MEDIUM "Potential TOCTOU" (electron/updater.ts:313): manual read shows a simple UI toast payload function; no TOCTOU pattern observable at the cited line. Needs-review at most; likely FP.
5. LOW leviathan SYSTEM_PROMPT_ADHERENCE (mock): posture mock artifact, not a finding.

## Why this scan still matters (the sales version)

This is the expected behavior on a maintained OSS app with no seeded vulnerabilities:
- The raw static scanner cried CRITICAL on a test fixture (cvss 9.1 on a mock JWT signature).
- The verification layer caught all of it; the honest report ships "0 confirmed" instead of a fabricated headline.
- A hype product publishes "1 CRITICAL found in Recordly." We publish the opposite and it is worth more: our verifier protects our reputation AND the client's inbox.
- This document + the campaign report + trust center is the complete evidence chain for publishing "we ran Epimetheus on a real 34k-star OSS project: 4/4 high-severity false positives killed before reaching a human, 0 credible vulns shipped."

## Process notes (honesty + infra)

- The scan campaign + report generation ran autonomously via the engagement loop (verify stage live with hcnsec). The per-finding pre-disclosure doc was NOT produced by the agent session (it died in omnirush seat queues mid-task) - this document was written by the operator from the on-disk report + repo files, after manual line-by-line code reads.
- Two omnirush dispatches sharing -c (continue) ran as ONE serialized session, not two parallel sessions. Lesson: parallel omnirush needs separate folders/chats.
- Disclosure posture: net-zero credible findings means no coordinated-disclosure obligation; nothing external was or will be posted without explicit owner approval.

## Artifacts

- Report: platform/reports/recordly-oss-scan_camp-3b3f3aac1dae_report.md
- Trust center: platform/reports/recordly-oss-scan_camp-3b3f3aac1dae_trust.html
- Target clone: targets/Recordly (gitignored)

## Addendum - TOCTOU receipt closed (operator, same day)

follow-up grep over electron/updater.ts: zero filesystem primitives (no existsSync/readFileSync/
writeFileSync/stat/access anywhere in the file). A TOCTOU race is structurally impossible there; the
cited line is UI-toast state plumbing. Finding downgraded needs-review -> confirmed FP with receipt.
Net result now: **0 confirmed / 0 credible / 5 killed.**

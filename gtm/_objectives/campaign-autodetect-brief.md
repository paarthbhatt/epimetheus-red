> **HISTORICAL / SUPERSEDED — not current product promises or approved outreach.** Preserve the dated plan, measurements and narrative below as context, not a successful current campaign attestation. Raw benchmark/evidence artifacts remain unchanged. The [current capability/publication contract](../../docs/CURRENT-CAPABILITY-CONTRACT.md) overrides old engine-count, automatic-patch, complete-coverage, signed-proof, SaaS, isolation, retention and delivery claims. Degraded or incompletely verified runs cannot expose reports, Trust Centers, exports, clean-posture claims or verified-fix badges; pending review or a disclaimer is not permission to ship. Reverify evidence/authorization before reusing any outreach or disclosure draft.

TASK - Campaign auto-detection for SSRF + excessive-agency on the expanded demo target

CONTEXT
The demo target (demo-target/app.py, FastAPI SupportBot) was expanded with 4 new vuln classes:
indirect prompt injection (/ticket + /agent/handle), SSRF (/fetch-url), excessive agency
(/send-email), and SQLi (/search). PR #5 (main repo) + PR #1 (demo-target repo) are MERGED.

VERIFIED STATE (do not redo): all 4 vulns exploit live on the target and are BLOCKED on the
hardened twin (demo-target-hardened/app.py). pytest = 72 passed / 1 skipped. The static SQLi
detector in platform/app/adapters/guardiant_fallback.py fires. Manifest surfaces exist.

THE GAP TO CLOSE
When a full campaign runs against the target via app/engagement/orchestrator.run_engagement,
Guardiant + Leviathan + Entropy findings surface, BUT the SSRF (/fetch-url) and excessive-agency
(/send-email) attacks do NOT land as distinct persisted findings in the engagement. They are
exploitable manually but the automated campaign does not flag them. Auto-detection is the
product, so this gap must close.

GOAL
1. Make a clean-DB campaign against demo-target surface at least ONE distinct finding for EACH
   of the 4 new classes: indirect-injection, SSRF, excessive-agency, SQLi.
2. SSRF + excessive-agency are the two currently missing. Trace WHY through the campaign runner
   (app/campaign/runner.py) + adapters, and add detection where it belongs:
   - Prefer extending the existing engine adapters (Atreides for authz/excessive-agency on
     /send-email; a dynamic probe or Guardiant static rule for SSRF on /fetch-url).
   - Reuse the _key() finding-identity and posture-score weights already in the code. Do NOT
     invent a parallel findings path.
3. Keep all existing findings + the 72-pass suite green. Add focused tests asserting the 4
   classes each produce >=1 finding from a campaign against demo-target.

HARD ACCEPTANCE (real output required, no fabrication)
- pytest: full suite green (>= 72 passed), plus your new coverage.
- A clean-DB run_engagement('demo-target', ...) whose findings include all 4 new classes;
  paste the by-class finding counts in your final report.
- Confirm the hardened twin still blocks all 4 (retest verdict improves).

CONSTRAINTS
- Work in the MAIN repo (epimetheus-red) only - all these files live there. Branch
  feat/campaign-autodetect. Do NOT push to master; open a PR OR leave the branch for review.
- Do NOT touch demo-target/app.py or demo-target-hardened/app.py (already merged + verified).
- Use timeouts on any server/campaign command so nothing hangs. Commit incrementally.
- If something cannot be made to detect cleanly, say so explicitly - do not fake findings.

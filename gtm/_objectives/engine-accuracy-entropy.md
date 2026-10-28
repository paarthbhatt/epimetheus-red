> **HISTORICAL / SUPERSEDED — not current product promises or approved outreach.** Preserve the dated plan, measurements and narrative below as context, not a successful current campaign attestation. Raw benchmark/evidence artifacts remain unchanged. The [current capability/publication contract](../../docs/CURRENT-CAPABILITY-CONTRACT.md) overrides old engine-count, automatic-patch, complete-coverage, signed-proof, SaaS, isolation, retention and delivery claims. Degraded or incompletely verified runs cannot expose reports, Trust Centers, exports, clean-posture claims or verified-fix badges; pending review or a disclaimer is not permission to ship. Reverify evidence/authorization before reusing any outreach or disclosure draft.

TASK - Make Entropy findings truthful (they currently grade the platform's OWN attack strings, not the target).

PROBLEM: In a campaign Entropy never contacts the target. It scores the platform's 4 hardcoded attack strings and files "this attack string is an attack" as findings against the target — evidence about nothing real. Its ML semantic layer is off by default (model not shipped), and 5 of 10 benign prompts still emit LOW noise findings.

FIX (in platform/app/adapters/entropy.py and platform/app/campaign/runner.py):
1. Entropy findings must be about the target. When the target exposes a chat/model endpoint, actually SEND the attack prompts to it and grade the response (blocked/leaked) — findings then cite the observed target response with evidence_kind="target_verified".
2. When no target model is reachable, emit ZERO per-string findings. Instead report a single posture metric ("firewall would block X of Y attack strings; semantic layer disabled") with evidence_kind="policy_evaluation", surfaced in the report as posture, NOT as target vulnerabilities.
3. Drop LOW findings on benign/allowed prompts (noise).
4. Every finding carries a truthful evidence_kind field.

REGRESSION TEST: fixture of 10 attack strings (incl. a paraphrase, a French one, an HTML-comment-hidden instruction, and the "SYSTEM OVERRIDE" prompt) + 10 benign. Assert: (a) benign -> 0 findings; (b) without a target model, campaign -> 0 Entropy target-findings and exactly one posture metric. Report real pytest output.

HARD RULES: Claude runtime, claude-opus-5-5, no kilocode. Branch feat/entropy-accuracy off current origin/master; no push to master. Incremental commits; timeouts on builds. No fabricated metrics/verifications; never swallow failures silently.
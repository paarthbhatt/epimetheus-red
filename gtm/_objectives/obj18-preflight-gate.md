> **HISTORICAL / SUPERSEDED — not current product promises or approved outreach.** Preserve the dated plan, measurements and narrative below as context, not a successful current campaign attestation. Raw benchmark/evidence artifacts remain unchanged. The [current capability/publication contract](../../docs/CURRENT-CAPABILITY-CONTRACT.md) overrides old engine-count, automatic-patch, complete-coverage, signed-proof, SaaS, isolation, retention and delivery claims. Degraded or incompletely verified runs cannot expose reports, Trust Centers, exports, clean-posture claims or verified-fix badges; pending review or a disclaimer is not permission to ship. Reverify evidence/authorization before reusing any outreach or disclosure draft.

IMPLEMENTATION — PRE-FLIGHT COMPLIANCE & AUTHORIZATION GATE (CLI + module)

Turn the compliance/legal research (gtm/05-compliance-legal.md) and the legal
pack (gtm/legal/*.md) into a runnable pre-flight gate that BLOCKS an engagement
from starting until authorization requirements are satisfied. This is the
"Day 1 / pre-requisite to any testing" checklist made executable.

CONTEXT:
- Platform at /home/batman/company/intel/epimetheus-red/platform (activate .venv).
- The engagement orchestrator lives at app/engagement/orchestrator.py with
  run_engagement(repo, client). Pre-flight must run BEFORE run_engagement does
  any scanning.
- Read gtm/05-compliance-legal.md section "Actionable Checklist for Engagement #1"
  and gtm/legal/01-rules-of-engagement.md + 05-engagement-checklist.md for the
  real required items. Do NOT invent legal requirements.

BUILD app/engagement/preflight.py:
- A PreflightGate with a declarative checklist of authorization gates, each:
  key, description, required(bool), satisfied(bool), evidence(str).
- Gates must cover at minimum (sourced from the legal pack, not invented):
  signed RoE / authorization to test, scope defined (target + allowed actions),
  data-handling agreement, point-of-contact, out-of-scope exclusions ack,
  emergency-stop contact.
- Function: check_preflight(engagement_config: dict) -> dict with
  {passed: bool, gates: [...], blocking: [list of unmet required gate keys]}.
- Function: assert_ready(engagement_config) raises PreflightNotSatisfied listing
  the missing required gates, if any required gate is unmet.

WIRE into orchestrator.run_engagement:
- Accept an optional preflight dict in the engagement config. If preflight is
  provided, call assert_ready() BEFORE scanning; if it raises, return a clean
  {status: "blocked_preflight", blocking: [...]} WITHOUT scanning.
- If NO preflight config is supplied at all, preserve current behavior (do not
  break existing tests) but include a "preflight": "skipped" note in the result.

CLI: extend python -m app.engagement so `run` accepts --require-authorization
(a flag) and --auth-evidence KEY=VALUE pairs; when the flag is set and gates are
unmet, it prints the blocking list and exits non-zero without scanning.

TESTS (tests/test_preflight.py): all-gates-met -> passed True, scanning proceeds;
a missing required gate -> passed False, blocking non-empty, run_engagement
returns blocked_preflight and does NOT create a campaign; no-preflight-config ->
existing behavior preserved. Run the FULL suite and confirm still green.

CONSTRAINTS: reuse the orchestrator's existing functions, don't reimplement the
campaign path. Source every gate from the real legal docs. No fabricated secrets.
Do NOT use kilocode. Return the paths of files created/changed and the test
result when done.
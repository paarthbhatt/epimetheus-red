> **HISTORICAL / SUPERSEDED — not current product promises or approved outreach.** Preserve the dated plan, measurements and narrative below as context, not a successful current campaign attestation. Raw benchmark/evidence artifacts remain unchanged. The [current capability/publication contract](../../docs/CURRENT-CAPABILITY-CONTRACT.md) overrides old engine-count, automatic-patch, complete-coverage, signed-proof, SaaS, isolation, retention and delivery claims. Degraded or incompletely verified runs cannot expose reports, Trust Centers, exports, clean-posture claims or verified-fix badges; pending review or a disclaimer is not permission to ship. Reverify evidence/authorization before reusing any outreach or disclosure draft.

IMPLEMENTATION — WIRE RETEST + REGRESSION INTO THE LIVE DASHBOARD UI
====================================================================
The dashboard (app/web/index.html + app.js) shows findings and posture, but the retest loop
and regression detection — the two differentiators — are not surfaced in the UI. Wire them in.

CONTEXT:
- Platform at /home/batman/company/intel/epimetheus-red/platform (tests via .venv/bin/python).
- app/web/{index.html,app.js,styles.css} = the single-page dashboard. app.js already fetches
  /findings and computes posture (SEV_WEIGHT). Match its existing style, no new framework.
- Backend already exposes: POST /findings/{id}/retest, POST /campaigns/retest (app/routes/findings.py),
  and regression via app/regression/detector.py (add a route if none exists:
  POST /campaigns/compare {baseline_id, candidate_id} -> detector.compare_campaigns(...)).

BUILD (frontend + any missing route):
- A "Retest" action per finding (and a "Retest all") that calls the endpoint and updates the
  row's status badge (reproduced -> fixed/still_vulnerable) live.
- A "Regression" panel: pick two campaigns, show verdict (improved/regressed/unchanged),
  posture delta, and new/resolved/persisted/severity-regressed counts.
- If POST /campaigns/compare doesn't exist, add it thin, reusing detector.compare_campaigns.

ACCEPTANCE (hard):
- Route(s) return valid JSON on a real 2-campaign DB (baseline=demo, candidate=hardened).
- app.js has no console errors on load (open index.html served by uvicorn; verify via a quick
  curl of the endpoints the page calls).
- Full suite green: .venv/bin/python -m pytest tests/ -q. Add tests/test_compare_route.py if
  you add the compare route.

RUNTIME: approved runtime only. Never shell out to kilocode. Return file paths when done.

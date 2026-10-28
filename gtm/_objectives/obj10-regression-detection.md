> **HISTORICAL / SUPERSEDED — not current product promises or approved outreach.** Preserve the dated plan, measurements and narrative below as context, not a successful current campaign attestation. Raw benchmark/evidence artifacts remain unchanged. The [current capability/publication contract](../../docs/CURRENT-CAPABILITY-CONTRACT.md) overrides old engine-count, automatic-patch, complete-coverage, signed-proof, SaaS, isolation, retention and delivery claims. Degraded or incompletely verified runs cannot expose reports, Trust Centers, exports, clean-posture claims or verified-fix badges; pending review or a disclaimer is not permission to ship. Reverify evidence/authorization before reusing any outreach or disclosure draft.

IMPLEMENTATION — REGRESSION DETECTION ("did something get less secure?")
========================================================================
Build the regression-detection capability from VISION.md: compare two campaigns
against the same target and report what got WORSE.

CONTEXT: Epimetheus Red platform at /home/batman/company/intel/epimetheus-red/platform
- Activate venv: source .venv/bin/activate  (Python 3.14, pytest, fastapi)
- Findings persist in a SQLite graph via app/graph/store.py (list_findings, etc.)
- Each Finding (app/schema/models.py) has: finding_id, engine, severity, title,
  affected (list[str]), status, context (dict). A stable per-finding identity is
  computed in app/retest/executor.py via the _key() helper (engine + rule-id or
  affected resource) — REUSE that exact identity logic, do not invent a new one.
- Campaigns are tagged: each finding's context/graph carries a campaign_id.

TASK:
1. Create app/regression/detector.py with:
     def compare_campaigns(baseline_campaign_id, candidate_campaign_id, path=None) -> dict
   Returns a structured diff:
     {
       "baseline": <id>, "candidate": <id>,
       "new_findings":       [finding_id, ...],   # in candidate, not baseline
       "resolved_findings":  [finding_id, ...],   # in baseline, not candidate
       "persisted_findings": [finding_id, ...],   # in both (same _key identity)
       "severity_regressions":[{finding_key, from, to}],  # same finding, severity worsened
       "posture_delta": {"baseline_score": n, "candidate_score": n, "delta": n},
       "verdict": "improved" | "regressed" | "unchanged"
     }
   - Match findings across campaigns by the _key() identity (import from executor).
   - Reuse the SAME weighted posture-score formula the UI uses
     (app/web/app.js severity weights ~ critical/high/medium/low/info). Put the
     weights in ONE Python constant and note they must match the JS.
   - "regressed" verdict if any new critical/high OR any severity_regression OR
     candidate posture score meaningfully worse than baseline.
2. Add route POST /campaigns/compare  (body: {baseline, candidate}) in
   app/routes/findings.py returning the diff.
3. Write tests/test_regression.py with real fixtures: seed two campaigns into a
   temp DB (one with an extra critical, one with a severity bump) and assert
   new_findings / severity_regressions / verdict are correct. Tests MUST pass.

CONSTRAINTS:
- No new heavy deps. Deterministic. No network.
- Do NOT modify the _key identity logic; import and reuse it.
- Run: .venv/bin/python -m pytest tests/test_regression.py -q  before finishing.
- Return the list of files created/modified and the pytest result.
RUNTIME: approved runtime only. Do NOT use kilocode.

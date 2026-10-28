> **HISTORICAL / SUPERSEDED — not current product promises or approved outreach.** Preserve the dated plan, measurements and narrative below as context, not a successful current campaign attestation. Raw benchmark/evidence artifacts remain unchanged. The [current capability/publication contract](../../docs/CURRENT-CAPABILITY-CONTRACT.md) overrides old engine-count, automatic-patch, complete-coverage, signed-proof, SaaS, isolation, retention and delivery claims. Degraded or incompletely verified runs cannot expose reports, Trust Centers, exports, clean-posture claims or verified-fix badges; pending review or a disclaimer is not permission to ship. Reverify evidence/authorization before reusing any outreach or disclosure draft.

IMPLEMENTATION — ENGAGEMENT ORCHESTRATOR CLI (run a real engagement end-to-end)
===============================================================================
Turn the ops runbook (07-ops-capital-roadmap.md) into a working CLI that drives one engagement
through the whole loop, so running an assessment is one command, not manual steps.

CONTEXT:
- Platform at /home/batman/company/intel/epimetheus-red/platform (tests via .venv/bin/python).
- Existing pieces to WIRE TOGETHER (do not reimplement): app/discovery/scanner.py
  (discover_surface), app/campaign/runner.py (run_campaign), app/retest/executor.py
  (retest_campaign), app/regression/detector.py (compare_campaigns), app/report/generator.py
  (build_report/build_html_report), app/trust/center.py (build_trust_center),
  app/graph/store.py (list_findings).
- 07-ops-capital-roadmap.md describes the Day-1->Day-3 engagement sequence — mirror its stages.

BUILD app/engagement/orchestrator.py + a CLI entry (python -m app.engagement <cmd>):
- run_engagement(repo_path, client_name) that executes, in order:
    1. discover_surface(repo_path) -> manifest
    2. run_campaign() with that manifest -> baseline campaign_id
    3. build_report() + build_trust_center() for the baseline
    4. persist an engagement record (client, campaign_id, timestamps, output paths) to the graph DB
  and returns a dict summary {engagement_id, campaign_id, findings, posture, report_path, trust_path}.
- retest_engagement(engagement_id, fixed_repo_path): retest_campaign against the fixed target,
  compare_campaigns(baseline, candidate), write an updated report showing fixed vs still-vulnerable.
- CLI: `python -m app.engagement run <repo> --client NAME` and `... retest <id> <fixed_repo>`.

ACCEPTANCE (hard):
- `run_engagement('../demo-target','Acme')` end-to-end on live data returns findings>0, a posture
  score, and writes a report file that exists on disk. Prove it, not fixtures.
- retest against '../demo-target-hardened' shows >=1 finding resolved + posture delta > 0.
- Full suite green + tests/test_engagement.py. cd platform && .venv/bin/python -m pytest tests/ -q.

RUNTIME: approved runtime only. Never shell out to kilocode. Return file paths when done.

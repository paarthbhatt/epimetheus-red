> **HISTORICAL / SUPERSEDED — not current product promises or approved outreach.** Preserve the dated plan, measurements and narrative below as context, not a successful current campaign attestation. Raw benchmark/evidence artifacts remain unchanged. The [current capability/publication contract](../../docs/CURRENT-CAPABILITY-CONTRACT.md) overrides old engine-count, automatic-patch, complete-coverage, signed-proof, SaaS, isolation, retention and delivery claims. Degraded or incompletely verified runs cannot expose reports, Trust Centers, exports, clean-posture claims or verified-fix badges; pending review or a disclaimer is not permission to ship. Reverify evidence/authorization before reusing any outreach or disclosure draft.

IMPLEMENTATION — ASSESSMENT REPORT GENERATOR (top priority)
============================================================
Build the billable deliverable that turns a campaign's findings into a
client-ready security assessment report.

CONTEXT: Epimetheus Red platform at /home/batman/company/intel/epimetheus-red/
platform/. It runs campaigns (Guardiant/Entropy/Leviathan adapters), stores
findings in a sqlite graph (app/graph/store.py), exposes a FastAPI app
(app/main.py) + REST routes (app/routes/findings.py). Findings are unified
models in app/schema/models.py (Finding: finding_id, engine, severity, title,
description, category, evidence[], remediation, status, detected_at, etc.).

BUILD (new files under platform/app/report/):
1. generator.py — a function build_report(campaign_id) -> str (markdown) that:
   - loads a campaign's findings from the graph store,
   - renders: header (client/target/date/scope), executive summary (posture
     counts by severity + engine), findings table, one deep-dive per CRITICAL
     finding (title, description, reproduction/evidence, remediation),
     remediation priorities, and a fix-verification/retest section reading
     Finding.status (open/fixed-verified/etc.),
   - is deterministic: same findings -> same report.
2. An HTML renderer (report/generator.py or report/html.py) that converts the
   same report into a clean printable HTML report. Minimal editorial styling
   inline (system fonts, severity color accents, no frameworks).
3. Wire it: add /campaigns/{id}/report endpoint in app/routes/findings.py that
   returns the report as HTML (Accept text/html) or markdown (text/markdown).
4. tests/test_report.py — build a campaign with 2-3 fake findings, assert the
   report contains the findings, severity counts, and the CRITICAL deep-dive.

Run `python -m pytest tests/test_report.py -q` from platform/ (use the venv at
platform/.venv). Do NOT touch the schema or adapters. Return a ≤150-word
summary + files written + test result.
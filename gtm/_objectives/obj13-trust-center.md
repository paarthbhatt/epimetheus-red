IMPLEMENTATION — TRUST CENTER (public, shareable proof page; monetization surface)
==================================================================================
From VISION.md: "Can I prove my security controls work?" and the Trust Center monetization
idea. Build a self-contained, shareable HTML Trust Center that a customer can publish to show
their AI security posture — generated from real campaign + retest data.

CONTEXT:
- Platform at /home/batman/company/intel/epimetheus-red/platform (tests via .venv/bin/python).
- app/report/generator.py + app/report/html.py already render assessment reports — REUSE their
  helpers and CSS language; do not fork a second styling system.
- app/graph/store.py: list_findings(campaign_id), get_finding_chain(); findings carry status
  (reproduced/fixed) after retest. Posture-score weights live in app/web/app.js
  (SEV_WEIGHT critical:15 high:8 medium:3 low:1) — REUSE the same weights, do not invent new.

BUILD app/trust/center.py:
- build_trust_center(campaign_id) -> str (HTML). A public-safe page showing:
    * posture score + band (reuse the exact weight formula)
    * counts by severity, engines exercised (all 5 names)
    * "fixes verified" tally from retest (status==fixed), with a Attack->Fix->Verified count
    * last-assessed date, NO raw secrets/PII (scrub with «REDACTED»), NO internal file paths
- A route POST/GET /campaigns/{id}/trust-center returning the HTML (add to app/routes).

ACCEPTANCE (hard):
- Generate against a real campaign DB (run campaign + retest on the demo/hardened pair first);
  page must contain the posture score, all engines that fired, and the verified-fix count.
- Assert NO credential patterns (sk-, ghp_, postgres://user:pw@) in the output — tests/test_trust.py.
- Full suite green: .venv/bin/python -m pytest tests/ -q.

RUNTIME: approved runtime only. Never shell out to kilocode. Return file paths when done.

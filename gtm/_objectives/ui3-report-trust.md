SURFACE 3 - CLIENT REPORT TEMPLATE + TRUST CENTER (the deliverables clients see)

Read first: gtm/_objectives/UI-MASTER-BRIEF.md, gtm/DESIGN-SYSTEM.md, brand/epimetheus-logo.png. Files: platform/app/report/html.py (build_html_report) and platform/app/trust/center.py (build_trust_center). Both emit self-contained HTML strings from real Finding data - keep the data plumbing and function signatures intact; restyle the OUTPUT.

GOAL
Make the client-facing assessment report and the public Trust Center look like a premium security firm's output - the artifact a founder forwards to their enterprise buyer. Print-friendly for the report (it may be exported to PDF); shareable/web for the Trust Center.

BUILD
- Both: dark-primary web view; the REPORT also needs a clean print/PDF stylesheet (@media print -> light background, high-contrast, page-break-safe, no clipped 3D). Red (#E8232A) only for critical severity + the verified-fix stamp. Silver structure, angular display headers, JetBrains Mono for evidence/receipts.
- Report sections (data already exists): cover with logo + client + posture score, executive summary, severity breakdown, per-engine findings (all 5 engines), critical deep-dives with evidence, and the fix-verification section showing the REAL retest receipt (reproduced -> fixed, verified:true). Chamfered severity badges, engineered tables.
- Trust Center: a public proof page - posture score, engines exercised, "fixes verified" count, last-tested date, all from real campaign data. A tasteful shareable header with the logo. No fabricated trust seals.

ANTI-SLOP: no emoji, no purple, no fake data/seals/logos. Every value from the passed-in Finding/campaign data. The verified-retest stamp must only show when the real receipt says verified:true. Embed logo from brand/epimetheus-logo.png (base64 inline so the HTML stays self-contained).

DELIVER: updated build_html_report and build_trust_center producing the new HTML; run the existing tests (test_report.py, test_trust.py) green + generate one sample of each against a live campaign DB and confirm no leaked secrets in output. Commit to feature branch feat/report-trust-ui. Do NOT use kilocode.
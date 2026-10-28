> **HISTORICAL / SUPERSEDED — not current product promises or approved outreach.** Preserve the dated plan, measurements and narrative below as context, not a successful current campaign attestation. Raw benchmark/evidence artifacts remain unchanged. The [current capability/publication contract](CURRENT-CAPABILITY-CONTRACT.md) overrides old engine-count, automatic-patch, complete-coverage, signed-proof, SaaS, isolation, retention and delivery claims. Degraded or incompletely verified runs cannot expose reports, Trust Centers, exports, clean-posture claims or verified-fix badges; pending review or a disclaimer is not permission to ship. Reverify evidence/authorization before reusing any outreach or disclosure draft.

# HUNTER — Live Result: parthbhatt.tech (2026-10-16)

## Verdict
**0 candidates, 0 confirmed — clean.** This is a truthful negative: both tools
executed (see Evidence), nothing matched the template set, and the assessment is
the same verdict the manual omnirush probe reached earlier.

## Run facts (reproducible)
- Command: `uv run python -m app.hunter_cli --url https://www.parthbhatt.tech --out-dir external-validation/results/hunter-portfolio`
- Engine state: **not degraded** (`degraded_reasons: []`) — this was not always
  true; the first two live attempts degraded (see regression log below)
- Phases completed: H0-Scope → H7-Report (all 8)
- Tools executed: httpx v1.12.0 (ProjectDiscovery, pinned), nuclei v3.11.1
  (14,036 templates installed; bounded high-signal tag set:
  cve,exposure,misconfig,default-login,takeover; interactsh disabled `-ni`;
  dos/intrusive excluded)
- Receipts: H0-Scope 1, H2-Active 1 (evidence-receipt ledger)
- Scope guard: https://www.parthbhatt.tech allowed; private/loopback denied

## What this means
- No CVE-triggering components, exposed files, misconfigs, default logins, or
  subdomain-takeover conditions were found on the live host.
- This matches the earlier manual assessment (0 exploitable; 1 defense-in-depth
  hardening item: CSP `unsafe-inline` — outside the template set, worth fixing,
  not exploitable).
- "0 confirmed" is the allowed, honest outcome for a clean target. It is NOT a
  guarantee of the entire application — it is the Hunter's scope-bounded verdict.

## Regression log (engine fixes the live run forced out)
1. httpx on PATH was not a ProjectDiscovery binary → pinned PD httpx v1.12.0 in
   `platform/bin/` (`2de9290`).
2. Nuclei 120s subprocess budget → 600s (`2de9290`).
3. Nuclei rate-limit inherited the scope policy's polite 1 rps → 600s budget
   exhausted with zero results on a live target → scanner rate decoupled to
   50 rps default (`6de0567`).
4. Summary JSON `url: None` → report now carries both `endpoint` and `url`.

## Artifacts
- `external-validation/results/hunter-portfolio/hunter-report.json`
- `external-validation/results/hunter-portfolio/hunter-summary.json`
- `external-validation/results/hunter-portfolio/run-log.txt`
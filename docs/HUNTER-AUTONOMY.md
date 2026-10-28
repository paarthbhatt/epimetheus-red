> **HISTORICAL / SUPERSEDED — not current product promises or approved outreach.** Preserve the dated plan, measurements and narrative below as context, not a successful current campaign attestation. Raw benchmark/evidence artifacts remain unchanged. The [current capability/publication contract](CURRENT-CAPABILITY-CONTRACT.md) overrides old engine-count, automatic-patch, complete-coverage, signed-proof, SaaS, isolation, retention and delivery claims. Degraded or incompletely verified runs cannot expose reports, Trust Centers, exports, clean-posture claims or verified-fix badges; pending review or a disclaimer is not permission to ship. Reverify evidence/authorization before reusing any outreach or disclosure draft.

> **Current boundary:** bounded registry/policy-controlled self-service only; historical default-on directives do not attest safe or complete autonomous execution. External isolation and a reviewed allowed-tool policy are required.

# Hunter — Full Autonomy Enablement (Parth directive, 2026-10-16)

Directive: "everything from the methodology enabled and executed fully
autonomous, and enable MCP servers to give more tools if needed on its own."

## What this changes
1. Default policy: `full_autonomy: true` — the Hunter runs ALL phases H0-H7
   without per-phase human approval, selecting vectors itself via the
   one-vector gate. Humans see the report; they do not babysit phases.
2. Default policy: `mcp_selfserve: true` — when a phase lacks a capability, the
   agent may launch an MCP server from the curated registry to gain tools.
   Registry servers are committed and reviewed (never fetched at runtime);
   every launch requires a receipt (server, tool, reason, duration).
3. Constraints that DO NOT relax (non-negotiable):
   - Scope guard: private/loopback always denied; receipts on every denial.
   - Iron Law: no evidence receipt -> no confirmed finding.
   - Two-Account Rule: authz findings require two principals.
   - No interactsh OOB, no dos/intrusive templates, secrets masked.
   - MCP servers: registry-only, tool allowlist per server, subprocess timeout,
     stdout cap. An unknown server is refused with a receipt.
4. Autonomy is bounded by the report, not by permission prompts: the Hunter
   decides HOW to test; the methodology + gates decide WHAT is allowed; the
   client decides WHERE (scope policy in the engagement).

## Status
- W5b (playbooks 4.1-4.8): DONE, committed 753adca, 509 tests green.
- W5a (passive/surface wiring + 4 adapters): running (omnirush seat queue).
- W5c (chains, PoC, verify bridge, MCP self-serve): dispatched.
- Full-autonomy defaults land with W5c's wiring; the policy knobs are
  `full_autonomy` and `mcp_selfserve` in the Hunter policy object.
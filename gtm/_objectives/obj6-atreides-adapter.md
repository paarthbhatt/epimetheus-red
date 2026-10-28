> **HISTORICAL / SUPERSEDED — not current product promises or approved outreach.** Preserve the dated plan, measurements and narrative below as context, not a successful current campaign attestation. Raw benchmark/evidence artifacts remain unchanged. The [current capability/publication contract](../../docs/CURRENT-CAPABILITY-CONTRACT.md) overrides old engine-count, automatic-patch, complete-coverage, signed-proof, SaaS, isolation, retention and delivery claims. Degraded or incompletely verified runs cannot expose reports, Trust Centers, exports, clean-posture claims or verified-fix badges; pending review or a disclaimer is not permission to ship. Reverify evidence/authorization before reusing any outreach or disclosure draft.

IMPLEMENTATION — ATREIDES ADAPTER (MCP authorization engine, 4th engine)
========================================================================
Wire the Atreides engine into the platform as an adapter, matching the
existing adapter contract, so the campaign runner can invoke it as a 4th
engine and the "5 engines" product claim becomes true.

CONTEXT & LAYOUT
- Platform root: /home/batman/company/intel/epimetheus-red/platform
- Engine source:  /home/batman/company/intel/epimetheus-red/engines/Atreides
- Study the EXISTING adapters before writing anything:
    app/adapters/entropy.py      (in-process Python engine, async .run/.campaign)
    app/adapters/leviathan.py    (in-process Python engine, backend dict/None)
    app/adapters/guardiant.py + guardiant_fallback.py (subprocess CLI + fallback)
- Unified schema is app/schema/models.py: Finding, Evidence, Severity, Engine,
  FindingStatus, SecurityNode. Engine enum ALREADY has an ATREIDES value —
  confirm and use it. If it is missing, add it.
- Runner is app/campaign/runner.py — you will add an atreides task branch
  mirroring how entropy/leviathan are appended to `tasks`/`engine_keys`.

REQUIREMENTS
1. Read the Atreides engine source and determine its real callable surface
   (what function/class runs an MCP authorization check and what it returns).
   Do NOT invent an API. If Atreides cannot run in-process, use the subprocess
   pattern from guardiant.py. If it genuinely cannot be invoked at all, STOP
   and report exactly why rather than faking it.
2. Create app/adapters/atreides.py exposing an async `campaign(target, ...)`
   (or `run(...)`) that returns list[Finding] with:
   - engine=Engine.ATREIDES
   - severity mapped from Atreides' own severity/verdict
   - affected populated with the MCP tool/permission/server it implicates
     (use "tool:", "permission:", "endpoint:" prefixes so graph extraction and
     the manifest linker can attach them — see how affected strings are keyed)
   - context carrying the native Atreides detail (authz decision, policy, scope)
   - at least one Evidence with a stable hash
3. Wire it into runner.py: append an atreides task when the target provides the
   inputs Atreides needs (e.g. an MCP server/config or tool list); otherwise add
   it to skipped_engines with a clear reason — mirror the existing gating.
4. Add tests/test_atreides.py: (a) adapter returns well-formed Finding objects
   against a small fixture, (b) runner includes atreides in by_engine OR in
   skipped_engines with a reason. Use monkeypatch to avoid slow/real network.

ACCEPTANCE (hard gates)
- `.venv/bin/python -m pytest tests/ -q` — ALL tests pass (currently 17).
- Adapter returns real Finding objects validated against the schema; no stubs
  that return [] unconditionally.
- Import-safe: a missing/unbuildable Atreides must degrade to a skipped_engines
  entry, never crash the campaign (match how guardiant/leviathan guard imports).

RUNTIME: you are on an approved runtime. Do NOT shell out to kilocode.
Report the adapter's real callable surface you discovered, findings shape, and
the final pytest count.
> **HISTORICAL / SUPERSEDED — not current product promises or approved outreach.** Preserve the dated plan, measurements and narrative below as context, not a successful current campaign attestation. Raw benchmark/evidence artifacts remain unchanged. The [current capability/publication contract](../../docs/CURRENT-CAPABILITY-CONTRACT.md) overrides old engine-count, automatic-patch, complete-coverage, signed-proof, SaaS, isolation, retention and delivery claims. Degraded or incompletely verified runs cannot expose reports, Trust Centers, exports, clean-posture claims or verified-fix badges; pending review or a disclaimer is not permission to ship. Reverify evidence/authorization before reusing any outreach or disclosure draft.

IMPLEMENTATION — AGENTYC ADAPTER (runtime replay engine, 5th engine)
====================================================================
Wire the Agentyc engine into the platform as an adapter, matching the existing
adapter contract, so the campaign runner can invoke it as the 5th engine and
the "5 engines" product claim becomes true end-to-end.

CONTEXT & LAYOUT
- Platform root: /home/batman/company/intel/epimetheus-red/platform
- Engine source:  /home/batman/company/intel/epimetheus-red/engines/Agentyc
- Study the EXISTING adapters before writing anything:
    app/adapters/entropy.py      (in-process Python engine, async)
    app/adapters/leviathan.py    (in-process Python engine, backend dict/None)
    app/adapters/guardiant.py + guardiant_fallback.py (subprocess CLI + fallback)
- Unified schema is app/schema/models.py: Finding, Evidence, Severity, Engine,
  FindingStatus, SecurityNode. Engine enum ALREADY has an AGENTYC value —
  confirm and use it. If missing, add it.
- Runner is app/campaign/runner.py — add an agentyc task branch mirroring how
  entropy/leviathan are appended to `tasks`/`engine_keys`.

WHAT AGENTYC DOES
Agentyc is a runtime replay / agent-trace engine: it replays or inspects an
agent's runtime behavior (tool calls, action traces) to find unsafe runtime
decisions (e.g. an agent invoking a dangerous tool, leaking data, taking an
unauthorized action). Read the source to confirm its actual capability and
callable surface — do NOT invent one.

REQUIREMENTS
1. Read the Agentyc engine source; determine the real function/class that runs
   a replay/analysis and what it returns. If it needs a trace/log input, define
   what the target must supply (e.g. target["trace"] or target["agent_log"]).
   If it cannot run in-process, use the guardiant.py subprocess pattern. If it
   genuinely cannot be invoked, STOP and report why — never fake results.
2. Create app/adapters/agentyc.py exposing async `campaign(target, ...)` (or
   `run(...)`) returning list[Finding] with:
   - engine=Engine.AGENTYC
   - severity mapped from Agentyc's own risk/verdict
   - affected populated with the tool/agent/endpoint it implicates, using
     "tool:", "agent:", "endpoint:" prefixes so graph + manifest linking attach
     them correctly
   - context carrying native detail (trace step, action, decision)
   - at least one Evidence with a stable hash and the offending trace step
3. Wire into runner.py: append an agentyc task when the target provides a trace/
   log; otherwise skipped_engines with a clear reason. Mirror existing gating.
4. Add tests/test_agentyc.py: (a) adapter returns well-formed Finding objects
   from a small fixture trace, (b) runner includes agentyc in by_engine OR
   skipped_engines with a reason. Monkeypatch away slow/real work.

ACCEPTANCE (hard gates)
- `.venv/bin/python -m pytest tests/ -q` — ALL tests pass.
- Adapter returns real Finding objects validated against the schema; no
  unconditional-empty stubs.
- Import-safe: missing/unbuildable Agentyc degrades to skipped_engines, never
  crashes the campaign (match guardiant/leviathan import guards).

RUNTIME: you are on an approved runtime. Do NOT shell out to kilocode.
Report the callable surface discovered, findings shape, and final pytest count.
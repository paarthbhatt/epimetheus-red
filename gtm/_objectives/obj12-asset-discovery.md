> **HISTORICAL / SUPERSEDED — not current product promises or approved outreach.** Preserve the dated plan, measurements and narrative below as context, not a successful current campaign attestation. Raw benchmark/evidence artifacts remain unchanged. The [current capability/publication contract](../../docs/CURRENT-CAPABILITY-CONTRACT.md) overrides old engine-count, automatic-patch, complete-coverage, signed-proof, SaaS, isolation, retention and delivery claims. Degraded or incompletely verified runs cannot expose reports, Trust Centers, exports, clean-posture claims or verified-fix badges; pending review or a disclaimer is not permission to ship. Reverify evidence/authorization before reusing any outreach or disclosure draft.

IMPLEMENTATION — ASSET & ATTACK-SURFACE DISCOVERY ("What do I have? What can it access?")
=========================================================================================
The first two questions in VISION.md ("What do I have?", "What can it access?") are not
built. Today the attack surface is supplied by a hand-written manifest (app/graph/manifest.py
DEMO_MANIFEST). Build an AUTOMATED discovery pass that infers the manifest from a target repo.

CONTEXT:
- Platform at /home/batman/company/intel/epimetheus-red/platform (run tests with .venv/bin/python).
- app/graph/manifest.py defines the manifest schema (models, policies, endpoints, tools,
  data, permissions) + ingest_manifest(). Read it first — match its exact shape.
- Demo target at ../demo-target/app.py (FastAPI: /chat, /account/{id}, /refund, /calculate;
  a SupportBot LLM; hardcoded key; refund tool). ../demo-target-hardened/app.py is the fixed twin.

BUILD app/discovery/scanner.py:
- discover_surface(repo_path: str) -> dict  returning a manifest dict that ingest_manifest()
  accepts unchanged. Infer, using stdlib ast + regex over the repo's Python (extendable later):
    * endpoints  — FastAPI/Flask route decorators (@app.get/post/..., path + method)
    * tools      — functions that look like agent tools (refund/lookup/exec-style; heuristic)
    * models     — LLM client usage / SYSTEM_PROMPT constants
    * data        — DB connection strings, in-memory stores (ACCOUNTS_DB etc.)
    * permissions — auth checks / Header(...) / missing-auth surfaces
    * policies    — system prompts, guardrail strings
- Return causal edges where inferable (endpoint->accesses->data, model->controls->tool).
- Wire into runner: when target has repo_path and NO explicit manifest, call discover_surface()
  instead of only falling back to DEMO_MANIFEST. Keep DEMO_MANIFEST as override.

ACCEPTANCE (hard):
- discover_surface('../demo-target') finds >=3 endpoints, the refund tool, the accounts data
  store, and the SYSTEM_PROMPT policy — assert in tests/test_discovery.py.
- A campaign against the demo target with NO manifest still yields a populated graph
  (nodes>1, edges>0) from discovery alone. Prove on live data, not fixtures.
- Full suite green: cd platform && .venv/bin/python -m pytest tests/ -q.

RUNTIME: approved runtime only. Never shell out to kilocode. Return file paths when done.

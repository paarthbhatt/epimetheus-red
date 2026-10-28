> **HISTORICAL / SUPERSEDED — not current product promises or approved outreach.** Preserve the dated plan, measurements and narrative below as context, not a successful current campaign attestation. Raw benchmark/evidence artifacts remain unchanged. The [current capability/publication contract](../../docs/CURRENT-CAPABILITY-CONTRACT.md) overrides old engine-count, automatic-patch, complete-coverage, signed-proof, SaaS, isolation, retention and delivery claims. Degraded or incompletely verified runs cannot expose reports, Trust Centers, exports, clean-posture claims or verified-fix badges; pending review or a disclaimer is not permission to ship. Reverify evidence/authorization before reusing any outreach or disclosure draft.

IMPLEMENTATION — POPULATE THE SECURITY GRAPH (complete obj2; this is the moat)
==============================================================================
The store (app/graph/store.py) already has nodes/edges tables, upsert_node,
upsert_edge, link_finding, get_neighbors, get_finding_chain — all tested and
working. The problem: NOTHING populates them from real findings. The live DB
has 23 findings but only 3 component nodes and ZERO edges. Make the graph real.

CONTEXT: Epimetheus Red platform at /home/batman/company/intel/epimetheus-red/
platform/. Campaign runner: app/campaign/runner.py (lines ~176-210 currently
create a component node + optional endpoint node per finding, then link). Each
Finding (app/schema/models.py) has: engine, severity, title, description,
affected (list of "component/endpoint/agent/tool/file:line" strings), evidence[]
(Evidence: kind, engine, hash, payload dict), context (dict: agent/model/
prompt/tool/policy/deployment), status. SecurityNode.kind is one of:
component, agent, tool, endpoint, permission, policy, data, integration, model.

BUILD (in app/graph/ a new extractor module, e.g. app/graph/populate.py):
1. extract_nodes(finding) -> list[SecurityNode]: parse finding.context and
   finding.affected into typed nodes. Rules:
   - context["agent"] / context.get("model") -> "model" node (label = model id)
   - context["tool"] -> "tool" node; context["prompt"] -> a "policy" node
   - context["deployment"]/["endpoint"] -> "endpoint" node
   - any affected string matching "tool:", "agent:", "endpoint:" prefixes, or
     URL/route paths -> matching kind; file:line strings -> "component"
   - if context mentions a permission/policy -> "permission" node
   - dedupe by a stable node_id (e.g. f"node-{kind}-{slug(label)}"); reuse
     existing nodes, never create duplicate labels.
2. extract_edges(nodes, finding) -> list[Edge]: connect them in causal order.
   Derive relation from the finding.engine + description:
   - prompt/policy node -> tool node = "invokes"; tool -> endpoint = "calls"
   - endpoint -> data (if a data/permission node exists) = "accesses";
     component -> tool = "executes"; model -> tool = "controls"
   - default relation "connects". Order so get_finding_chain returns a real
     attack path (root component -> ... -> affected endpoint/data).
3. persist(component, findings): the runner's existing component node becomes
   the root; for each finding call extract_nodes + extract_edges, upsert all,
   then chain each dynamic node to the component root with an edge, and
   link_finding each node to the finding.
4. Wire it into runner.py: replace the current thin node-creation block with
   populate.persist(...). Keep the existing component-node behavior intact.
5. tests/test_populate.py — feed 2 real-shaped Findings (one prompt-injection
   finding with context {agent, tool, prompt, endpoint}, one code finding with
   affected ["endpoint:/account/1", "data:users"]) and assert:
   - node kinds extracted include tool AND endpoint AND model AND policy
   - edges > 0 and the chain (get_finding_chain) orders root before leaf
   - no duplicate node labels after a second call.

RUN: cd platform && .venv/bin/python -m pytest tests/ -q  (all tests incl.
existing must pass). Then run a real campaign
(.venv/bin/python -c "import asyncio; from app.campaign.runner import run_campaign;
asyncio.run(run_campaign({'target':'/home/batman/company/intel/epimetheus-red/demo-target'}))")
and REPORT the resulting node-kind counts and edge count from the DB — the
DO NOT wrap up until edge count > 0 on real data.

Return ≤150-word summary + node-kind counts + edge count + test result.
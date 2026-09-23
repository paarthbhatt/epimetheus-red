IMPLEMENTATION — SECURITY GRAPH (the moat)
==========================================
Extend the findings store from a flat list into a connected security graph
(finding -> component -> attack path -> evidence).

CONTEXT: Epimetheus Red platform at /home/batman/company/intel/epimetheus-red/
platform/. Existing store: app/graph/store.py (sqlite, tables for findings +
nodes). Schema: app/schema/models.py has Finding (with evidence[]) and a
SecurityNode type already defined — reuse it. Run the app from platform/ using
platform/.venv.

BUILD:
1. A node/edge model + persistence in app/graph/store.py (new tables or extend
   existing): Node (id, kind in {component,agent,tool,endpoint,permission,
   policy,data,integration,model}, label, meta). Edge (src, dst, relation,
   meta). Methods: upsert_node, upsert_edge, link_finding(node_id, finding_id),
   get_neighbors(node_id), get_finding_chain(finding_id) -> ordered nodes from
   root component to the affected endpoint/data.
2. A graph view endpoint: GET /graph (nodes+edges JSON) and GET /findings/
   {id}/chain (the attack path for one finding). In app/routes/findings.py.
3. tests/test_graph.py — seed 3 nodes + 2 edges + 1 finding, assert neighbors,
   chain order, and that the finding links to the right nodes.
4. Do NOT break existing findings endpoints (run existing tests too).

Run `python -m pytest tests/ -q` from platform/. Return ≤150-word summary +
files + test result.
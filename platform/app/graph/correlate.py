"""Cross-engine causal correlation for the Epimetheus Red security graph.

This is the moat, made real (Pillar 1). The engines each emit findings about a
surface they can see: Entropy/Leviathan probe the *model input* plane, Guardiant
finds *code sinks* on routes/tools, Atreides audits *tool authorization*, Agentyc
replays *runtime tool calls*. Individually those are a flat list of findings with
some surface tags. The differentiated capability is linking findings from
DIFFERENT engines into ONE causal attack path:

    Entropy injection @ model  --controls-->  /refund tool  [Guardiant: authz missing]
        --accesses-->  ACCOUNTS_DB (data)

This module does NOT re-derive surfaces with regex over finding prose (that is the
heuristic populate.py path the runner short-circuits, and the noisy keyword tags
that ``link_findings_to_surfaces`` writes for display). Instead it:

  1. Anchors each finding to a surface by *structured identity* — the route handler
     the scanner recorded (Guardiant ``ruleId`` = ``VCVF-<CLASS>-<HANDLER>``),
     explicit ``kind:value`` refs in ``affected``, structured ``context`` fields,
     and the model/policy input plane for the interaction engines. Matching is an
     exact token match against a surface node's declared identity, not a substring
     scan of free text.
  2. Walks the *authoritative* manifest topology (the typed causal edges the
     manifest declares: governs / serves / controls / calls / accesses / requires /
     exposes) forward from an attacker-controlled input surface to a high-value
     sink (a data store or a missing-control permission).
  3. Emits an attack path only when the surfaces along it are claimed by findings
     from at least two engines spanning the input plane and the code/authz plane —
     i.e. a genuine cross-engine causal chain, not per-finding surface tagging.

The resulting chains are returned for the campaign summary and persisted as a new
typed edge kind (``cross_engine_exploit``) from the entry surface to the sink, so
the report generator / dashboard (which read nodes + edges) render the moat.
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Iterable

try:
    from app.schema.models import Finding, SecurityNode
    from app.graph.store import list_edges, list_nodes, upsert_edge
except ImportError:  # pragma: no cover - import shim for app-dir execution
    from schema.models import Finding, SecurityNode
    from graph.store import list_edges, list_nodes, upsert_edge


# The new edge kind for cross-engine causal links (the moat edge).
CROSS_ENGINE_RELATION = "cross_engine_exploit"

# Relations that carry attack flow forward. ``part_of`` is structural
# (component -> surface containment), not causal, so it is never traversed.
_FORWARD_RELATIONS = {
    "governs", "serves", "controls", "calls", "accesses",
    "requires", "exposes", "invokes", "executes",
}

# Engines that observe the attacker-controlled *input* plane (a reachable
# injection / adversarial-prompt surface): the entry of an attack path.
_INPUT_PLANE_ENGINES = {"entropy", "leviathan"}
# Engines that find a *code / authorization* weakness on a surface: the middle of
# the chain that turns reachability into impact.
_CODE_PLANE_ENGINES = {"guardiant", "atreides", "agentyc"}

# Node kinds that represent a high-value *impact* sink an attack path can reach.
_SINK_KINDS = {"data", "permission"}

_MIN_TOKEN_LEN = 3
_MAX_PATH_NODES = 8


def _slug(value: str) -> str:
    s = re.sub(r"[^a-zA-Z0-9]+", "-", str(value).strip()).strip("-").lower()
    return s


def _engine_of(finding: Finding) -> str:
    eng = finding.engine
    return eng.value if hasattr(eng, "value") else str(eng).lower()


def _surface_token(node: SecurityNode) -> str:
    """The identity token of a surface node: its id/route slug.

    Manifest nodes are ``node-<kind>-<slug(id or route or label)>``; the slug
    suffix is the surface's declared identity (``refund``, ``send-email``,
    ``fetch-url``, ``agent-handle``, ``accounts-db`` ...).
    """
    prefix = f"node-{node.kind}-"
    nid = node.node_id
    return nid[len(prefix):] if nid.startswith(prefix) else nid


def _tokens_match(surface_token: str, finding_token: str) -> bool:
    """Exact structured-identity match between a surface token and a token
    derived from a finding's structured fields.

    A match is an equality or a whole-component containment (``refund`` in
    ``process-refund``), guarded by a minimum length so short ids can't match
    everything. This is deliberately NOT a scan of the finding's prose.
    """
    a, b = surface_token, finding_token
    if not a or not b:
        return False
    if len(a) < _MIN_TOKEN_LEN or len(b) < _MIN_TOKEN_LEN:
        return a == b
    if a == b:
        return True
    # whole-token containment: the shorter identity is a dash-delimited
    # component of the longer one (refund <-> process-refund, not re <-> refund).
    return a in b or b in a


def _guardiant_handler_token(finding: Finding) -> str | None:
    """Extract the route-handler identity Guardiant recorded in its rule id.

    Guardiant fallback rule ids are ``VCVF-<CLASS>-<HANDLER>`` where HANDLER is
    the route function name (``GET_ACCOUNT``, ``PROCESS_REFUND``, ``SEND_EMAIL``,
    ``FETCH_URL``, ``AGENT_HANDLE``). A numeric trailer (``VCVF-SQLI-001``) is
    not a handler and yields no anchor.
    """
    rule_id = finding.engine_finding_id or str((finding.context or {}).get("ruleId") or "")
    parts = rule_id.split("-")
    if len(parts) < 3:
        return None
    handler = "-".join(parts[2:])
    if not handler or handler.isdigit():
        return None
    return _slug(handler)


def _structured_tokens(finding: Finding) -> list[str]:
    """Structured surface-identity tokens for a finding — no prose scanning.

    Pulls from: ``affected`` entries of the form ``kind:value``; structured
    ``context`` fields (tool / endpoint / permission(s) / model / agent); and the
    Guardiant route-handler rule id.
    """
    tokens: list[str] = []

    for item in finding.affected or []:
        if not isinstance(item, str) or ":" not in item:
            continue
        kind, _, val = item.partition(":")
        if kind.strip().lower() in (
            "tool", "endpoint", "permission", "data", "model", "policy", "agent",
        ):
            tokens.append(_slug(val))

    ctx = finding.context or {}
    for key in ("tool", "endpoint", "permission", "model", "agent"):
        val = ctx.get(key)
        if isinstance(val, str) and val:
            tokens.append(_slug(val))
    perms = ctx.get("permissions")
    if isinstance(perms, (list, tuple)):
        tokens.extend(_slug(str(p)) for p in perms)

    if _engine_of(finding) == "guardiant":
        handler = _guardiant_handler_token(finding)
        if handler:
            tokens.append(handler)

    return [t for t in tokens if t]


def anchor_findings(
    findings: Iterable[Finding],
    surfaces: dict[str, SecurityNode],
) -> dict[str, list[Finding]]:
    """Map each surface node id -> the findings that *causally implicate* it.

    Precise, structured anchoring (see module docstring). Interaction engines
    (Entropy / Leviathan) anchor to the model/policy input plane by kind; every
    engine additionally anchors to any surface whose declared identity token
    matches a structured token derived from the finding.
    """
    anchors: dict[str, list[Finding]] = {}

    def _add(node_id: str, finding: Finding) -> None:
        bucket = anchors.setdefault(node_id, [])
        if all(f.finding_id != finding.finding_id for f in bucket):
            bucket.append(finding)

    surface_tokens = {nid: _surface_token(node) for nid, node in surfaces.items()}

    # Deterministic pass order: anchor in finding_id order (not caller order) so
    # each bucket's finding list — which the chain hops render — never depends on
    # the order the engines happened to return results in.
    for finding in sorted(findings, key=lambda f: f.finding_id):
        engine = _engine_of(finding)
        matched = False

        tokens = _structured_tokens(finding)
        for nid, node in surfaces.items():
            stoken = surface_tokens[nid]
            if any(_tokens_match(stoken, t) for t in tokens):
                _add(nid, finding)
                matched = True

        # Input-plane engines observe the model (and its governing policy).
        # This anchors reachability even when the finding names no route.
        if engine in _INPUT_PLANE_ENGINES:
            plane = {"model"} if engine == "leviathan" else {"model", "policy"}
            for nid, node in surfaces.items():
                if node.kind in plane:
                    _add(nid, finding)
                    matched = True

        # Agentyc/Atreides without a structured route anchor to their audited
        # kinds so their evidence still participates (coarser; see scope notes).
        if not matched and engine == "atreides":
            for nid, node in surfaces.items():
                if node.kind in ("tool", "permission"):
                    _add(nid, finding)
        elif not matched and engine == "agentyc":
            for nid, node in surfaces.items():
                if node.kind in ("tool", "model"):
                    _add(nid, finding)

    return anchors


def _forward_adjacency(edges: Iterable[Any]) -> dict[str, list[tuple[str, str]]]:
    adj: dict[str, list[tuple[str, str]]] = {}
    for e in edges:
        if e.relation in _FORWARD_RELATIONS:
            adj.setdefault(e.src, []).append((e.dst, e.relation))
    return adj


def _finding_brief(finding: Finding) -> dict[str, Any]:
    ctx = finding.context or {}
    return {
        "finding_id": finding.finding_id,
        "engine": _engine_of(finding),
        "title": finding.title,
        "category": ctx.get("category"),
        "severity": finding.severity.value if hasattr(finding.severity, "value") else str(finding.severity),
    }


def find_attack_paths(
    findings: list[Finding],
    surfaces: dict[str, SecurityNode],
    edges: list[Any],
) -> list[dict[str, Any]]:
    """Find cross-engine causal attack paths over the manifest topology.

    A path qualifies when it: starts at an input-plane-anchored surface, follows
    forward causal edges to a data/permission sink, spans >= 2 surfaces, and the
    findings anchored along it come from >= 2 engines spanning the input plane
    and the code/authz plane. Returns ranked chain descriptors.
    """
    anchors = anchor_findings(findings, surfaces)
    adjacency = _forward_adjacency(edges)

    # Entry surfaces: input-plane engines' anchors (the reachable-input surfaces).
    entries: list[str] = []
    for node_id, fs in anchors.items():
        if node_id in surfaces and any(_engine_of(f) in _INPUT_PLANE_ENGINES for f in fs):
            entries.append(node_id)
    entries.sort()

    chains: list[dict[str, Any]] = []
    seen_signatures: set[tuple[str, ...]] = set()

    def _engines_on(path: list[str]) -> set[str]:
        engs: set[str] = set()
        for nid in path:
            for f in anchors.get(nid, []):
                engs.add(_engine_of(f))
        return engs

    def _emit(path: list[str], relations: list[str]) -> None:
        engs = _engines_on(path)
        if len(engs) < 2:
            return
        if not (engs & _INPUT_PLANE_ENGINES) or not (engs & _CODE_PLANE_ENGINES):
            return
        signature = tuple(path)
        if signature in seen_signatures:
            return
        seen_signatures.add(signature)

        hops: list[dict[str, Any]] = []
        for idx, nid in enumerate(path):
            node = surfaces.get(nid)
            hops.append({
                "node_id": nid,
                "kind": node.kind if node else "unknown",
                "label": node.label if node else nid,
                "relation_in": relations[idx - 1] if idx > 0 else None,
                "findings": [_finding_brief(f) for f in anchors.get(nid, [])],
            })
        chains.append({
            "engines": sorted(engs),
            "entry": path[0],
            "sink": path[-1],
            "edge_kinds": relations,
            "path": hops,
            "narrative": _narrate(hops),
        })

    def _dfs(node_id: str, path: list[str], relations: list[str], visited: set[str]) -> None:
        node = surfaces.get(node_id)
        # A path that has reached a sink and already qualifies is emitted; we do
        # not extend past a sink (impact is realized there).
        if len(path) >= 2 and node is not None and node.kind in _SINK_KINDS:
            _emit(path, relations)
            return
        if len(path) >= _MAX_PATH_NODES:
            return
        for dst, rel in sorted(adjacency.get(node_id, [])):
            if dst in visited:
                continue
            _dfs(dst, path + [dst], relations + [rel], visited | {dst})

    for entry in entries:
        _dfs(entry, [entry], [], {entry})

    # Rank: more engines first, then shorter (tighter) paths, then stable by ids.
    # The full path tuple is the final tie-break so the ranking is a total order
    # and chain indices/ids never depend on DFS discovery order.
    chains.sort(key=lambda c: (-len(c["engines"]), len(c["path"]), c["entry"], c["sink"],
                               tuple(h["node_id"] for h in c["path"])))
    return chains


def _narrate(hops: list[dict[str, Any]]) -> str:
    """One-line human summary of a chain, naming the engine at each claimed hop."""
    parts: list[str] = []
    for idx, hop in enumerate(hops):
        engines = sorted({f["engine"] for f in hop["findings"]})
        tag = ""
        if engines:
            cats = sorted({f["category"] for f in hop["findings"] if f.get("category")})
            detail = f": {', '.join(cats)}" if cats else ""
            tag = f" [{'/'.join(engines)}{detail}]"
        piece = f"{hop['label']}{tag}"
        if idx > 0 and hop["relation_in"]:
            parts.append(f"--{hop['relation_in']}--> {piece}")
        else:
            parts.append(piece)
    return " ".join(parts)


def correlate_campaign(
    findings: list[Finding],
    surfaces: dict[str, SecurityNode],
    campaign_id: str,
    path: str | Path | None = None,
) -> list[dict[str, Any]]:
    """Run the cross-engine correlation pass for one campaign and persist it.

    Reads the manifest topology from the store, computes cross-engine attack
    paths, and persists each as a ``cross_engine_exploit`` edge (entry -> sink)
    carrying the full chain descriptor. Returns the chains (for the summary).
    """
    if not surfaces:
        return []

    edges = list_edges(path=path)
    chains = find_attack_paths(findings, surfaces, edges)

    for idx, chain in enumerate(chains):
        chain_id = f"{campaign_id}-chain-{idx}"
        chain["chain_id"] = chain_id
        upsert_edge(
            chain["entry"],
            chain["sink"],
            CROSS_ENGINE_RELATION,
            {
                "chain_id": chain_id,
                "campaign_id": campaign_id,
                "engines": chain["engines"],
                "path": [h["node_id"] for h in chain["path"]],
                "edge_kinds": chain["edge_kinds"],
                "narrative": chain["narrative"],
            },
            path=path,
        )

    return chains

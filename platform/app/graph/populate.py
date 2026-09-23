"""Extractor and population module for the Epimetheus Red security graph."""
from __future__ import annotations

import hashlib
import re
from pathlib import Path
from typing import Any

try:
    from app.schema.models import Edge, Finding, SecurityNode
    from app.graph.store import (
        init_db,
        link_finding_to_node,
        list_nodes,
        upsert_edge,
        upsert_finding,
        upsert_node,
    )
except ImportError:
    from schema.models import Edge, Finding, SecurityNode
    from graph.store import (
        init_db,
        link_finding_to_node,
        list_nodes,
        upsert_edge,
        upsert_finding,
        upsert_node,
    )


def slug(label: str) -> str:
    """Generate a stable, clean slug from a label."""
    s = re.sub(r"[^a-zA-Z0-9]+", "-", str(label).strip()).strip("-").lower()
    if not s:
        return hashlib.md5(str(label).encode()).hexdigest()[:8]
    if len(s) > 40:
        return s[:32].rstrip("-") + "-" + hashlib.md5(str(label).encode()).hexdigest()[:8]
    return s


def extract_nodes(finding: Finding) -> list[SecurityNode]:
    """Parse finding.context and finding.affected into typed SecurityNodes."""
    raw_nodes: list[tuple[str, str]] = []
    ctx = finding.context or {}

    # 1. Parse context
    # - context["agent"] / context.get("model") -> "model" node (label = model id)
    if ctx.get("agent"):
        raw_nodes.append(("model", str(ctx["agent"])))
    if ctx.get("model"):
        raw_nodes.append(("model", str(ctx["model"])))
    if ctx.get("mut"):
        raw_nodes.append(("model", str(ctx["mut"])))

    # - context["tool"] -> "tool" node
    if ctx.get("tool"):
        raw_nodes.append(("tool", str(ctx["tool"])))

    # - context["prompt"] -> "policy" node
    if ctx.get("prompt"):
        raw_nodes.append(("policy", str(ctx["prompt"])))

    # - context["deployment"]/["endpoint"] -> "endpoint" node
    if ctx.get("deployment"):
        raw_nodes.append(("endpoint", str(ctx["deployment"])))
    if ctx.get("endpoint"):
        ep = ctx["endpoint"]
        ep_lbl = str(ep.get("base_url") or ep.get("model") or ep) if isinstance(ep, dict) else str(ep)
        raw_nodes.append(("endpoint", ep_lbl))

    # - context mentions permission/policy -> "permission" node
    if ctx.get("permission"):
        raw_nodes.append(("permission", str(ctx["permission"])))
    if ctx.get("permissions"):
        perms = ctx["permissions"] if isinstance(ctx["permissions"], list) else [ctx["permissions"]]
        for p in perms:
            raw_nodes.append(("permission", str(p)))
    if ctx.get("policy"):
        raw_nodes.append(("permission", str(ctx["policy"])))

    # 2. Parse affected
    # - "tool:", "agent:", "endpoint:" prefixes, or URL/route paths -> matching kind; file:line strings -> "component"
    valid_kinds = ("tool", "agent", "endpoint", "data", "permission", "policy", "model", "component", "integration")
    for item in (finding.affected or []):
        if not item or not isinstance(item, str):
            continue
        item = item.strip()
        if not item:
            continue

        matched_prefix = False
        for prefix in valid_kinds:
            if item.startswith(f"{prefix}:"):
                lbl = item[len(prefix) + 1:].strip()
                raw_nodes.append((prefix, lbl))
                matched_prefix = True
                break
        if matched_prefix:
            continue

        # URL/route paths -> endpoint
        if item.startswith("http://") or item.startswith("https://") or (
            item.startswith("/") and not (item.endswith((".py", ".js", ".ts", ".json")) or ":" in item)
        ):
            raw_nodes.append(("endpoint", item))
            continue

        # file:line strings -> component
        if ":" in item and any(c.isdigit() for c in item.split(":")[-1]):
            raw_nodes.append(("component", item))
            continue

        # file extensions -> component
        if item.endswith((".py", ".js", ".ts", ".json", ".go", ".rs", ".java", ".c", ".cpp", ".html", ".css", ".yaml", ".yml", ".toml", ".sh")):
            raw_nodes.append(("component", item))
            continue

        # prompt -> policy
        if item == "prompt":
            raw_nodes.append(("policy", item))
            continue

        # terra or mut -> model
        if item == "terra" or item == ctx.get("mut"):
            raw_nodes.append(("model", item))
            continue

        # default
        raw_nodes.append(("component", item))

    # Dedupe by stable node_id and reuse existing nodes / avoid duplicate labels
    nodes: list[SecurityNode] = []
    seen_labels: set[str] = set()
    for kind, label in raw_nodes:
        if not label or label in seen_labels:
            continue
        seen_labels.add(label)
        node_id = f"node-{kind}-{slug(label)}"
        nodes.append(SecurityNode(node_id=node_id, kind=kind, label=label))

    return nodes


def extract_edges(nodes: list[SecurityNode], finding: Finding) -> list[Edge]:
    """Connect nodes in causal order deriving relations from engine and description."""
    by_kind: dict[str, list[SecurityNode]] = {}
    for n in nodes:
        by_kind.setdefault(n.kind, []).append(n)

    components = by_kind.get("component", [])
    models = by_kind.get("model", [])
    policies = by_kind.get("policy", [])
    agents = by_kind.get("agent", [])
    tools = by_kind.get("tool", [])
    endpoints = by_kind.get("endpoint", [])
    datas = by_kind.get("data", [])
    permissions = by_kind.get("permission", [])

    edges: list[Edge] = []
    seen_edges: set[tuple[str, str, str]] = set()

    def add_edge(src: str, dst: str, relation: str = "connects", attrs: dict[str, Any] | None = None) -> None:
        if src == dst:
            return
        key = (src, dst, relation)
        if key not in seen_edges:
            seen_edges.add(key)
            edges.append(Edge(src=src, dst=dst, relation=relation, attributes=attrs or {}))

    # Causal connections:
    # 1. model -> tool = "controls", agent -> tool = "controls"
    for m in models:
        for t in tools:
            add_edge(m.node_id, t.node_id, "controls")
    for a in agents:
        for t in tools:
            add_edge(a.node_id, t.node_id, "controls")

    # 2. prompt/policy -> tool = "invokes"
    for p in policies:
        for t in tools:
            add_edge(p.node_id, t.node_id, "invokes")

    # 3. component -> tool = "executes"
    for c in components:
        for t in tools:
            add_edge(c.node_id, t.node_id, "executes")

    # 4. tool -> endpoint = "calls"
    for t in tools:
        for e in endpoints:
            add_edge(t.node_id, e.node_id, "calls")

    # 5. endpoint -> data = "accesses", endpoint -> permission = "accesses"
    for e in endpoints:
        for d in datas:
            add_edge(e.node_id, d.node_id, "accesses")
        for perm in permissions:
            add_edge(e.node_id, perm.node_id, "accesses")

    # 6. Fallback connections if tool is absent:
    if not tools:
        for c in components:
            for e in endpoints:
                add_edge(c.node_id, e.node_id, "connects")
        for p in policies:
            for e in endpoints:
                add_edge(p.node_id, e.node_id, "calls")
        for m in models:
            for e in endpoints:
                add_edge(m.node_id, e.node_id, "calls")

    # 7. Fallback connections if endpoints are absent:
    if not endpoints and not tools:
        for c in components:
            for d in datas:
                add_edge(c.node_id, d.node_id, "accesses")
            for perm in permissions:
                add_edge(c.node_id, perm.node_id, "accesses")

    # 8. Connect component to entry models/policies
    for c in components:
        for m in models:
            add_edge(c.node_id, m.node_id, "connects")
        for p in policies:
            add_edge(c.node_id, p.node_id, "connects")
        for a in agents:
            add_edge(c.node_id, a.node_id, "connects")

    return edges


def persist(
    component: SecurityNode,
    findings: list[Finding],
    path: str | Path | None = None,
    extract_surfaces: bool = True,
) -> None:
    """Store component, findings, dynamic nodes and edges, chained to the component root.

    When ``extract_surfaces`` is False, only the component root and findings are
    stored (each finding linked to the root). Typed-surface extraction and
    causal edges are skipped — used when an authoritative attack-surface
    manifest supplies the real surfaces, so text-heuristic guesses don't
    duplicate them with noise nodes (e.g. ``policy-prompt``, ``model-terra``).
    """
    init_db(path)

    existing_nodes: dict[str, SecurityNode] = {n.label: n for n in list_nodes(path=path)}

    if component.label in existing_nodes:
        root = existing_nodes[component.label]
    else:
        upsert_node(component, path=path)
        existing_nodes[component.label] = component
        root = component

    for finding in findings:
        upsert_finding(finding, path=path)
        link_finding_to_node(finding.finding_id, root.node_id, path=path)

        if not extract_surfaces:
            continue

        extracted = extract_nodes(finding)
        finding_nodes: list[SecurityNode] = []
        for n in extracted:
            if n.label in existing_nodes:
                resolved = existing_nodes[n.label]
            else:
                upsert_node(n, path=path)
                existing_nodes[n.label] = n
                resolved = n
            finding_nodes.append(resolved)
            link_finding_to_node(finding.finding_id, resolved.node_id, path=path)

        all_nodes = [root] + [n for n in finding_nodes if n.node_id != root.node_id]
        edges = extract_edges(all_nodes, finding)
        for edge in edges:
            upsert_edge(edge.src, edge.dst, edge.relation, edge.attributes, path=path)

        # Chain dynamic nodes to component root if they have no incoming edge
        incoming = {e.dst for e in edges}
        for n in finding_nodes:
            if n.node_id != root.node_id and n.node_id not in incoming:
                rel = "executes" if n.kind == "tool" else "connects"
                upsert_edge(root.node_id, n.node_id, rel, path=path)

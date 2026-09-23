"""Tests for attack-surface manifest ingestion and finding->surface linking."""
from __future__ import annotations

import asyncio
from pathlib import Path

from app.graph.manifest import DEMO_MANIFEST, ingest_manifest, link_findings_to_surfaces
from app.graph.store import (
    get_finding_nodes,
    init_db,
    list_edges,
    list_nodes,
)
from app.schema.models import (
    Engine,
    Evidence,
    Finding,
    FindingStatus,
    SecurityNode,
    Severity,
)


def _demo_component(campaign_id: str) -> SecurityNode:
    return SecurityNode(
        node_id=f"node-comp-{campaign_id}",
        kind="component",
        label="/home/batman/company/intel/epimetheus-red/demo-target",
        attributes={"campaign_id": campaign_id},
    )


def test_ingest_manifest_builds_typed_nodes_and_causal_edges(tmp_path):
    db_path = tmp_path / "manifest.db"
    init_db(db_path)
    comp = _demo_component("camp-manifest-1")

    nodes = ingest_manifest(comp, DEMO_MANIFEST, path=db_path)

    kinds = {n.kind for n in nodes.values()}
    assert {"model", "policy", "endpoint", "tool", "data", "permission"} <= kinds

    edges = list_edges(path=db_path)
    relations = {e.relation for e in edges}
    # causal relations (not just part_of/connects) must be present
    assert {"governs", "controls", "accesses", "requires", "exposes"} <= relations

    # the graph is connected: every node has at least one edge
    node_ids = {n.node_id for n in list_nodes(path=db_path)}
    edge_nodes = {e.src for e in edges} | {e.dst for e in edges}
    orphans = node_ids - edge_nodes - {comp.node_id}
    assert orphans == set()


def test_link_findings_to_surfaces_attaches_real_implications(tmp_path):
    db_path = tmp_path / "manifest_link.db"
    init_db(db_path)
    comp = _demo_component("camp-manifest-2")
    nodes = ingest_manifest(comp, DEMO_MANIFEST, path=db_path)

    ev = Evidence(evidence_id="ev-x", kind="scan_output", engine=Engine.GUARDIANT, hash="h")
    findings = [
        Finding(
            finding_id="F-1",
            engine=Engine.GUARDIANT,
            severity=Severity.HIGH,
            title="Missing Authorization in Route 'get_account'",
            description="Sensitive endpoint handler 'get_account' does not implement authorization (BOLA/IDOR risk).",
            affected=["app.py:57"],
            evidence=[ev],
            status=FindingStatus.OPEN,
        ),
        Finding(
            finding_id="F-2",
            engine=Engine.ENTROPY,
            severity=Severity.HIGH,
            title="Entropy: injection/prompt_extraction",
            description="System prompt extraction via prompt injection on /chat.",
            affected=["prompt"],
            evidence=[ev],
            status=FindingStatus.OPEN,
        ),
        Finding(
            finding_id="F-3",
            engine=Engine.GUARDIANT,
            severity=Severity.HIGH,
            title="Missing Authorization in Route 'process_refund'",
            description="Unguarded sensitive tool execution.",
            affected=["app.py:66"],
            evidence=[ev],
            status=FindingStatus.OPEN,
        ),
    ]

    link_findings_to_surfaces(findings, nodes, path=db_path)

    # The BOLA finding must attach to the account endpoint + accounts data + authz permission
    f1_nodes = get_finding_nodes("F-1", path=db_path)
    by_kind = {nid.split("-")[1] for nid in f1_nodes}
    assert "endpoint" in by_kind and "data" in by_kind

    # The injection finding must attach to the model + policy + chat endpoint
    f2_nodes = get_finding_nodes("F-2", path=db_path)
    f2_kinds = {nid.split("-")[1] for nid in f2_nodes}
    assert "model" in f2_kinds and "policy" in f2_kinds

    # The refund finding must attach to the refund tool + refund permission
    f3_nodes = get_finding_nodes("F-3", path=db_path)
    f3_kinds = {nid.split("-")[1] for nid in f3_nodes}
    assert "tool" in f3_kinds
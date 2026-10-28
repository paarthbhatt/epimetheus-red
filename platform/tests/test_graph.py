"""Tests for the connected security graph: nodes, edges, and finding chains."""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.graph.store import (
    get_finding,
    get_finding_chain,
    get_neighbors,
    init_db,
    link_finding,
    link_finding_to_node,
    list_edges,
    list_nodes,
    upsert_edge,
    upsert_finding,
    upsert_node,
)
from app.main import app
from app.schema.models import Engine, Finding, SecurityNode, Severity


def _node(node_id: str, kind: str, label: str) -> SecurityNode:
    return SecurityNode(node_id=node_id, kind=kind, label=label)


@pytest.fixture
def seeded_db(tmp_path):
    """Seed 3 nodes + 2 edges + 1 finding, linked to all three nodes."""
    db_path = tmp_path / "graph_test.db"
    init_db(db_path)

    for node in [
        _node("node-comp", "component", "web-app"),
        _node("node-ep", "endpoint", "/api/login"),
        _node("node-data", "data", "users.db"),
    ]:
        upsert_node(node, path=db_path)

    upsert_edge("node-comp", "node-ep", "serves", attributes={"via": "ingress"}, path=db_path)
    upsert_edge("node-ep", "node-data", "reads", path=db_path)

    finding = Finding(
        finding_id="finding-graph-1",
        engine=Engine.GUARDIANT,
        severity=Severity.HIGH,
        title="SQL injection on login",
        description="Parameterized queries not used on /api/login.",
        affected=["/api/login", "users.db"],
    )
    upsert_finding(finding, path=db_path)
    link_finding("node-comp", finding.finding_id, path=db_path)
    link_finding("node-ep", finding.finding_id, path=db_path)
    link_finding("node-data", finding.finding_id, path=db_path)

    return db_path, finding


def test_edges_and_nodes_stored(seeded_db):
    db_path, _ = seeded_db
    edges = list_edges(path=db_path)
    assert len(edges) == 2
    assert edges[0].src == "node-comp"
    assert edges[0].dst == "node-ep"
    assert edges[0].relation == "serves"
    assert edges[0].attributes == {"via": "ingress"}
    assert {e.dst for e in edges} == {"node-ep", "node-data"}
    assert {n.node_id for n in list_nodes(path=db_path)} == {"node-comp", "node-ep", "node-data"}


def test_neighbors(seeded_db):
    db_path, _ = seeded_db
    comp_neighbors = get_neighbors("node-comp", path=db_path)
    assert [n.node_id for n in comp_neighbors] == ["node-ep"]
    assert comp_neighbors[0].kind == "endpoint"

    ep_neighbors = get_neighbors("node-ep", path=db_path)
    assert {n.node_id for n in ep_neighbors} == {"node-comp", "node-data"}

    data_neighbors = get_neighbors("node-data", path=db_path)
    assert [n.node_id for n in data_neighbors] == ["node-ep"]


def test_finding_chain_order(seeded_db):
    db_path, finding = seeded_db
    chain = get_finding_chain(finding.finding_id, path=db_path)
    assert [n.node_id for n in chain] == ["node-comp", "node-ep", "node-data"]
    assert [n.kind for n in chain] == ["component", "endpoint", "data"]


def test_finding_links_to_right_nodes(seeded_db):
    db_path, finding = seeded_db
    stored = get_finding(finding.finding_id, path=db_path)
    assert stored is not None
    assert stored.finding_id == finding.finding_id
    chain = get_finding_chain(finding.finding_id, path=db_path)
    assert {n.node_id for n in chain} == {"node-comp", "node-ep", "node-data"}


def test_get_finding_chain_unlinked(tmp_path):
    db_path = tmp_path / "empty_graph.db"
    init_db(db_path)
    assert get_finding_chain("finding-does-not-exist", path=db_path) == []


def test_graph_endpoints(monkeypatch, tmp_path):
    """GET /graph and GET /findings/{id}/chain via TestClient."""
    db_path = tmp_path / "graph_api_test.db"
    init_db(db_path)

    campaign_id = "camp-graph-api"
    component = _node("node-comp", "component", "web-app")
    component.attributes["campaign_id"] = campaign_id
    for node in [component, _node("node-ep", "endpoint", "/api/login")]:
        upsert_node(node, path=db_path)
    upsert_edge("node-comp", "node-ep", "serves", path=db_path)
    finding = Finding(
        finding_id="finding-graph-api",
        engine=Engine.LEVIATHAN,
        severity=Severity.MEDIUM,
        title="Broken access control",
        description="Endpoint reachable without auth.",
        context={"campaign_id": campaign_id},
    )
    from tests.test_claims_fixtures import complete_fixture, seed_run

    complete_fixture(finding, tmp_path / "verified-target")
    upsert_finding(finding, path=db_path)
    link_finding_to_node(finding.finding_id, "node-comp", path=db_path)
    link_finding_to_node(finding.finding_id, "node-ep", path=db_path)
    seed_run(db_path, campaign_id, [finding])

    monkeypatch.setattr("app.main._DB_PATH", db_path)
    monkeypatch.setattr("app.graph.store._DB_PATH", db_path)

    with TestClient(app) as client:
        graph_res = client.get("/graph")
        assert graph_res.status_code == 200
        body = graph_res.json()
        assert {n["node_id"] for n in body["nodes"]} == {"node-comp", "node-ep"}
        assert len(body["edges"]) == 1
        assert body["edges"][0]["src"] == "node-comp"
        assert body["edges"][0]["dst"] == "node-ep"

        chain_res = client.get(f"/findings/{finding.finding_id}/chain")
        assert chain_res.status_code == 200
        chain = chain_res.json()
        assert [n["node_id"] for n in chain] == ["node-comp", "node-ep"]

        missing_res = client.get("/findings/nope/chain")
        assert missing_res.status_code == 404

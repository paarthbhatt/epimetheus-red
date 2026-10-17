"""Fixture-only tests for Hunter causal chains and graph edges."""
from __future__ import annotations

import random

from app.hunter.chain import build_causal_chains
from app.graph.store import get_connection, init_db, list_edges
from app.schema.models import Engine, Evidence, Finding, Severity


def _finding(fid: str, engine: Engine, affected: list[str], *, receipt: str | None = None) -> Finding:
    context = {"endpoint": "/refund"}
    if receipt:
        context["receipts"] = [receipt]
        context["hunter_receipts"] = [{"kind": "EVIDENCE", "finding_id": fid, "receipt_id": receipt}]
    return Finding(
        finding_id=fid,
        engine=engine,
        severity=Severity.HIGH,
        title=f"{engine.value} fixture",
        description="fixture causal evidence",
        affected=affected,
        evidence=[Evidence(evidence_id=f"ev-{fid}", kind="reproduction", engine=engine, payload={"request": {"url": "https://target.example/refund"}})],
        context=context,
    )


def test_chain_requires_two_compatible_findings_and_persists_receipt_metadata(tmp_path):
    db_path = tmp_path / "chain.db"
    init_db(db_path)
    entropy = _finding("entropy-1", Engine.ENTROPY, ["model:support"], receipt="entropy-receipt")
    hunter = _finding("hunter-1", Engine.HUNTER, ["endpoint:/refund"], receipt="hunter-receipt")
    guardiant = _finding("guardiant-1", Engine.GUARDIANT, ["endpoint:/refund"], receipt="guardiant-receipt")

    chains = build_causal_chains([entropy, hunter, guardiant], campaign_id="camp-chain", path=db_path)

    assert chains
    chain = chains[0]
    assert len(chain.context["chain"]["finding_ids"]) >= 2
    assert "hunter-receipt" in chain.context["chain"]["receipt_ids"]
    edges = [edge for edge in list_edges(path=db_path) if edge.relation == "cross_engine_exploit"]
    assert edges
    assert any(
        edge.attributes["receipt_ids_by_finding"].get("hunter-1") == ["hunter-receipt"]
        for edge in edges
    )


def test_chain_does_not_fabricate_missing_hunter_receipts(tmp_path):
    db_path = tmp_path / "chain-no-receipt.db"
    init_db(db_path)
    entropy = _finding("entropy-1", Engine.ENTROPY, ["endpoint:/refund"], receipt="entropy-receipt")
    hunter = _finding("hunter-1", Engine.HUNTER, ["endpoint:/refund"])

    assert build_causal_chains([entropy, hunter], campaign_id="camp-no-receipt", path=db_path) == []
    assert not [edge for edge in list_edges(path=db_path) if edge.relation == "cross_engine_exploit"]


def _linked_finding(fid: str, engine: Engine, endpoint: str, affected: list[str]) -> Finding:
    """A finding whose structured keys (affected + context + evidence URL) all
    hang off ``endpoint``, so compatibility between findings is controlled by
    the fixture instead of a shared default."""
    receipt = f"{fid}-receipt"
    return Finding(
        finding_id=fid,
        engine=engine,
        severity=Severity.HIGH,
        title=f"{engine.value} fixture",
        description="fixture causal evidence",
        affected=affected,
        evidence=[
            Evidence(
                evidence_id=f"ev-{fid}",
                kind="reproduction",
                engine=engine,
                payload={"request": {"url": f"https://target.example{endpoint}"}},
            )
        ],
        context={
            "endpoint": endpoint,
            "receipts": [receipt],
            "hunter_receipts": [{"kind": "EVIDENCE", "finding_id": fid, "receipt_id": receipt}],
        },
    )


def _chain_snapshot(findings: list[Finding], tmp_path, name: str):
    """Build chains into a fresh db and return everything deterministic about
    the result: the full chain Findings (minus the wall-clock first_seen /
    last_seen defaults) and every persisted cross-engine edge."""
    db_path = tmp_path / f"{name}.db"
    init_db(db_path)
    chains = build_causal_chains(list(findings), campaign_id="camp-det", path=db_path)
    payloads = []
    for chain in chains:
        data = chain.model_dump(mode="json")
        data.pop("first_seen", None)
        data.pop("last_seen", None)
        payloads.append(data)
    edges = [
        edge.model_dump(mode="json")
        for edge in list_edges(path=db_path)
        if edge.relation == "cross_engine_exploit"
    ]
    return payloads, edges


def test_chain_build_is_deterministic_across_input_orders(tmp_path):
    """The same findings in any engine order produce byte-identical chains and
    edges, and compatible findings group transitively into one chain."""
    findings = [
        _linked_finding("entropy-1", Engine.ENTROPY, "/refund", ["model:support"]),
        _linked_finding("hunter-1", Engine.HUNTER, "/refund", ["endpoint:/report"]),
        _linked_finding("entropy-2", Engine.ENTROPY, "/report", ["model:export"]),
        _linked_finding("guardiant-2", Engine.GUARDIANT, "/export", ["endpoint:/export"]),
        _linked_finding("entropy-3", Engine.ENTROPY, "/export", ["model:exfil"]),
    ]

    base_chains, base_edges = _chain_snapshot(findings, tmp_path, "order-0")

    # Transitive grouping: hunter-1 bridges entropy-1 (/refund) and entropy-2
    # (/report) even though those two share no key, so they land in ONE chain.
    # Chains are ordered by each group's smallest finding id and members are
    # emitted in finding_id order.
    assert [c["context"]["chain"]["finding_ids"] for c in base_chains] == [
        ["entropy-1", "entropy-2", "hunter-1"],
        ["entropy-3", "guardiant-2"],
    ]
    assert len(base_edges) == 2
    assert {(e["src"], e["dst"]) for e in base_edges} == {
        ("entropy-1", "hunter-1"),
        ("entropy-3", "guardiant-2"),
    }

    orders = [list(reversed(findings))]
    rng = random.Random(7)
    for _ in range(3):
        shuffled = findings[:]
        rng.shuffle(shuffled)
        orders.append(shuffled)

    for index, order in enumerate(orders, start=1):
        chains, edges = _chain_snapshot(order, tmp_path, f"order-{index}")
        assert chains == base_chains, f"chain output depended on input order #{index}"
        assert edges == base_edges, f"edge output depended on input order #{index}"


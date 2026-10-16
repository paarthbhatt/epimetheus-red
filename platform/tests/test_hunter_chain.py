"""Fixture-only tests for Hunter causal chains and graph edges."""
from __future__ import annotations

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

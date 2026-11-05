"""H5 causal Hunter chains with evidence receipts and graph edges."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Iterable, Mapping

try:
    from app.graph.correlate import CROSS_ENGINE_RELATION, find_attack_paths
    from app.graph.store import list_edges, list_nodes, upsert_edge
    from app.schema.models import Engine, Evidence, Finding, FindingStatus, SecurityNode, Severity
    from app.hunter.receipts import Receipt, ReceiptKind
except ImportError:  # pragma: no cover
    from graph.correlate import CROSS_ENGINE_RELATION, find_attack_paths
    from graph.store import list_edges, list_nodes, upsert_edge
    from schema.models import Engine, Evidence, Finding, FindingStatus, SecurityNode, Severity
    from hunter.receipts import Receipt, ReceiptKind


def _engine(finding: Finding) -> str:
    value = getattr(finding.engine, "value", finding.engine)
    return str(value).lower()


def _receipt_ids(finding: Finding) -> list[str]:
    context = finding.context or {}
    values = [value for value in context.get("receipts", []) if isinstance(value, str)]
    for item in context.get("hunter_receipts", []) or []:
        if not isinstance(item, Mapping):
            continue
        receipt_id = item.get("receipt_id")
        if receipt_id and str(item.get("finding_id", finding.finding_id)) == finding.finding_id:
            values.append(str(receipt_id))
    return list(dict.fromkeys(values))


def _keys(finding: Finding) -> set[str]:
    keys: set[str] = set()
    for item in finding.affected or []:
        if not isinstance(item, str):
            continue
        if ":" in item:
            _, _, value = item.partition(":")
            keys.add(value.rstrip("/").lower())
        else:
            keys.add(item.rstrip("/").lower())
    context = finding.context or {}
    for name in ("endpoint", "route", "tool", "target", "surface"):
        value = context.get(name)
        if isinstance(value, str) and value:
            keys.add(value.rstrip("/").lower())
    for evidence in finding.evidence or []:
        payload = evidence.payload if isinstance(evidence.payload, Mapping) else {}
        request = payload.get("request") if isinstance(payload.get("request"), Mapping) else {}
        url = request.get("url") or payload.get("url") or payload.get("matched-at")
        if isinstance(url, str) and url:
            keys.add(url.rstrip("/").lower())
    return keys


def _compatible(findings: list[Finding]) -> list[list[Finding]]:
    """Group findings into transitive compatibility sets, deterministically.

    Union-find over pairwise key overlap, then each set is emitted in
    finding_id order. Grouping (rather than emitting independent pairs) keeps
    every compatible finding — e.g. the hunter finding that supplies the
    receipt provenance — inside the chain, while the fixed emission order
    makes the result independent of the order engines returned results in.
    """
    ordered = sorted(findings, key=lambda f: f.finding_id)
    unique_ids = [f.finding_id for f in ordered]
    parent: dict[str, str] = {fid: fid for fid in unique_ids}

    def find(node: str) -> str:
        while parent[node] != node:
            parent[node] = parent[parent[node]]
            node = parent[node]
        return node

    def union(left: str, right: str) -> None:
        root_l, root_r = find(left), find(right)
        if root_l == root_r:
            return
        # Smaller id becomes the root so group ordering is canonical.
        low, high = sorted((root_l, root_r))
        parent[high] = low

    by_id = {f.finding_id: f for f in ordered}
    keys: dict[str, set[str]] = {}

    for finding in ordered:
        keys[finding.finding_id] = _keys(finding)
        for prior_id in list(parent):
            if prior_id == finding.finding_id:
                continue
            if keys[finding.finding_id] & keys.get(prior_id, set()):
                union(finding.finding_id, prior_id)

    groups: dict[str, list[Finding]] = {}
    for fid in unique_ids:
        groups.setdefault(find(fid), []).append(by_id[fid])
    return [groups[root] for root in sorted(groups)]


def _severity(findings: Iterable[Finding]) -> Severity:
    rank = {Severity.CRITICAL: 0, Severity.HIGH: 1, Severity.MEDIUM: 2, Severity.LOW: 3, Severity.INFO: 4}
    return min((finding.severity for finding in findings), key=lambda value: rank.get(value, 5), default=Severity.INFO)


def _chain_finding(chain: Mapping[str, Any], findings: list[Finding], campaign_id: str, index: int) -> Finding:
    digest = hashlib.sha256(
        json.dumps(chain, sort_keys=True, default=str).encode()
    ).hexdigest()[:12]
    finding_id = f"finding-hunter-chain-{campaign_id}-{index}-{digest}"
    receipt_id = f"hunter-chain-{campaign_id}-{index}"
    source_ids = list(chain.get("finding_ids", []))
    evidence = Evidence(
        evidence_id=f"ev-{receipt_id}",
        kind="receipt",
        engine=Engine.HUNTER,
        payload={"chain": dict(chain), "source_finding_ids": source_ids},
    )
    context = {
        "chain": dict(chain),
        "receipts": [*chain.get("receipt_ids", []), receipt_id],
        "hunter_receipts": [{"kind": "EVIDENCE", "finding_id": finding_id, "receipt_id": receipt_id}],
    }
    return Finding(
        finding_id=finding_id,
        engine=Engine.HUNTER,
        engine_finding_id="cross_engine_exploit",
        severity=_severity(findings),
        title="Causal Hunter attack chain",
        description=str(chain.get("narrative") or "Compatible Hunter findings form a causal attack chain."),
        affected=[str(chain.get("entry", "")), str(chain.get("sink", ""))],
        evidence=[evidence],
        context=context,
        evidence_kind="target_verified",
        status=FindingStatus.OPEN,
    )


def _fallback_descriptors(findings: list[Finding]) -> list[dict[str, Any]]:
    descriptors: list[dict[str, Any]] = []
    for pair in _compatible(findings):
        engines = sorted({_engine(item) for item in pair})
        receipt_ids = [receipt for item in pair for receipt in _receipt_ids(item)]
        if any(_engine(item) == "hunter" and not _receipt_ids(item) for item in pair):
            continue
        descriptors.append({
            "engines": engines,
            "finding_ids": [item.finding_id for item in pair],
            "receipt_ids": list(dict.fromkeys(receipt_ids)),
            "receipt_ids_by_finding": {item.finding_id: _receipt_ids(item) for item in pair},
            "entry": pair[0].finding_id,
            "sink": pair[-1].finding_id,
            "path": [{"node_id": item.finding_id, "kind": "finding", "label": item.title, "findings": [item.finding_id]} for item in pair],
            "edge_kinds": ["cross_engine_exploit"],
            "narrative": " -> ".join(item.title for item in pair),
        })
    return descriptors


def build_causal_chains(
    findings: list[Finding],
    surfaces: Mapping[str, SecurityNode] | None = None,
    campaign_id: str = "hunter",
    *,
    path: str | Path | None = None,
    context: Any | None = None,
) -> list[Finding]:
    """Build, persist, and return chain Findings; never invent receipt IDs."""
    if len({finding.finding_id for finding in findings}) < 2:
        return []
    descriptors: list[dict[str, Any]] = []
    if surfaces:
        edges = list_edges(path=path)
        raw = find_attack_paths(findings, dict(surfaces), edges)
        for chain in raw:
            source_ids = []
            source_findings: list[Finding] = []
            for hop in chain.get("path", []):
                for brief in hop.get("findings", []):
                    finding_id = brief.get("finding_id") if isinstance(brief, Mapping) else str(brief)
                    if finding_id and finding_id not in source_ids:
                        source_ids.append(finding_id)
                        source_findings.extend(item for item in findings if item.finding_id == finding_id)
            if len(source_ids) < 2 or any(_engine(item) == "hunter" and not _receipt_ids(item) for item in source_findings):
                continue
            chain = dict(chain)
            chain["finding_ids"] = source_ids
            chain["receipt_ids_by_finding"] = {item.finding_id: _receipt_ids(item) for item in source_findings}
            chain["receipt_ids"] = list(dict.fromkeys(receipt for values in chain["receipt_ids_by_finding"].values() for receipt in values))
            descriptors.append(chain)
    if not descriptors:
        descriptors = _fallback_descriptors(findings)

    result: list[Finding] = []
    for index, descriptor in enumerate(descriptors):
        source = [item for item in findings if item.finding_id in descriptor.get("finding_ids", [])]
        chain_finding = _chain_finding(descriptor, source, campaign_id, index)
        result.append(chain_finding)
        upsert_edge(
            str(descriptor.get("entry", chain_finding.finding_id)),
            str(descriptor.get("sink", chain_finding.finding_id)),
            CROSS_ENGINE_RELATION,
            {
                "chain_id": chain_finding.finding_id,
                "campaign_id": campaign_id,
                "finding_ids": descriptor.get("finding_ids", []),
                "receipt_ids": descriptor.get("receipt_ids", []),
                "receipt_ids_by_finding": descriptor.get("receipt_ids_by_finding", {}),
                "engines": descriptor.get("engines", []),
                "path": [hop.get("node_id", "") for hop in descriptor.get("path", [])],
                "edge_kinds": descriptor.get("edge_kinds", []),
                "narrative": descriptor.get("narrative", ""),
            },
            path=path,
        )
        if context is not None:
            receipts = getattr(context, "receipts", None)
            if receipts is None:
                receipts = []
                setattr(context, "receipts", receipts)
            receipts.append(Receipt(ReceiptKind.EVIDENCE, {"receipt_id": f"hunter-chain-{campaign_id}-{index}", "finding_id": chain_finding.finding_id}))
    return result


build_chains = build_causal_chains
chain_findings = build_causal_chains

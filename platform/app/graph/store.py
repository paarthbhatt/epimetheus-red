"""SQLite-backed security graph and findings store for Epimetheus Red."""
from __future__ import annotations

import json
import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Generator

try:
    from app.schema.models import Edge, Evidence, Finding, FindingStatus, SecurityNode
except ImportError:
    from schema.models import Edge, Evidence, Finding, FindingStatus, SecurityNode

_DEFAULT_DB_PATH = Path(__file__).resolve().parent.parent.parent / "data" / "epimetheus.db"
_DB_PATH: Path = (
    Path(os.environ["ER_DB_PATH"]) if os.environ.get("ER_DB_PATH") else _DEFAULT_DB_PATH
)


def _resolve_path(path: str | Path | None = None) -> Path:
    global _DB_PATH
    if path is not None:
        return Path(path)
    return _DB_PATH


def db_path() -> Path:
    """Return the live database path.

    Callers must use this instead of importing ``_DB_PATH``: the value is
    rebound by ``init_db()`` (and by tests), so a captured import is stale and
    would silently read/write a different database than the running app.
    """
    return _DB_PATH


@contextmanager
def get_connection(path: str | Path | None = None) -> Generator[sqlite3.Connection, None, None]:
    db_path = _resolve_path(path)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db(path: str | Path | None = None) -> None:
    """Initialize database tables at the specified path or default path."""
    global _DB_PATH
    if path is not None:
        _DB_PATH = Path(path)

    with get_connection(path) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS findings (
                finding_id TEXT PRIMARY KEY,
                engine TEXT,
                severity TEXT,
                title TEXT,
                status TEXT,
                json_blob TEXT
            );
        """)
        conn.execute("CREATE INDEX IF NOT EXISTS idx_findings_engine ON findings(engine);")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_findings_severity ON findings(severity);")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_findings_status ON findings(status);")

        conn.execute("""
            CREATE TABLE IF NOT EXISTS nodes (
                node_id TEXT PRIMARY KEY,
                kind TEXT,
                label TEXT,
                json_blob TEXT
            );
        """)
        conn.execute("CREATE INDEX IF NOT EXISTS idx_nodes_kind ON nodes(kind);")

        conn.execute("""
            CREATE TABLE IF NOT EXISTS finding_nodes (
                finding_id TEXT,
                node_id TEXT,
                PRIMARY KEY (finding_id, node_id)
            );
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS edges (
                src TEXT,
                dst TEXT,
                relation TEXT,
                json_blob TEXT,
                PRIMARY KEY (src, dst, relation)
            );
        """)
        conn.execute("CREATE INDEX IF NOT EXISTS idx_edges_src ON edges(src);")

        # Campaign run records: the attestation of HOW a campaign ran
        # (verification backend, degraded engines, publishability). Without this
        # a report could only guess whether unverified findings were shipped.
        conn.execute("""
            CREATE TABLE IF NOT EXISTS campaign_runs (
                campaign_id TEXT PRIMARY KEY,
                json_blob TEXT
            );
        """)
        conn.execute("CREATE INDEX IF NOT EXISTS idx_edges_dst ON edges(dst);")

        conn.execute("""
            CREATE TABLE IF NOT EXISTS engagements (
                engagement_id TEXT PRIMARY KEY,
                client TEXT,
                campaign_id TEXT,
                created_at TEXT,
                updated_at TEXT,
                json_blob TEXT
            );
        """)
        conn.execute("CREATE INDEX IF NOT EXISTS idx_engagements_client ON engagements(client);")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_engagements_campaign ON engagements(campaign_id);")

        conn.execute("""
            CREATE TABLE IF NOT EXISTS tenants (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                repo_path TEXT NOT NULL,
                created_at TEXT NOT NULL,
                UNIQUE(id)
            );
        """)
        conn.execute("CREATE INDEX IF NOT EXISTS idx_tenants_name ON tenants(name);")


def upsert_finding(finding: Finding, path: str | Path | None = None) -> None:
    """Store or update a Finding in the database."""
    init_db(path)
    blob = finding.model_dump_json()
    engine_val = finding.engine.value if hasattr(finding.engine, "value") else str(finding.engine)
    severity_val = finding.severity.value if hasattr(finding.severity, "value") else str(finding.severity)
    status_val = finding.status.value if hasattr(finding.status, "value") else str(finding.status)

    with get_connection(path) as conn:
        conn.execute(
            """
            INSERT INTO findings (finding_id, engine, severity, title, status, json_blob)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(finding_id) DO UPDATE SET
                engine = excluded.engine,
                severity = excluded.severity,
                title = excluded.title,
                status = excluded.status,
                json_blob = excluded.json_blob
            """,
            (finding.finding_id, engine_val, severity_val, finding.title, status_val, blob),
        )


def _hydrate_evidence(conn: sqlite3.Connection, finding: Finding) -> Finding:
    """Merge detached receipts once, rejecting conflicting identities/payloads."""
    by_id: dict[str, Evidence] = {}
    for evidence in finding.evidence:
        previous = by_id.get(evidence.evidence_id)
        if previous is not None and previous.model_dump(mode="json") != evidence.model_dump(mode="json"):
            finding.context["claim_evidence_error"] = "conflicting inline receipt identity"
        else:
            by_id[evidence.evidence_id] = evidence
    exists = conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='evidence'").fetchone()
    if exists:
        columns = {row[1] for row in conn.execute("PRAGMA table_info(evidence)")}
        if {"evidence_id", "finding_id", "json_blob"}.issubset(columns):
            rows = conn.execute("SELECT evidence_id, json_blob FROM evidence WHERE finding_id = ? ORDER BY evidence_id", (finding.finding_id,)).fetchall()
            for row in rows:
                try:
                    evidence = Evidence.model_validate_json(row["json_blob"])
                except (TypeError, ValueError):
                    finding.context["claim_evidence_error"] = "malformed detached receipt"
                    continue
                if evidence.evidence_id != row["evidence_id"] or evidence.engine != finding.engine:
                    finding.context["claim_evidence_error"] = "detached receipt identity/engine mismatch"
                    continue
                previous = by_id.get(evidence.evidence_id)
                if previous is not None and previous.model_dump(mode="json") != evidence.model_dump(mode="json"):
                    finding.context["claim_evidence_error"] = "conflicting detached receipt identity"
                    continue
                by_id[evidence.evidence_id] = evidence
        else:
            finding.context["claim_evidence_error"] = "unsupported detached evidence schema"
    finding.evidence = list(by_id.values())
    return finding


def get_finding(finding_id: str, path: str | Path | None = None) -> Finding | None:
    """Retrieve a Finding by its finding_id."""
    init_db(path)
    with get_connection(path) as conn:
        cur = conn.execute("SELECT json_blob FROM findings WHERE finding_id = ?", (finding_id,))
        row = cur.fetchone()
        if row is None:
            return None
        return _hydrate_evidence(conn, Finding.model_validate_json(row[0]))


def list_findings(
    filters: dict[str, Any] | None = None,
    *,
    engine: str | None = None,
    severity: str | None = None,
    status: str | None = None,
    path: str | Path | None = None,
) -> list[Finding]:
    """List findings with optional filters (engine, severity, status)."""
    init_db(path)
    f = dict(filters or {})
    if engine is not None:
        f["engine"] = engine
    if severity is not None:
        f["severity"] = severity
    if status is not None:
        f["status"] = status

    query = "SELECT json_blob FROM findings"
    clauses: list[str] = []
    params: list[Any] = []

    if f.get("engine"):
        clauses.append("engine = ?")
        eng = f["engine"]
        params.append(eng.value if hasattr(eng, "value") else str(eng))
    if f.get("severity"):
        clauses.append("severity = ?")
        sev = f["severity"]
        params.append(sev.value if hasattr(sev, "value") else str(sev).lower())
    if f.get("status"):
        clauses.append("status = ?")
        st = f["status"]
        params.append(st.value if hasattr(st, "value") else str(st).lower())

    if clauses:
        query += " WHERE " + " AND ".join(clauses)

    query += " ORDER BY finding_id ASC"

    with get_connection(path) as conn:
        cur = conn.execute(query, params)
        rows = cur.fetchall()
        return [_hydrate_evidence(conn, Finding.model_validate_json(r[0])) for r in rows]


def update_finding_status(
    finding_id: str,
    status: FindingStatus | str,
    path: str | Path | None = None,
) -> Finding | None:
    """Update finding status in DB and in the serialized JSON blob."""
    finding = get_finding(finding_id, path)
    if finding is None:
        return None
    status_enum = FindingStatus(status) if isinstance(status, str) else status
    finding.status = status_enum
    upsert_finding(finding, path)
    return finding


def upsert_node(node: SecurityNode, path: str | Path | None = None) -> None:
    """Store or update a SecurityNode in the database."""
    init_db(path)
    blob = node.model_dump_json()
    with get_connection(path) as conn:
        conn.execute(
            """
            INSERT INTO nodes (node_id, kind, label, json_blob)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(node_id) DO UPDATE SET
                kind = excluded.kind,
                label = excluded.label,
                json_blob = excluded.json_blob
            """,
            (node.node_id, node.kind, node.label, blob),
        )


def get_node(node_id: str, path: str | Path | None = None) -> SecurityNode | None:
    """Retrieve a SecurityNode by its node_id."""
    init_db(path)
    with get_connection(path) as conn:
        cur = conn.execute("SELECT json_blob FROM nodes WHERE node_id = ?", (node_id,))
        row = cur.fetchone()
        if row is None:
            return None
        return SecurityNode.model_validate_json(row[0])


def link_finding_to_node(finding_id: str, node_id: str, path: str | Path | None = None) -> None:
    """Link a finding to a security graph node."""
    init_db(path)
    with get_connection(path) as conn:
        conn.execute(
            "INSERT OR IGNORE INTO finding_nodes (finding_id, node_id) VALUES (?, ?)",
            (finding_id, node_id),
        )


def get_finding_nodes(finding_id: str, path: str | Path | None = None) -> list[str]:
    """Return node_ids linked to a finding."""
    init_db(path)
    with get_connection(path) as conn:
        cur = conn.execute(
            "SELECT node_id FROM finding_nodes WHERE finding_id = ? ORDER BY node_id ASC",
            (finding_id,),
        )
        return [row[0] for row in cur.fetchall()]


def link_finding(node_id: str, finding_id: str, path: str | Path | None = None) -> None:
    """Link a finding to a security graph node (node-first argument order)."""
    link_finding_to_node(finding_id, node_id, path)


def upsert_edge(
    src: str,
    dst: str,
    relation: str = "connects",
    attributes: dict[str, Any] | None = None,
    path: str | Path | None = None,
) -> None:
    """Store or update a directed edge between two nodes."""
    init_db(path)
    blob = json.dumps(attributes or {})
    with get_connection(path) as conn:
        conn.execute(
            """
            INSERT INTO edges (src, dst, relation, json_blob)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(src, dst, relation) DO UPDATE SET
                json_blob = excluded.json_blob
            """,
            (src, dst, relation, blob),
        )


def get_neighbors(node_id: str, path: str | Path | None = None) -> list[SecurityNode]:
    """Return all nodes connected to the given node by an edge (either direction)."""
    init_db(path)
    with get_connection(path) as conn:
        cur = conn.execute(
            """
            SELECT json_blob FROM nodes
            WHERE node_id IN (
                SELECT dst FROM edges WHERE src = ?
                UNION
                SELECT src FROM edges WHERE dst = ?
            )
            ORDER BY node_id ASC
            """,
            (node_id, node_id),
        )
        return [SecurityNode.model_validate_json(row[0]) for row in cur.fetchall()]


def _get_nodes_by_ids(node_ids: list[str], path: str | Path | None) -> dict[str, SecurityNode]:
    if not node_ids:
        return {}
    with get_connection(path) as conn:
        placeholders = ",".join("?" * len(node_ids))
        cur = conn.execute(
            f"SELECT json_blob, node_id FROM nodes WHERE node_id IN ({placeholders})",
            node_ids,
        )
        return {row[1]: SecurityNode.model_validate_json(row[0]) for row in cur.fetchall()}


def get_finding_chain(finding_id: str, path: str | Path | None = None) -> list[SecurityNode]:
    """Return the attack path for a finding: nodes ordered from the root
    component to the affected endpoint/data, following directed edges.
    """
    init_db(path)
    node_ids = get_finding_nodes(finding_id, path)
    nodes = _get_nodes_by_ids(node_ids, path)
    if not nodes:
        return []

    root = next((n for n in nodes.values() if n.kind == "component"), None)
    if root is None:
        return [nodes[i] for i in node_ids if i in nodes]

    with get_connection(path) as conn:
        edge_rows = conn.execute("SELECT src, dst FROM edges ORDER BY src ASC, dst ASC").fetchall()
    adjacency: dict[str, list[str]] = {}
    for row in edge_rows:
        adjacency.setdefault(row[0], []).append(row[1])

    ordered: list[str] = []
    seen = {root.node_id}
    queue = [root.node_id]
    while queue:
        current = queue.pop(0)
        if current in nodes:
            ordered.append(current)
        for nxt in adjacency.get(current, []):
            if nxt not in seen:
                seen.add(nxt)
                queue.append(nxt)

    for node_id in node_ids:
        if node_id in nodes and node_id not in ordered:
            ordered.append(node_id)

    return [nodes[node_id] for node_id in ordered]


def list_edges(path: str | Path | None = None) -> list[Edge]:
    """Return every stored edge."""
    init_db(path)
    with get_connection(path) as conn:
        cur = conn.execute("SELECT src, dst, relation, json_blob FROM edges ORDER BY src, dst")
        edges = []
        for row in cur.fetchall():
            try:
                attributes = json.loads(row[3]) if row[3] else {}
            except (TypeError, ValueError):
                attributes = {}
            edges.append(Edge(src=row[0], dst=row[1], relation=row[2], attributes=attributes))
        return edges


def list_nodes(path: str | Path | None = None) -> list[SecurityNode]:
    """Return every stored node."""
    init_db(path)
    with get_connection(path) as conn:
        cur = conn.execute("SELECT json_blob FROM nodes ORDER BY node_id ASC")
        return [SecurityNode.model_validate_json(row[0]) for row in cur.fetchall()]


def _campaign_index(path: str | Path | None = None) -> list[dict[str, Any]]:
    """Private identity discovery, never a publication/posture assertion."""
    init_db(path)
    campaigns: dict[str, dict[str, Any]] = {}
    with get_connection(path) as conn:
        for row in conn.execute("SELECT node_id, kind, label, json_blob FROM nodes ORDER BY CASE WHEN kind='component' THEN 0 ELSE 1 END, node_id"):
            cid = None
            label = row["label"]
            try:
                blob = json.loads(row["json_blob"])
                attributes = blob.get("attributes", {})
                cid = attributes.get("campaign_id")
                target = attributes.get("target")
                if isinstance(target, dict):
                    label = target.get("repo_path") or target.get("target") or label
            except (TypeError, ValueError, AttributeError):
                pass
            if cid is None:
                node_id = row["node_id"]
                if node_id.startswith("node-comp-camp-"):
                    cid = node_id[len("node-comp-"):]
                elif node_id.startswith("camp-"):
                    cid = node_id
            if isinstance(cid, str) and cid and cid not in campaigns:
                campaigns[cid] = {"campaign_id": cid, "label": label if isinstance(label, str) and label else cid}
        for row in conn.execute("SELECT json_blob FROM findings ORDER BY finding_id"):
            try:
                blob = json.loads(row["json_blob"])
                cid = blob.get("context", {}).get("campaign_id")
                if isinstance(cid, str) and cid and cid not in campaigns:
                    campaigns[cid] = {"campaign_id": cid, "label": cid}
            except (TypeError, ValueError, AttributeError):
                pass
        for row in conn.execute("SELECT campaign_id FROM campaign_runs ORDER BY campaign_id"):
            cid = row["campaign_id"]
            if isinstance(cid, str) and cid and cid not in campaigns:
                campaigns[cid] = {"campaign_id": cid, "label": cid}
    return sorted(campaigns.values(), key=lambda campaign: campaign["campaign_id"])


def list_campaigns(path: str | Path | None = None) -> list[dict[str, Any]]:
    """Known campaigns with revalidated counts and explicit unknown posture."""
    result: list[dict[str, Any]] = []
    for campaign in _campaign_index(path):
        snapshot = load_campaign_snapshot(campaign["campaign_id"], path=path)
        result.append({**campaign, **snapshot["assessment"]})
    return result


def save_campaign_run(summary: dict[str, Any], path: str | Path | None = None) -> None:
    """Persist the attestation record for a campaign run.

    Stores everything a downstream consumer (report gate, Trust Center, API)
    needs to decide whether this campaign may be published, without the bulky
    ``findings_detail`` payload.
    """
    init_db(path)
    campaign_id = str(summary.get("campaign_id") or "")
    if not campaign_id:
        raise ValueError("campaign summary has no campaign_id")
    record = {k: v for k, v in summary.items() if k != "findings_detail"}
    with get_connection(path) as conn:
        conn.execute(
            "INSERT INTO campaign_runs (campaign_id, json_blob) VALUES (?, ?) "
            "ON CONFLICT(campaign_id) DO UPDATE SET json_blob = excluded.json_blob",
            (campaign_id, json.dumps(record, sort_keys=True, default=str)),
        )


def get_campaign_run(campaign_id: str, path: str | Path | None = None) -> dict[str, Any] | None:
    """Return the stored attestation record for a campaign, or None."""
    init_db(path)
    with get_connection(path) as conn:
        row = conn.execute(
            "SELECT json_blob FROM campaign_runs WHERE campaign_id = ?", (campaign_id,)
        ).fetchone()
    if row is None:
        return None
    try:
        record = json.loads(row["json_blob"])
    except (TypeError, ValueError):
        return None
    return record if isinstance(record, dict) else None


def load_campaign_snapshot(campaign_id: str, path: str | Path | None = None) -> dict[str, Any]:
    """Canonical campaign scope, evidence and run attestation for every reader.

    Explicit context ownership wins over links. Exact node ownership wins over
    substring matches. Legacy context-less linked rows remain diagnostics only.
    A detached receipt may be hydrated, but conflicting copies never qualify.
    """
    try:
        from app.claims import publication_assessment
    except ImportError:  # pragma: no cover
        from claims import publication_assessment
    init_db(path)
    metadata: dict[str, Any] = {"campaign_id": campaign_id, "client": None, "target": None, "date": None, "scope": None}
    nodes: list[dict[str, Any]] = []
    findings: list[Finding] = []
    patches: dict[str, list[str]] = {}
    with get_connection(path) as conn:
        for row in conn.execute("SELECT node_id, kind, label, json_blob FROM nodes ORDER BY CASE WHEN kind='component' THEN 0 ELSE 1 END, node_id"):
            try:
                blob = json.loads(row["json_blob"])
                attributes = blob.get("attributes", {})
                if not isinstance(attributes, dict):
                    continue
            except (TypeError, ValueError, AttributeError):
                continue
            owner = attributes.get("campaign_id")
            if owner != campaign_id and not (owner is None and row["node_id"] in {campaign_id, f"node-comp-{campaign_id}"}):
                continue
            nodes.append({"node_id": row["node_id"], "kind": row["kind"], "label": row["label"], "attributes": attributes})
            target = attributes.get("target")
            if isinstance(target, dict):
                values = {"client": target.get("client") or target.get("client_name"),
                          "target": target.get("repo_path") or target.get("target") or target.get("endpoint"),
                          "scope": target.get("scope"), "date": target.get("date")}
                for key, value in values.items():
                    if metadata[key] is None and value is not None:
                        metadata[key] = value
            elif isinstance(target, str) and metadata["target"] is None:
                metadata["target"] = target
        matched_ids = {node["node_id"] for node in nodes}
        linked_ids = {row["finding_id"] for row in conn.execute("SELECT finding_id, node_id FROM finding_nodes") if row["node_id"] in matched_ids}
        for row in conn.execute("SELECT finding_id, json_blob FROM findings ORDER BY finding_id"):
            try:
                finding = Finding.model_validate_json(row["json_blob"])
            except (TypeError, ValueError):
                continue
            owner = finding.context.get("campaign_id")
            if owner != campaign_id:
                if owner is not None or row["finding_id"] not in linked_ids:
                    continue
                finding.context["claim_scope_error"] = "linked finding has no explicit campaign ownership"
            if finding.finding_id != row["finding_id"]:
                finding.context["claim_scope_error"] = "stored finding identifier conflicts with row identity"
            findings.append(_hydrate_evidence(conn, finding))
        run = conn.execute("SELECT json_blob FROM campaign_runs WHERE campaign_id = ?", (campaign_id,)).fetchone()
        summary = None
        if run is not None:
            try:
                parsed = json.loads(run["json_blob"])
                if isinstance(parsed, dict):
                    summary = parsed
            except (TypeError, ValueError):
                pass
        if not nodes and not findings and run is None:
            raise ValueError(f"Campaign '{campaign_id}' not found")
        if metadata["target"] is None and nodes:
            metadata["target"] = nodes[0]["label"]
        table = conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='fix_patches'").fetchone()
        if table:
            columns = {row[1] for row in conn.execute("PRAGMA table_info(fix_patches)")}
            if {"finding_id", "patch"}.issubset(columns):
                owned = {finding.finding_id for finding in findings}
                for row in conn.execute("SELECT finding_id, patch FROM fix_patches ORDER BY finding_id, patch"):
                    if row["finding_id"] in owned and isinstance(row["patch"], str):
                        items = patches.setdefault(row["finding_id"], [])
                        if row["patch"] not in items:
                            items.append(row["patch"])
    return {"campaign_id": campaign_id, "metadata": metadata, "findings": findings,
            "summary": summary, "assessment": publication_assessment(campaign_id, findings, summary),
            "patches": patches, "node_ids": sorted(node["node_id"] for node in nodes)}


def list_customer_findings(
    *, campaign_id: str | None = None, engine: str | None = None,
    severity: str | None = None, status: str | None = None,
    path: str | Path | None = None,
) -> list[Finding]:
    """Only eligible findings in evidence-validated publishable campaigns."""
    try:
        from app.claims import customer_finding, is_shipped
    except ImportError:  # pragma: no cover
        from claims import customer_finding, is_shipped
    ids = [campaign_id] if campaign_id is not None else [row["campaign_id"] for row in _campaign_index(path)]
    rows: list[Finding] = []
    for cid in ids:
        snapshot = load_campaign_snapshot(cid, path=path)
        if not snapshot["assessment"]["publishable"]:
            continue
        for finding in snapshot["findings"]:
            if not is_shipped(finding):
                continue
            displayed = customer_finding(finding)
            displayed.context["customer_eligible"] = True
            displayed.context["campaign_publishable"] = True
            if engine is not None and displayed.engine.value != engine:
                continue
            if severity is not None and displayed.severity.value != severity:
                continue
            if status is not None and displayed.status.value != status:
                continue
            rows.append(displayed)
    return sorted(rows, key=lambda finding: finding.finding_id)


def customer_campaign_summary(campaign_id: str, path: str | Path | None = None) -> dict[str, Any]:
    """Recomputed safe summary; raw counts and stored posture are not authority."""
    snapshot = load_campaign_snapshot(campaign_id, path=path)
    assessment = snapshot["assessment"]
    findings = list_customer_findings(campaign_id=campaign_id, path=path) if assessment["publishable"] else []
    severity = {value: 0 for value in ("critical", "high", "medium", "low", "info")}
    engines: dict[str, int] = {}
    for finding in findings:
        severity[finding.severity.value] += 1
        engines[finding.engine.value] = engines.get(finding.engine.value, 0) + 1
    return {**(snapshot["summary"] or {}), **assessment, "by_severity": severity, "by_engine": engines,
            "findings_detail": [finding.model_dump(mode="json") for finding in findings],
            "fixPatches": {fid: values for fid, values in snapshot["patches"].items() if fid in {f.finding_id for f in findings}}}


def save_engagement(record: dict[str, Any], path: str | Path | None = None) -> None:
    """Store or update an engagement record in the database and security graph."""
    init_db(path)
    eid = record["engagement_id"]
    client = record.get("client", "")
    campaign_id = record.get("campaign_id", "")
    created_at = record.get("created_at", "")
    updated_at = record.get("updated_at", "")
    blob = json.dumps(record)

    with get_connection(path) as conn:
        conn.execute(
            """
            INSERT INTO engagements (engagement_id, client, campaign_id, created_at, updated_at, json_blob)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(engagement_id) DO UPDATE SET
                client=excluded.client,
                campaign_id=excluded.campaign_id,
                created_at=excluded.created_at,
                updated_at=excluded.updated_at,
                json_blob=excluded.json_blob;
            """,
            (eid, client, campaign_id, created_at, updated_at, blob),
        )

    # Persist as a SecurityNode in graph for visual and causal linkage
    node = SecurityNode(
        node_id=eid,
        kind="engagement",
        label=f"Engagement: {client or eid}",
        attributes=record,
        links=[f"node-comp-{campaign_id}"] if campaign_id else [],
    )
    upsert_node(node, path=path)


def get_engagement(engagement_id: str, path: str | Path | None = None) -> dict[str, Any] | None:
    """Retrieve an engagement record by engagement ID."""
    init_db(path)
    with get_connection(path) as conn:
        row = conn.execute(
            "SELECT json_blob FROM engagements WHERE engagement_id = ?",
            (engagement_id,),
        ).fetchone()
        if row and row[0]:
            try:
                return json.loads(row[0])
            except Exception:
                pass

    # Fallback to nodes table
    node = get_node(engagement_id, path=path)
    if node and node.kind == "engagement":
        return node.attributes

    # Fallback search by prefix or attribute in nodes
    with get_connection(path) as conn:
        cur = conn.execute(
            "SELECT json_blob FROM nodes WHERE kind = 'engagement' AND (node_id = ? OR json_blob LIKE ?)",
            (engagement_id, f"%{engagement_id}%"),
        )
        for r in cur.fetchall():
            try:
                data = json.loads(r[0])
                attrs = data.get("attributes", {})
                if attrs.get("engagement_id") == engagement_id or data.get("node_id") == engagement_id:
                    return attrs
            except Exception:
                pass
    return None


def list_engagements(path: str | Path | None = None) -> list[dict[str, Any]]:
    """Return all stored engagement records ordered by creation date."""
    init_db(path)
    with get_connection(path) as conn:
        cur = conn.execute("SELECT json_blob FROM engagements ORDER BY created_at DESC")
        return [json.loads(row[0]) for row in cur.fetchall() if row[0]]

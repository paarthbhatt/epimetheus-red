"""SQLite-backed security graph and findings store for Epimetheus Red."""
from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Generator

try:
    from app.schema.models import Finding, FindingStatus, SecurityNode
except ImportError:
    from schema.models import Finding, FindingStatus, SecurityNode

_DEFAULT_DB_PATH = Path(__file__).resolve().parent.parent.parent / "data" / "epimetheus.db"
_DB_PATH: Path = _DEFAULT_DB_PATH


def _resolve_path(path: str | Path | None = None) -> Path:
    global _DB_PATH
    if path is not None:
        return Path(path)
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


def get_finding(finding_id: str, path: str | Path | None = None) -> Finding | None:
    """Retrieve a Finding by its finding_id."""
    init_db(path)
    with get_connection(path) as conn:
        cur = conn.execute("SELECT json_blob FROM findings WHERE finding_id = ?", (finding_id,))
        row = cur.fetchone()
        if row is None:
            return None
        return Finding.model_validate_json(row[0])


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
        return [Finding.model_validate_json(r[0]) for r in rows]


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
        cur = conn.execute("SELECT node_id FROM finding_nodes WHERE finding_id = ?", (finding_id,))
        return [row[0] for row in cur.fetchall()]

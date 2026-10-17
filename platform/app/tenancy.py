"""Small persistence seam for future tenant-aware platform services."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

try:
    from app.graph.store import get_connection, init_db
except ImportError:  # pragma: no cover - direct-script fallback
    from graph.store import get_connection, init_db


@dataclass(frozen=True)
class Tenant:
    id: str
    name: str
    repo_path: str
    created_at: str

    @classmethod
    def new(cls, tenant_id: str, name: str, repo_path: str) -> "Tenant":
        return cls(
            id=tenant_id,
            name=name,
            repo_path=repo_path,
            created_at=datetime.now(UTC).isoformat(),
        )


def create_tenant(tenant: Tenant, path: str | Path | None = None) -> Tenant:
    """Insert a tenant, preserving the database's unique id constraint."""
    init_db(path)
    with get_connection(path) as conn:
        conn.execute(
            "INSERT INTO tenants (id, name, repo_path, created_at) VALUES (?, ?, ?, ?)",
            (tenant.id, tenant.name, tenant.repo_path, tenant.created_at),
        )
    return tenant


def get_tenant(tenant_id: str, path: str | Path | None = None) -> Tenant | None:
    init_db(path)
    with get_connection(path) as conn:
        row = conn.execute(
            "SELECT id, name, repo_path, created_at FROM tenants WHERE id = ?",
            (tenant_id,),
        ).fetchone()
    if row is None:
        return None
    return Tenant(**dict(row))


def list_tenants(path: str | Path | None = None) -> list[Tenant]:
    init_db(path)
    with get_connection(path) as conn:
        rows = conn.execute(
            "SELECT id, name, repo_path, created_at FROM tenants ORDER BY id"
        ).fetchall()
    return [Tenant(**dict(row)) for row in rows]


def update_tenant(tenant: Tenant, path: str | Path | None = None) -> Tenant | None:
    init_db(path)
    with get_connection(path) as conn:
        cursor = conn.execute(
            "UPDATE tenants SET name = ?, repo_path = ?, created_at = ? WHERE id = ?",
            (tenant.name, tenant.repo_path, tenant.created_at, tenant.id),
        )
    return tenant if cursor.rowcount else None


def delete_tenant(tenant_id: str, path: str | Path | None = None) -> bool:
    init_db(path)
    with get_connection(path) as conn:
        cursor = conn.execute("DELETE FROM tenants WHERE id = ?", (tenant_id,))
    return bool(cursor.rowcount)

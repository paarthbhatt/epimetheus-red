"""Stable storage entry point for future platform-wide ownership seams."""

from app.graph.store import get_connection, init_db
from app.tenancy import create_tenant, delete_tenant, get_tenant, list_tenants, update_tenant

__all__ = [
    "create_tenant",
    "delete_tenant",
    "get_connection",
    "get_tenant",
    "init_db",
    "list_tenants",
    "update_tenant",
]

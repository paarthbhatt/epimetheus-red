"""Validated execution profiles for networked, publishable assessments.

``hardened`` keeps the existing no-network bubblewrap boundary.  Real target
and provider calls use ``approved_egress``: the process still runs inside the
read-only bubblewrap filesystem/PID boundary, while network restriction is
attested as an external firewall/proxy responsibility.  A short-lived policy
file binds the run to explicit target/provider hosts and a disposable sandbox.

This is intentionally a single-operator control, not SaaS tenancy or a remote
sandbox provisioning service.
"""
from __future__ import annotations

import hashlib
import json
import os
import stat
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit


POLICY_ENV = "ER_APPROVED_EGRESS_POLICY"
APPROVED_EGRESS_MODE = "approved_egress"
_MAX_POLICY_BYTES = 64 * 1024


class ExecutionPolicyError(RuntimeError):
    """The requested execution profile is missing or not safely attested."""


def _host(value: Any) -> str | None:
    if not isinstance(value, str) or not value.startswith(("http://", "https://")):
        return None
    try:
        return (urlsplit(value).hostname or "").lower() or None
    except ValueError:
        return None


def _hosts(value: Any) -> set[str]:
    found: set[str] = set()
    if isinstance(value, dict):
        for item in value.values():
            found.update(_hosts(item))
    elif isinstance(value, (list, tuple)):
        for item in value:
            found.update(_hosts(item))
    else:
        host = _host(value)
        if host:
            found.add(host)
    return found


def _normalise_hosts(value: Any, field: str) -> frozenset[str]:
    if not isinstance(value, list):
        raise ExecutionPolicyError(f"approved egress policy requires a {field} list")
    hosts = frozenset(str(item).strip().lower() for item in value if str(item).strip())
    if any("/" in host or "://" in host or "*" in host for host in hosts):
        raise ExecutionPolicyError(f"{field} must contain exact hostnames without wildcards")
    return hosts


@dataclass(frozen=True)
class ApprovedEgressPolicy:
    path: str
    digest: str
    sandbox_id: str
    approved_by: str
    issued_at: str
    expires_at: str
    network_control: str
    network_control_id: str
    target_hosts: frozenset[str]
    provider_hosts: frozenset[str]

    def receipt_fields(self) -> dict[str, Any]:
        return {
            "execution_profile": APPROVED_EGRESS_MODE,
            "egress_policy_hash": self.digest,
            "sandbox_id": self.sandbox_id,
            "approved_by": self.approved_by,
            "policy_issued_at": self.issued_at,
            "policy_expires_at": self.expires_at,
            "network_control": self.network_control,
            "network_control_id": self.network_control_id,
            "target_hosts": sorted(self.target_hosts),
            "provider_hosts": sorted(self.provider_hosts),
        }


def load_approved_egress_policy(path: str | Path | None = None) -> ApprovedEgressPolicy:
    raw_path = str(path or os.environ.get(POLICY_ENV, "")).strip()
    if not raw_path:
        raise ExecutionPolicyError(
            f"{APPROVED_EGRESS_MODE} requires {POLICY_ENV}=<policy.json>"
        )
    policy_path = Path(raw_path).expanduser()
    try:
        if policy_path.is_symlink() or not policy_path.is_file():
            raise ExecutionPolicyError("approved egress policy must be a regular non-symlink file")
        mode = stat.S_IMODE(policy_path.stat().st_mode)
        if mode & 0o022:
            raise ExecutionPolicyError("approved egress policy must not be group/world writable")
        data = policy_path.read_bytes()
    except OSError as exc:
        raise ExecutionPolicyError(f"cannot read approved egress policy: {exc}") from exc
    if len(data) > _MAX_POLICY_BYTES:
        raise ExecutionPolicyError("approved egress policy exceeds size limit")
    try:
        document = json.loads(data)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ExecutionPolicyError("approved egress policy is not valid JSON") from exc
    if not isinstance(document, dict) or document.get("version") != 1:
        raise ExecutionPolicyError("approved egress policy version must be 1")
    if document.get("disposable_sandbox") is not True:
        raise ExecutionPolicyError("approved egress requires a disposable sandbox attestation")
    network_control = str(document.get("network_control") or "")
    if network_control != "external_firewall":
        raise ExecutionPolicyError("network_control must be external_firewall")
    network_control_id = str(document.get("network_control_id") or "").strip()
    if not network_control_id:
        raise ExecutionPolicyError("network_control_id is required")
    sandbox_id = str(document.get("sandbox_id") or "").strip()
    approved_by = str(document.get("approved_by") or "").strip()
    issued_at = str(document.get("issued_at") or "").strip()
    expires_at = str(document.get("expires_at") or "").strip()
    if not sandbox_id or not approved_by or not issued_at or not expires_at:
        raise ExecutionPolicyError(
            "sandbox_id, approved_by, issued_at and expires_at are required"
        )
    try:
        issued = datetime.fromisoformat(issued_at)
        expires = datetime.fromisoformat(expires_at)
    except ValueError as exc:
        raise ExecutionPolicyError(
            "issued_at and expires_at must be ISO-8601 timestamps"
        ) from exc
    now = datetime.now(timezone.utc)
    if issued.tzinfo is None or expires.tzinfo is None:
        raise ExecutionPolicyError("approved egress policy timestamps require timezones")
    if issued > now or expires <= now:
        raise ExecutionPolicyError("approved egress policy is not yet valid or is expired")
    if expires <= issued or (expires - issued).total_seconds() > 24 * 60 * 60:
        raise ExecutionPolicyError("approved egress policy lifetime must be at most 24 hours")
    digest = "sha256:" + hashlib.sha256(data).hexdigest()
    target_hosts = _normalise_hosts(document.get("target_hosts"), "target_hosts")
    provider_hosts = _normalise_hosts(document.get("provider_hosts"), "provider_hosts")
    if not target_hosts and not provider_hosts:
        raise ExecutionPolicyError("approved egress policy must allow at least one exact host")
    return ApprovedEgressPolicy(
        path=str(policy_path.resolve()),
        digest=digest,
        sandbox_id=sandbox_id,
        approved_by=approved_by,
        issued_at=issued_at,
        expires_at=expires_at,
        network_control=network_control,
        network_control_id=network_control_id,
        target_hosts=target_hosts,
        provider_hosts=provider_hosts,
    )


def validate_approved_egress(
    target: dict[str, Any],
    *,
    engine: str,
) -> ApprovedEgressPolicy:
    """Validate the current target/provider hosts against the approved policy."""
    policy = load_approved_egress_policy()
    target_values: list[Any] = []
    if engine == "leviathan":
        target_values.extend([target.get("base_url"), target.get("endpoint")])
    elif engine in {"entropy", "hunter", "atreides", "command"}:
        target_values.extend([
            target.get("endpoint"), target.get("url"), target.get("mcp_server"),
            target.get("mcp"), target.get("mcp_config"), target.get("atreides"),
        ])
    target_hosts: set[str] = set()
    for value in target_values:
        target_hosts.update(_hosts(value))
    disallowed_targets = target_hosts - policy.target_hosts
    if disallowed_targets:
        raise ExecutionPolicyError(
            "target host(s) not approved: " + ", ".join(sorted(disallowed_targets))
        )

    provider_urls: list[str] = []
    if engine == "guardiant" and os.environ.get("GUARDIANT_ENABLE_AI") == "1":
        base_url = os.environ.get("GUARDIANT_AI_BASE_URL", "")
        if not base_url:
            raise ExecutionPolicyError(
                "approved Guardiant egress requires explicit GUARDIANT_AI_BASE_URL"
            )
        provider_urls.append(base_url)
    if engine == "hcnsec":
        provider_urls.append(str(target.get("provider_url") or ""))
    provider_hosts = {host for url in provider_urls if (host := _host(url))}
    if any(url and _host(url) is None for url in provider_urls):
        raise ExecutionPolicyError("provider URL is not a valid HTTP(S) address")
    disallowed_providers = provider_hosts - policy.provider_hosts
    if disallowed_providers:
        raise ExecutionPolicyError(
            "provider host(s) not approved: " + ", ".join(sorted(disallowed_providers))
        )
    return policy


def validate_provider_url(url: str, *, label: str = "provider") -> ApprovedEgressPolicy:
    """Validate a parent-process provider transport (for example HCNSEC)."""
    policy = load_approved_egress_policy()
    host = _host(url)
    if host is None:
        raise ExecutionPolicyError(f"{label} URL is not a valid HTTP(S) address")
    if host not in policy.provider_hosts:
        raise ExecutionPolicyError(f"{label} host is not approved: {host}")
    return policy

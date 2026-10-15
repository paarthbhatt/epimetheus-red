"""Certificate-transparency subdomain discovery through crt.sh."""
from __future__ import annotations

import httpx

from ._common import host_in_scope, policy_target, record_degraded


async def _get_json(url: str):
    async with httpx.AsyncClient(timeout=10.0, follow_redirects=False) as client:
        response = await client.get(url)
        response.raise_for_status()
        return response.json()


def _entries(payload) -> list[str]:
    if isinstance(payload, dict):
        payload = payload.get("results", payload.get("data", []))
    if not isinstance(payload, list):
        return []
    names: list[str] = []
    for row in payload:
        if isinstance(row, dict):
            value = row.get("name_value", "")
        else:
            value = row if isinstance(row, str) else ""
        names.extend(value.splitlines())
    return names


async def subdomains(domain: str, policy) -> list[str]:
    """Return in-scope names from crt.sh for the policy's exact target domain."""
    target = policy_target(policy)
    requested = domain.strip().lower().rstrip(".").lstrip("*.")
    if not requested or (target is not None and target != requested):
        return []
    if target is None and not host_in_scope(requested, policy):
        return []

    url = f"https://crt.sh/?q=%.{requested}&output=json"
    try:
        payload = await _get_json(url)
    except Exception as exc:  # network and malformed transport failures are degraded, not fatal
        record_degraded(policy, f"crt.sh unavailable: {exc}")
        return []

    result: set[str] = set()
    for name in _entries(payload):
        candidate = name.strip().lower().lstrip("*.").rstrip(".")
        if candidate and host_in_scope(candidate, policy):
            result.add(candidate)
    return sorted(result)

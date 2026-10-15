"""Wayback CDX endpoint discovery."""
from __future__ import annotations

import re
from urllib.parse import urlsplit

import httpx

from ._common import host_in_scope, policy_target, record_degraded


_INTERESTING = re.compile(r"/(?:api(?:/|$)|graphql(?:/|$)|internal(?:/|$)|debug(?:/|$)|admin(?:/|$)|auth(?:/|$))", re.I)
_PATH_ID = re.compile(r"^(?:\d+|[0-9a-f]{8}-[0-9a-f-]{27,}|[0-9a-f]{16,})$", re.I)


async def _get_json(url: str):
    async with httpx.AsyncClient(timeout=10.0, follow_redirects=False) as client:
        response = await client.get(url)
        response.raise_for_status()
        return response.json()


def _original_urls(payload) -> list[str]:
    if isinstance(payload, dict):
        payload = payload.get("results", payload.get("data", []))
    if not isinstance(payload, list):
        return []
    urls: list[str] = []
    for row in payload:
        if isinstance(row, str):
            urls.append(row)
        elif isinstance(row, dict) and isinstance(row.get("original"), str):
            urls.append(row["original"])
        elif isinstance(row, list) and row and isinstance(row[0], str):
            # CDX JSON with fl=original is commonly [["original"], ["https://..."]].
            urls.append(row[0])
    return urls


def _path_is_interesting(path: str) -> bool:
    if _INTERESTING.search(path):
        return True
    return any(_PATH_ID.fullmatch(segment) for segment in path.split("/") if segment)


async def endpoints(domain: str, policy, limit: int = 500) -> list[str]:
    """Return unique, scoped paths from a Wayback CDX query, capped by ``limit``."""
    target = policy_target(policy)
    requested = domain.strip().lower().rstrip(".").lstrip("*.")
    if limit <= 0 or not requested or (target is not None and target != requested):
        return []
    if target is None and not host_in_scope(requested, policy):
        return []

    url = (
        f"https://web.archive.org/cdx/search/cdx?url=*.{requested}/*"
        "&output=json&collapse=urlkey&fl=original"
    )
    try:
        payload = await _get_json(url)
    except Exception as exc:
        record_degraded(policy, f"Wayback CDX unavailable: {exc}")
        return []

    paths: set[str] = set()
    for original in _original_urls(payload):
        parsed = urlsplit(original)
        if parsed.scheme not in {"http", "https"} or not host_in_scope(
            parsed.hostname or "", policy, parsed.scheme
        ):
            continue
        path = parsed.path or "/"
        if not path.startswith("/"):
            path = f"/{path}"
        paths.add(path)

    interesting = sorted(path for path in paths if _path_is_interesting(path))
    ordinary = sorted(paths - set(interesting))
    return (interesting + ordinary)[:limit]

"""Small playbook-local helpers; no network and no stateful abstractions."""
from __future__ import annotations

import json
import re
from typing import Any, Mapping
from urllib.parse import quote, urljoin

from .base import HTTPResponse, PlaybookStep, finding_from_step


def value(ctx: Any, name: str, default: Any = None) -> Any:
    if isinstance(ctx, Mapping):
        return ctx.get(name, default)
    return getattr(ctx, name, default)


def policy_value(ctx: Any, name: str, default: Any = None) -> Any:
    policy = value(ctx, "policy", ctx)
    if isinstance(policy, Mapping):
        return policy.get(name, default)
    return getattr(policy, name, default)


def body(response: HTTPResponse) -> str:
    return response.body or ""


def json_body(response: HTTPResponse) -> Any:
    try:
        return json.loads(body(response))
    except (TypeError, ValueError):
        return None


def has_any(response: HTTPResponse, markers: tuple[str, ...]) -> bool:
    lowered = body(response).lower()
    return any(marker.lower() in lowered for marker in markers)


def url(ctx: Any, path: str = "/") -> str:
    target = str(value(ctx, "target", value(ctx, "endpoint", "")) or "")
    if path.startswith("http://") or path.startswith("https://"):
        return path
    return urljoin(target.rstrip("/") + "/", path.lstrip("/"))


def safe_path(ctx: Any, key: str, default: str) -> str:
    raw = policy_value(ctx, key, default)
    return str(raw or default)


def query_path(ctx: Any, key: str, default: str, parameter: str, value_: str) -> str:
    path = safe_path(ctx, key, default)
    joiner = "&" if "?" in path else "?"
    return f"{path}{joiner}{quote(parameter)}={quote(value_)}"


def builder(
    ctx: Any,
    step: PlaybookStep,
    receipt: dict[str, Any],
    evidence: Any,
    response: HTTPResponse,
    request: dict[str, Any],
    *,
    title: str,
    description: str,
    severity: Any,
    category: str | None = None,
):
    return finding_from_step(
        ctx,
        step,
        receipt,
        title=title,
        description=description,
        evidence={
            "request": request,
            "response": {
                "status": response.status,
                "headers": response.headers,
                "body": evidence,
            },
        },
        severity=severity,
        affected=[request.get("url", "")],
        category=category,
    )


def contains_secret(text: str) -> bool:
    return bool(re.search(r"(?i)(api[_-]?key|secret|password|token|private[_-]?key)", text))

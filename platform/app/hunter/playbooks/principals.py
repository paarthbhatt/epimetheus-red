"""Small normalization helpers for caller-supplied test principals."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Mapping


@dataclass(frozen=True)
class Principal:
    """A named account whose headers may be used by a safe probe."""

    name: str
    headers: dict[str, str] = field(default_factory=dict)


def _value(value: Any, name: str, default: Any = None) -> Any:
    if isinstance(value, Mapping):
        return value.get(name, default)
    return getattr(value, name, default)


def principals(ctx: Any) -> list[Principal]:
    """Read ``policy.principals`` without exposing credential values."""
    policy = _value(ctx, "policy", ctx)
    raw = _value(policy, "principals", []) or []
    result: list[Principal] = []
    for item in raw:
        if isinstance(item, Principal):
            result.append(item)
            continue
        name = str(_value(item, "name", "principal-" + str(len(result) + 1))).strip()
        if not name:
            continue
        headers = _value(item, "headers", {}) or {}
        if not isinstance(headers, Mapping):
            headers = {}
        result.append(Principal(name=name, headers={str(k): str(v) for k, v in headers.items()}))
    return result


def has_two_principals(ctx: Any) -> bool:
    return len(principals(ctx)) >= 2


def principal_headers(ctx: Any, index: int = 0) -> dict[str, str]:
    values = principals(ctx)
    return dict(values[index].headers) if 0 <= index < len(values) else {}

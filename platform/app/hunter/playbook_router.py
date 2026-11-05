"""Select exactly one executable Hunter methodology playbook."""
from __future__ import annotations

import inspect
from collections.abc import Mapping
from typing import Any

from .playbooks import auth_ato, cors, graphql, idor, info_disclosure, logic, ssrf, xss


_ROUTES = {
    "idor": "idor",
    "bola": "idor",
    "authz": "idor",
    "authorization": "idor",
    "auth": "auth_ato",
    "ato": "auth_ato",
    "authentication": "auth_ato",
    "logic": "logic",
    "business_logic": "logic",
    "race": "logic",
    "graphql": "graphql",
    "xss": "xss",
    "injection": "xss",
    "ssrf": "ssrf",
    "info": "info_disclosure",
    "disclosure": "info_disclosure",
    "source_code": "info_disclosure",
    "info_disclosure": "info_disclosure",
    "cors": "cors",
}

_PLAYBOOKS = {
    "idor": idor,
    "auth_ato": auth_ato,
    "logic": logic,
    "graphql": graphql,
    "xss": xss,
    "ssrf": ssrf,
    "info_disclosure": info_disclosure,
    "cors": cors,
}


def _get(ctx: Any, name: str, default: Any = None) -> Any:
    if isinstance(ctx, Mapping):
        return ctx.get(name, default)
    return getattr(ctx, name, default)


def _set(ctx: Any, name: str, value: Any) -> None:
    if isinstance(ctx, dict):
        ctx[name] = value
    else:
        setattr(ctx, name, value)


def _selected(vector: Any) -> list[str]:
    if hasattr(vector, "primary_vector"):
        return [str(vector.primary_vector)]
    if isinstance(vector, Mapping):
        values = vector.get("vectors", vector.get("primary_vector", vector.get("vector", [])))
    else:
        values = vector
    if isinstance(values, (list, tuple, set, frozenset)):
        return [str(value).strip().lower() for value in values if str(value).strip()]
    text = str(values or "").strip().lower()
    return [text] if text else []


def _record(ctx: Any, status: str, **detail: Any) -> None:
    receipts = _get(ctx, "receipts")
    if receipts is None:
        receipts = []
        _set(ctx, "receipts", receipts)
    receipts.append({"receipt_id": f"router-{len(receipts) + 1}", "playbook": "router", "status": status, **detail})


def run(ctx: Any, vector: Any) -> list[Any]:
    """Run the one selected playbook and return only real Finding objects."""
    selected = _selected(vector)
    if len(selected) != 1:
        raise ValueError("Hunter playbook router requires exactly one selected vector")
    canonical = _ROUTES.get(selected[0])
    if canonical is None:
        raise ValueError(f"unknown Hunter playbook vector: {selected[0]}")

    outputs = _get(ctx, "phase_outputs")
    if outputs is None:
        outputs = {}
        _set(ctx, "phase_outputs", outputs)
    outputs["plan"] = {
        "primary_vector": selected[0],
        "vectors": [selected[0]],
        "playbook": canonical,
    }
    _record(ctx, "selected", vector=selected[0], playbook=canonical)
    module = _PLAYBOOKS[canonical]
    handler = getattr(module, "run", None)
    try:
        if callable(handler):
            result = handler(ctx)
        else:
            from app.hunter.playbooks.base import run_steps

            result = run_steps(getattr(module, "STEPS", ()), ctx, playbook=canonical)
        if inspect.isawaitable(result):
            raise RuntimeError("async playbook handlers are not supported by the sync router")
        findings = result if isinstance(result, list) else []
        _record(ctx, "completed", vector=selected[0], playbook=canonical, findings=len(findings))
        return findings
    except Exception as exc:
        _record(ctx, "error", vector=selected[0], playbook=canonical, error=str(exc))
        return []


PLAYBOOKS = dict(_ROUTES)

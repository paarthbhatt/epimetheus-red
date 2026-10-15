"""Methodology hard rules for Hunter findings and campaign plans."""
from __future__ import annotations

import re
from collections.abc import Mapping
from typing import Any

from .receipts import Receipt, ReceiptKind


def _value(item: Any, name: str, default: Any = None) -> Any:
    if isinstance(item, Mapping):
        return item.get(name, default)
    return getattr(item, name, default)


def _finding_id(finding: Any) -> str:
    return str(_value(finding, "finding_id", _value(finding, "id", "")))


def _detail(item: Any) -> Any:
    if isinstance(item, Receipt):
        return item.detail
    return _value(item, "detail", item)


def _receipt_kind(item: Any) -> str | None:
    kind = _value(item, "kind")
    if kind is None:
        return None
    return kind.value if isinstance(kind, ReceiptKind) else str(kind).upper()


def _references_finding(receipt: Any, finding_id: str) -> bool:
    detail = _detail(receipt)
    if isinstance(detail, Mapping):
        return str(detail.get("finding_id", detail.get("id", ""))) == finding_id
    return finding_id in str(detail)


def _mark_needs_review(finding: Any) -> None:
    if isinstance(finding, Mapping):
        try:
            finding["status"] = "needs_review"
        except (KeyError, TypeError):
            pass
        return
    try:
        setattr(finding, "status", "needs_review")
    except (AttributeError, TypeError, ValueError):
        pass


def iron_law(ctx: Any, finding: Any) -> tuple[bool, str]:
    """Require an evidence receipt anchored to this finding's identifier."""
    finding_id = _finding_id(finding)
    if not finding_id:
        return False, "finding has no finding_id for an EVIDENCE anchor"
    for receipt in _value(ctx, "receipts", ()):
        if (
            _receipt_kind(receipt) == ReceiptKind.EVIDENCE.value
            and _references_finding(receipt, finding_id)
        ):
            return True, "evidence receipt present"
    return False, f"{finding_id} requires an EVIDENCE receipt"


def _is_authz_finding(finding: Any) -> bool:
    values = []
    for name in ("category", "finding_type", "type", "class", "kind", "title"):
        value = _value(finding, name)
        if value is not None:
            values.append(str(value).lower())
    context = _value(finding, "context", {})
    if isinstance(context, Mapping):
        values.extend(str(context.get(name, "")).lower() for name in ("category", "type", "class"))
    markers = ("authz", "authorization", "access control", "access_control", "idor", "bola")
    return any(marker in value for value in values for marker in markers)


def _principal(item: Any) -> str:
    principal = _value(item, "principal")
    detail = _detail(item)
    if principal is None and isinstance(detail, Mapping):
        principal = detail.get("principal")
    payload = _value(item, "payload", {})
    if principal is None and isinstance(payload, Mapping):
        principal = payload.get("principal")
    return str(principal).strip() if principal is not None else ""


def two_account(_: Any, finding: Any) -> tuple[bool, str]:
    """Enforce distinct attacker and victim principals for authz findings."""
    if not _is_authz_finding(finding):
        return True, "not an authorization finding"
    principals = {_principal(evidence) for evidence in (_value(finding, "evidence", ()) or ())}
    principals.discard("")
    if len(principals) >= 2:
        return True, "two distinct principals evidenced"
    _mark_needs_review(finding)
    return False, "authz finding downgraded to needs_review: two distinct principals required"


def _vector_names(plan: Any) -> list[str]:
    if isinstance(plan, Mapping):
        for key in ("vectors", "primary_vectors", "primary_vector", "vector"):
            if key in plan:
                value = plan[key]
                if isinstance(value, (list, tuple, set, frozenset)):
                    return [str(item).strip() for item in value if str(item).strip()]
                return _vector_names(value)
        return []
    if isinstance(plan, (list, tuple, set, frozenset)):
        return [str(item).strip() for item in plan if str(item).strip()]
    if plan is None:
        return []
    text = str(plan).strip()
    if not text:
        return []
    return [part.strip() for part in re.split(r"\s*(?:,|;|\+|\band\b)\s*", text, flags=re.I) if part.strip()]


def one_vector(ctx: Any) -> tuple[bool, str]:
    """Require a hunt plan with exactly one named primary vector."""
    outputs = _value(ctx, "phase_outputs", {}) or {}
    plan = None
    if isinstance(outputs, Mapping):
        for key in ("plan", "hunt_plan", "primary_vector", "vectors", "H4-Hunt", "H4"):
            if key in outputs:
                plan = outputs[key]
                break
    vectors = _vector_names(plan)
    if len(vectors) == 1:
        return True, "one primary vector selected"
    if not vectors:
        return False, "plan must name one primary vector"
    return False, "plan must name one primary vector, not multiple"

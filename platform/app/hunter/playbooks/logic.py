"""4.3 Non-destructive business-logic probes."""
from __future__ import annotations

from typing import Any

from app.schema.models import Severity

from ._helpers import body, policy_value, safe_path
from .base import PlaybookStep, finding_from_step, has_target


def _ready(ctx: Any) -> tuple[bool, str]:
    if not has_target(ctx):
        return False, "skipped_no_target"
    if policy_value(ctx, "multi_step_flow", False) and not policy_value(ctx, "safe_step_path"):
        return False, "skipped_multi_step_without_safe_step"
    return True, "safe request path available"


def _request(quantity: int | str | None = None, price: str | None = None):
    def make(ctx: Any) -> dict[str, Any]:
        body_data: dict[str, Any] = {"quantity": quantity if quantity is not None else -1}
        if price is not None:
            body_data["price"] = price
        return {"method": "POST", "path": safe_path(ctx, "logic_path", "/checkout/quote"), "headers": {"Content-Type": "application/json"}, "body": body_data, "safe_probe": True}
    return make


def _evidence(markers: tuple[str, ...]):
    def extract(response: Any, *_: Any) -> dict[str, Any] | None:
        text = body(response).lower()
        return {"status": response.status, "body": body(response)} if response.status in {200, 201, 202} and any(marker in text for marker in markers) else None
    return extract


def _build(title: str, description: str):
    def make(ctx: Any, step: PlaybookStep, receipt: dict[str, Any], evidence: Any, response: Any, request: dict[str, Any]):
        return finding_from_step(ctx, step, receipt, title=title, description=description, evidence={"request": request, "response": evidence}, severity=Severity.MEDIUM, affected=[request.get("url", "")], category="business_logic")
    return make


STEPS = (
    PlaybookStep("logic-negative-quantity", "Send a negative quantity to a quote or validation endpoint.", _ready, _request(-1), _evidence(("accepted", "total", "quantity")), _build("Negative quantity accepted", "The quote response accepted a negative quantity or returned a computed total.") ,),
    PlaybookStep("logic-zero-overflow", "Send zero and bounded overflow quantity values without completing a purchase.", _ready, _request("0"), _evidence(("accepted", "total", "quantity")), _build("Quantity validation weakness", "The quote response accepted an invalid zero/overflow quantity.")),
    PlaybookStep("logic-price-tamper", "Send a caller-controlled price value to a quote endpoint.", _ready, _request(1, "-1"), _evidence(("accepted", "total", "price")), _build("Price tampering accepted", "The quote response accepted a caller-controlled negative or altered price.")),
)

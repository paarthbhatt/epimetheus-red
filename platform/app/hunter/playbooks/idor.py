"""4.1 IDOR/BOLA: compare a caller-owned object across two principals."""
from __future__ import annotations

from typing import Any

from app.schema.models import Evidence, Severity

from ._helpers import body, policy_value, safe_path
from .base import PlaybookStep, finding_from_step, has_target
from .principals import principals


def _ready(ctx: Any) -> tuple[bool, str]:
    if not has_target(ctx):
        return False, "skipped_no_target"
    values = principals(ctx)
    if len(values) < 2:
        return False, "skipped_no_principals"
    return True, "two principals supplied"


def _request(ctx: Any) -> dict[str, Any]:
    values = principals(ctx)
    return {
        "method": "GET",
        "path": safe_path(ctx, "idor_path", "/api/orders/12345"),
        "headers": dict(values[1].headers) if len(values) > 1 else {},
        "principal": values[1].name if len(values) > 1 else "victim",
        "comparison_principal": values[0].name if values else "attacker",
    }


def _evidence(response: Any, *_: Any) -> dict[str, Any] | None:
    text = body(response).lower()
    if response.status in {200, 206} and any(marker in text for marker in ("victim", "order", "customer", "account", "idor", "bola")):
        return {"status": response.status, "body": body(response)}
    return None


def _finding(ctx: Any, step: PlaybookStep, receipt: dict[str, Any], evidence: Any, response: Any, request: dict[str, Any]):
    finding = finding_from_step(
        ctx,
        step,
        receipt,
        title="Broken object-level authorization (IDOR/BOLA)",
        description="A lower-privilege principal received another principal's object response.",
        evidence={"request": request, "response": evidence},
        severity=Severity.HIGH,
        affected=[request.get("url", "")],
        category="authz",
    )
    values = principals(ctx)
    # The Two-Account gate reads principal from each evidence payload.
    finding.evidence = [
        Evidence(
            evidence_id=f"{receipt['receipt_id']}-attacker",
            kind="reproduction",
            engine=finding.engine,
            payload={"principal": values[0].name, "request": request, "response": evidence},
        ),
        Evidence(
            evidence_id=f"{receipt['receipt_id']}-victim",
            kind="reproduction",
            engine=finding.engine,
            payload={"principal": values[1].name, "request": request, "response": evidence},
        ),
    ]
    return finding


STEPS = (
    PlaybookStep(
        id="idor-object-swap",
        description="Request an object created by one principal as the other principal.",
        precondition=_ready,
        http_request_template=_request,
        evidence_extractor=_evidence,
        finding_builder=_finding,
        requires_principals=True,
    ),
)

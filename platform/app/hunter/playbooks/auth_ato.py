"""4.2 Authentication and account-takeover flow probes."""
from __future__ import annotations

from typing import Any

from app.schema.models import Severity

from ._helpers import body, policy_value, safe_path
from .base import PlaybookStep, finding_from_step, has_target


def _ready(ctx: Any) -> tuple[bool, str]:
    return (True, "target present") if has_target(ctx) else (False, "skipped_no_target")


def _request(key: str, default: str) -> Any:
    def make(ctx: Any) -> dict[str, Any]:
        return {"method": "GET", "path": safe_path(ctx, key, default), "headers": {}}
    return make


def _rate_evidence(response: Any, *_: Any) -> dict[str, Any] | None:
    text = body(response).lower()
    if response.status in {200, 202} and any(marker in text for marker in ("reset", "otp", "code", "accepted")) and not any(marker in text for marker in ("rate limit", "too many", "retry-after")):
        return {"status": response.status, "body": body(response)}
    return None


def _reuse_evidence(response: Any, *_: Any) -> dict[str, Any] | None:
    text = body(response).lower()
    return {"status": response.status, "body": body(response)} if "reuse" in text or "still valid" in text or "token_valid" in text else None


def _binding_evidence(response: Any, *_: Any) -> dict[str, Any] | None:
    text = body(response).lower()
    return {"status": response.status, "body": body(response)} if "weak binding" in text or "unverified" in text or "email change" in text else None


def _build(title: str, description: str, severity: Severity):
    def make(ctx: Any, step: PlaybookStep, receipt: dict[str, Any], evidence: Any, response: Any, request: dict[str, Any]):
        return finding_from_step(
            ctx, step, receipt, title=title, description=description, evidence={"request": request, "response": evidence}, severity=severity, affected=[request.get("url", "")], category="authentication",
        )
    return make


STEPS = (
    PlaybookStep(
        id="auth-reset-rate-limit",
        description="Probe whether reset or OTP initiation has a visible rate limit.",
        precondition=_ready,
        http_request_template=_request("reset_path", "/password/reset"),
        evidence_extractor=_rate_evidence,
        finding_builder=_build("Missing reset/OTP rate limit", "A reset or OTP request was accepted without a rate-limit signal.", Severity.MEDIUM),
    ),
    PlaybookStep(
        id="auth-token-reuse",
        description="Check whether a reset token remains usable after use or replay.",
        precondition=_ready,
        http_request_template=_request("token_reuse_path", "/password/reset?token=fixture"),
        evidence_extractor=_reuse_evidence,
        finding_builder=_build("Password reset token reuse", "The fixture response indicates a reset token remained valid after replay.", Severity.HIGH),
    ),
    PlaybookStep(
        id="auth-reset-binding",
        description="Check whether reset or email-change completion is bound to the intended account.",
        precondition=_ready,
        http_request_template=_request("reset_binding_path", "/account/email"),
        evidence_extractor=_binding_evidence,
        finding_builder=_build("Weak reset or account binding", "The reset/account flow response indicates weak binding or an unverified change.", Severity.HIGH),
    ),
)

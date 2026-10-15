"""4.8 credentialed CORS reflection checks."""
from __future__ import annotations

from typing import Any

from app.schema.models import Severity

from ._helpers import body, policy_value, safe_path
from .base import PlaybookStep, finding_from_step, has_target
from .principals import principals


def _ready(ctx: Any) -> tuple[bool, str]:
    if not has_target(ctx):
        return False, "skipped_no_target"
    if not principals(ctx):
        return False, "skipped_no_principals"
    return True, "credential principal supplied"


def _request(ctx: Any) -> dict[str, Any]:
    values = principals(ctx)
    headers = {"Origin": "https://evil.example", **values[0].headers}
    return {"method": "GET", "path": safe_path(ctx, "cors_path", "/"), "headers": headers, "with_credentials": True, "safe": True}


def _evidence(response: Any, request: dict[str, Any], _: Any) -> dict[str, Any] | None:
    headers = {str(key).lower(): str(value) for key, value in (response.headers or {}).items()}
    acao = headers.get("access-control-allow-origin", "")
    acac = headers.get("access-control-allow-credentials", "").lower()
    sensitive = any(marker in body(response).lower() for marker in ("email", "profile", "account", "secret", "token"))
    if acao in {"*", "https://evil.example"} and acac == "true" and sensitive:
        return {"status": response.status, "headers": headers, "body": body(response), "origin": "https://evil.example"}
    return None


def _finding(ctx: Any, step: PlaybookStep, receipt: dict[str, Any], evidence: Any, response: Any, request: dict[str, Any]):
    return finding_from_step(ctx, step, receipt, title="Credentialed CORS origin reflection", description="The target reflected an attacker origin with credentials and sensitive response data.", evidence={"request": request, "response": evidence}, severity=Severity.HIGH, affected=[request.get("url", "")], category="cors")


STEPS = (
    PlaybookStep("cors-credential-reflection", "Send Origin: https://evil.example with a supplied session principal.", _ready, _request, _evidence, _finding),
)

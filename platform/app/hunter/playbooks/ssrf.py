"""4.6 SSRF input probes using only a caller-provided canary."""
from __future__ import annotations

from typing import Any
from urllib.parse import quote

from app.schema.models import Severity

from ._helpers import body, policy_value, safe_path
from .base import PlaybookStep, finding_from_step, has_target


def _canary(ctx: Any) -> str:
    return str(policy_value(ctx, "ssrf_canary", "") or "")


def _ready(ctx: Any) -> tuple[bool, str]:
    if not has_target(ctx):
        return False, "skipped_no_target"
    return (True, "caller supplied SSRF canary") if _canary(ctx) else (False, "skipped_no_canary")


def _request(ctx: Any) -> dict[str, Any]:
    path = safe_path(ctx, "ssrf_path", "/fetch")
    joiner = "&" if "?" in path else "?"
    return {"method": "GET", "path": f"{path}{joiner}url={quote(_canary(ctx), safe='')}", "safe": True}


def _extract(response: Any, request: dict[str, Any], ctx: Any) -> dict[str, Any] | None:
    text = body(response).lower()
    canary = _canary(ctx).lower()
    if response.status in range(200, 300) and ("ssrf" in text or "fetched" in text or (canary and canary in text)):
        return {"status": response.status, "body": body(response)}
    return None


def _finding(ctx: Any, step: PlaybookStep, receipt: dict[str, Any], evidence: Any, *_: Any):
    return finding_from_step(ctx, step, receipt, title="Potential server-side request forgery", description="A target URL parameter returned evidence consistent with a server-side fetch.", evidence=evidence, severity=Severity.HIGH, category="ssrf")


STEPS = (
    PlaybookStep("ssrf-canary-url", "Send the caller's canary as a URL parameter; do not fetch it locally.", _ready, _request, _extract, _finding),
)

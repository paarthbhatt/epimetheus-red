"""4.7 public information-disclosure checks; GET only and bounded bodies."""
from __future__ import annotations

from typing import Any

from app.schema.models import Severity

from ._helpers import body, contains_secret, safe_path
from .base import PlaybookStep, finding_from_step, has_target


def _ready(ctx: Any) -> tuple[bool, str]:
    return (True, "target present") if has_target(ctx) else (False, "skipped_no_target")


def _request(path: str):
    def build(ctx: Any) -> dict[str, Any]:
        return {"method": "GET", "path": safe_path(ctx, "info_path", path), "safe": True}

    return build


def _evidence(markers: tuple[str, ...]):
    def extract(response: Any, *_: Any) -> dict[str, Any] | None:
        text = body(response)
        lowered = text.lower()
        if response.status == 200 and (any(marker in lowered for marker in markers) or contains_secret(text)):
            return {"status": response.status, "body": text}
        return None

    return extract


def _build(title: str, description: str):
    def build(ctx: Any, step: PlaybookStep, receipt: dict[str, Any], evidence: Any, response: Any, request: dict[str, Any]):
        return finding_from_step(ctx, step, receipt, title=title, description=description, evidence={"request": request, "response": evidence}, severity=Severity.HIGH, affected=[request.get("url", "")], category="information_disclosure")
    return build


STEPS = (
    PlaybookStep("info-git-head", "Request exposed Git metadata without downloading a repository.", _ready, _request("/.git/HEAD"), _evidence(("ref: refs/", "refs/heads")), _build("Exposed Git metadata", "A public Git metadata endpoint returned repository information.")),
    PlaybookStep("info-env", "Request an environment file and retain only redacted evidence.", _ready, _request("/.env"), _evidence(("api_key", "database_url", "secret", "password")), _build("Exposed environment configuration", "A public environment-style endpoint returned sensitive configuration markers.")),
    PlaybookStep("info-source-map", "Request a likely source map or backup extension.", _ready, _request("/static/app.js.map"), _evidence(("sources", "sourceRoot", "webpack")), _build("Exposed source map or backup material", "A public source-map or backup response exposed source metadata.")),
    PlaybookStep("info-verbose-error", "Request a safe documentation/error path for verbose diagnostics.", _ready, _request("/api-docs"), _evidence(("stack trace", "traceback", "swagger", "openapi")), _build("Verbose API or source disclosure", "A public documentation/error response exposed internal implementation detail.")),
)

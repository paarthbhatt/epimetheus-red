"""4.4 bounded GraphQL introspection, batching, and field-authz probes."""
from __future__ import annotations

from typing import Any, Mapping

from .base import PlaybookStep, finding_from_step, run_steps
from .principals import principals


def _policy(ctx: Any, name: str, default: Any = None) -> Any:
    policy = getattr(ctx, "policy", ctx)
    return policy.get(name, default) if isinstance(policy, Mapping) else getattr(policy, name, default)


def _graphql_url(ctx: Any) -> str:
    explicit = _policy(ctx, "graphql_endpoint")
    if explicit:
        return str(explicit)
    surface = getattr(ctx, "surface", {}) or {}
    endpoints = surface.get("endpoints", []) if isinstance(surface, Mapping) else getattr(surface, "endpoints", [])
    for endpoint in endpoints or []:
        value = endpoint if isinstance(endpoint, str) else endpoint.get("url", endpoint.get("route", ""))
        if "graphql" in str(value).lower():
            return str(value)
    target = getattr(ctx, "target", getattr(ctx, "endpoint", ""))
    return str(target) if "graphql" in str(target).lower() else ""


def _ready(ctx: Any) -> tuple[bool, str]:
    return (True, "graphql endpoint found") if _graphql_url(ctx) else (False, "skipped_no_graphql_endpoint")


def _request(query: str):
    def build(ctx: Any) -> dict[str, Any]:
        return {
            "method": "POST",
            "url": _graphql_url(ctx),
            "headers": {"Content-Type": "application/json"},
            "body": {"query": query},
            "safe": True,
        }

    return build


def _response_marker(markers: tuple[str, ...]):
    def extract(response: Any, request: dict[str, Any], _: Any) -> dict[str, Any] | None:
        body = str(getattr(response, "body", ""))
        if int(getattr(response, "status", 0)) in range(200, 300) and any(marker.lower() in body.lower() for marker in markers):
            return {"request": request, "response": {"status": response.status, "body": body}}
        return None

    return extract


def _build(title: str, description: str, category: str | None = None):
    def build(ctx: Any, step: PlaybookStep, receipt: dict[str, Any], evidence: dict[str, Any], *_: Any):
        return finding_from_step(ctx, step, receipt, title=title, description=description, evidence=evidence, category=category)

    return build


STEPS = (
    PlaybookStep(
        id="graphql-introspection",
        description="Ask whether GraphQL schema introspection is enabled.",
        precondition=_ready,
        http_request_template=_request("{__schema{types{name fields{name}}}}"),
        evidence_extractor=_response_marker(("__schema", "types", "fields")),
        finding_builder=_build("GraphQL introspection is enabled", "The GraphQL endpoint returned schema introspection data."),
    ),
    PlaybookStep(
        id="graphql-batching",
        description="Send a small bounded batch to check batching controls, never a denial-of-service volume.",
        precondition=_ready,
        http_request_template=_request("[{ user(id: 1) { id } }, { user(id: 2) { id } }]"),
        evidence_extractor=_response_marker(("batch", "data", "user")),
        finding_builder=_build("GraphQL batching is accepted", "The endpoint accepted a bounded batch-shaped request."),
    ),
    PlaybookStep(
        id="graphql-field-authz-alias",
        description="Use an alias to request a protected field as the lower-privilege principal.",
        precondition=lambda ctx: (_ready(ctx)[0] and len(principals(ctx)) >= 2, "skipped_no_principals"),
        http_request_template=_request("{admin: adminDashboard { users { email } }}"),
        evidence_extractor=_response_marker(("adminDashboard", "email", "admin")),
        finding_builder=_build("GraphQL field-level authorization bypass", "A lower-privilege principal received a protected GraphQL field.", "authz"),
        requires_principals=True,
    ),
)


def run(ctx: Any) -> list[Any]:
    return run_steps(STEPS, ctx, playbook="graphql")

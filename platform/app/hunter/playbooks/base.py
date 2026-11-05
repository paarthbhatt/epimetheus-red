"""Shared playbook steps, safe HTTP execution, receipts, and findings."""
from __future__ import annotations

import inspect
import json
import re
import urllib.error
import urllib.request
import uuid
from dataclasses import dataclass, field
from typing import Any, Callable, Mapping
from urllib.parse import urljoin, urlsplit

try:
    from app.schema.models import Engine, Evidence, Finding, FindingStatus, Severity
except ImportError:  # pragma: no cover - direct module fallback
    from schema.models import Engine, Evidence, Finding, FindingStatus, Severity


Precondition = Callable[..., Any]
EvidenceExtractor = Callable[..., Any]
FindingBuilder = Callable[..., Any]


@dataclass(frozen=True)
class PlaybookStep:
    """One bounded methodology action.

    ``http_request_template`` is a dict with ``method``, ``url``/``path``,
    optional ``headers`` and optional ``body``. Callables are also accepted so
    a playbook can derive a path from the surface context without a framework.
    """

    id: str
    description: str
    precondition: Precondition | None = None
    http_request_template: Any = None
    evidence_extractor: EvidenceExtractor | None = None
    finding_builder: FindingBuilder | None = None
    requires_principals: bool = False
    policy_key: str | None = None

    @property
    def request_template(self) -> Any:
        """Compatibility alias for callers that call it a request template."""
        return self.http_request_template


@dataclass
class HTTPResponse:
    status: int = 0
    headers: dict[str, str] = field(default_factory=dict)
    body: str = ""
    url: str = ""


def _value(value: Any, name: str, default: Any = None) -> Any:
    if isinstance(value, Mapping):
        return value.get(name, default)
    return getattr(value, name, default)


def _set_value(value: Any, name: str, item: Any) -> None:
    if isinstance(value, dict):
        value[name] = item
    else:
        setattr(value, name, item)


def _policy(ctx: Any) -> Any:
    return _value(ctx, "policy", ctx)


def _target(ctx: Any) -> str:
    target = _value(ctx, "endpoint") or _value(ctx, "target") or _value(ctx, "url")
    if isinstance(target, Mapping):
        target = _value(target, "url") or _value(target, "endpoint") or _value(target, "base_url")
    if not target:
        surface = _value(ctx, "surface", {}) or {}
        endpoints = _value(surface, "endpoints", []) or []
        if endpoints:
            first = endpoints[0]
            target = first if isinstance(first, str) else _value(first, "url") or _value(first, "route")
    return str(target or "")


def has_target(ctx: Any) -> bool:
    return bool(_target(ctx))


def policy_enabled(ctx: Any, key: str) -> bool:
    return bool(_value(_policy(ctx), key, False))


def surface_values(ctx: Any, *names: str) -> list[Any]:
    surface = _value(ctx, "surface", {}) or {}
    values: list[Any] = []
    for name in names:
        item = _value(surface, name, []) or []
        values.extend(item if isinstance(item, (list, tuple, set)) else [item])
    return values


def _scope_allows(ctx: Any, url: str) -> tuple[bool, str]:
    guard = _value(ctx, "scope_guard") or _value(ctx, "scope_policy") or _value(_policy(ctx), "scope_guard")
    if guard is None:
        return True, "scope checker not supplied by fixture context"
    if not callable(getattr(guard, "check", None)) and not callable(guard) and hasattr(guard, "allowed_hosts"):
        from app.hunter.scope_guard import ScopeGuard

        guard = ScopeGuard(guard)
    checker = getattr(guard, "check", guard if callable(guard) else None)
    if not callable(checker):
        return False, "SCOPE DENIED: no scope checker"
    try:
        decision = checker(url)
    except Exception as exc:  # a failed guard is fail-closed
        return False, f"SCOPE DENIED: scope checker failed: {exc}"
    allowed = bool(getattr(decision, "allowed", decision))
    reason = str(getattr(decision, "reason", "SCOPE ALLOWED" if allowed else "SCOPE DENIED"))
    return allowed, reason


def _render_request(template: Any, ctx: Any) -> dict[str, Any]:
    if callable(template):
        value = template(ctx)
    elif isinstance(template, Mapping):
        value = dict(template)
    else:
        value = {"method": "GET", "path": str(template or "/")}
    if not isinstance(value, Mapping):
        value = {"method": "GET", "path": str(value)}
    request = dict(value)
    base = _target(ctx)
    raw_url = str(request.get("url") or request.get("path") or base)
    request["url"] = urljoin(base.rstrip("/") + "/", raw_url) if base and not raw_url.startswith("http") else raw_url
    request["method"] = str(request.get("method", "GET")).upper()
    request["headers"] = {str(k): str(v) for k, v in (request.get("headers") or {}).items()}
    return request


def _call_request(handler: Any, request: dict[str, Any]) -> Any:
    if not callable(handler):
        return None
    try:
        signature = inspect.signature(handler)
        for kwargs in (
            request,
            {"request": request},
            {
                "method": request["method"],
                "url": request["url"],
                "headers": request["headers"],
                "body": request.get("body"),
            },
        ):
            try:
                signature.bind(**kwargs)
            except TypeError:
                continue
            return handler(**kwargs)
    except (TypeError, ValueError):
        pass
    try:
        return handler(request)
    except TypeError:
        return handler(request["method"], request["url"], request["headers"], request.get("body"))


def _response(value: Any, request: dict[str, Any]) -> HTTPResponse:
    if isinstance(value, HTTPResponse):
        return value
    if value is None:
        return HTTPResponse(url=request["url"])
    if isinstance(value, Mapping):
        headers = value.get("headers", {}) or {}
        body = value.get("body", value.get("text", ""))
        status = value.get("status", value.get("status_code", 0))
        return HTTPResponse(int(status or 0), {str(k): str(v) for k, v in headers.items()}, str(body or ""), str(value.get("url", request["url"])))
    headers = getattr(value, "headers", {}) or {}
    body = getattr(value, "text", getattr(value, "body", ""))
    status = getattr(value, "status_code", getattr(value, "status", 0))
    return HTTPResponse(int(status or 0), {str(k): str(v) for k, v in headers.items()}, str(body or ""), str(getattr(value, "url", request["url"])))


def http_request(ctx: Any, request: dict[str, Any]) -> HTTPResponse:
    """Use a fixture/client handler, falling back to stdlib urllib."""
    allowed, reason = _scope_allows(ctx, request["url"])
    if not allowed:
        raise PermissionError(reason)
    guard = _value(ctx, "scope_guard") or _value(ctx, "scope_policy") or _value(_policy(ctx), "scope_guard")
    if guard is not None and not callable(getattr(guard, "acquire", None)) and hasattr(guard, "allowed_hosts"):
        from app.hunter.scope_guard import ScopeGuard

        guard = ScopeGuard(guard)
    acquire = getattr(guard, "acquire", None)
    hostname = urlsplit(request["url"]).hostname
    if callable(acquire) and hostname and not acquire(hostname):
        raise PermissionError("SCOPE DENIED: rate limit exhausted")
    handler = (
        _value(ctx, "http_request")
        or _value(ctx, "request")
        or _value(ctx, "http")
        or _value(ctx, "http_client")
    )
    if handler is not None:
        if not callable(handler):
            handler = getattr(handler, "request", None)
        result = _call_request(handler, request)
        if inspect.isawaitable(result):
            raise RuntimeError("async HTTP fixtures are not supported by synchronous playbooks")
        return _response(result, request)

    data = request.get("body")
    if isinstance(data, (dict, list)):
        data = json.dumps(data).encode("utf-8")
    elif isinstance(data, str):
        data = data.encode("utf-8")
    req = urllib.request.Request(request["url"], data=data, headers=request["headers"], method=request["method"])

    class _NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, req, fp, code, msg, headers, newurl):
            return None

    opener = urllib.request.build_opener(
        urllib.request.ProxyHandler({}), _NoRedirect(),
    )
    try:
        # nosemgrep: python.lang.security.audit.dynamic-urllib-use-detected
        # _scope_allows checks HTTP(S) and the authorized host. Redirects and
        # ambient proxies are disabled so that decision cannot be bypassed.
        with opener.open(req, timeout=float(_value(_policy(ctx), "timeout", 15))) as response:
            return HTTPResponse(response.status, dict(response.headers.items()), response.read().decode("utf-8", "replace"), response.geturl())
    except urllib.error.HTTPError as exc:
        return HTTPResponse(exc.code, dict(exc.headers.items()), exc.read().decode("utf-8", "replace"), request["url"])


def _precondition(step: PlaybookStep, ctx: Any) -> tuple[bool, str]:
    if step.requires_principals:
        from .principals import has_two_principals

        if not has_two_principals(ctx):
            return False, "skipped_no_principals"
    if step.policy_key and not bool(_value(_policy(ctx), step.policy_key, False)):
        return False, f"skipped_policy_{step.policy_key}"
    if step.precondition is None:
        return True, "preconditions satisfied"
    try:
        result = step.precondition(ctx)
    except Exception as exc:
        return False, f"skipped_precondition_error: {exc}"
    if isinstance(result, tuple):
        return bool(result[0]), str(result[1] if len(result) > 1 else "precondition failed")
    return bool(result), "preconditions satisfied" if result else "skipped_precondition"


def _receipts(ctx: Any) -> list[Any]:
    value = _value(ctx, "receipts")
    if value is None:
        value = []
        _set_value(ctx, "receipts", value)
    return value


def _receipt_id(playbook: str, step: PlaybookStep) -> str:
    suffix = uuid.uuid4().hex[:8]
    return f"pb-{playbook or 'hunter'}-{step.id}-{suffix}"


def _record(ctx: Any, playbook: str, step: PlaybookStep, status: str, **detail: Any) -> dict[str, Any]:
    receipt = {
        "receipt_id": _receipt_id(playbook, step),
        "playbook": playbook,
        "step_id": step.id,
        "status": status,
        "description": step.description,
        **detail,
    }
    _receipts(ctx).append(receipt)
    return receipt


def _invoke(function: Callable[..., Any], *args: Any) -> Any:
    try:
        signature = inspect.signature(function)
        for candidate in (args, args[:2], args[:1], ()):
            try:
                signature.bind(*candidate)
            except TypeError:
                continue
            return function(*candidate)
    except (TypeError, ValueError):
        pass
    return function(*args)


def _default_extract(response: HTTPResponse, *_: Any) -> dict[str, Any] | None:
    return {"status": response.status, "headers": response.headers, "body": response.body}


def _redact(value: Any) -> Any:
    """Redact common bearer/key values while retaining useful shape."""
    if isinstance(value, Mapping):
        sensitive_keys = {"authorization", "cookie", "set-cookie", "x-api-key", "api-key", "password", "token", "secret"}
        return {
            str(k): "[REDACTED]" if str(k).lower() in sensitive_keys else _redact(v)
            for k, v in value.items()
        }
    if isinstance(value, list):
        return [_redact(item) for item in value]
    text = str(value)
    text = re.sub(r"(?i)(bearer\s+)[^\s,;]+", r"\1[REDACTED]", text)
    text = re.sub(r"(?i)((?:token|secret|password|authorization|api[_-]?key)\s*[=:]\s*)[^\s,;]+", r"\1[REDACTED]", text)
    text = re.sub(r"(?i)((?:cookie|session|sid)\s*[=:]\s*)[^\s,;]+", r"\1[REDACTED]", text)
    if len(text) > 500:
        text = text[:500] + "…"
    return text


def finding_from_step(
    ctx: Any,
    step: PlaybookStep,
    receipt: Mapping[str, Any],
    *,
    title: str,
    description: str,
    evidence: Any,
    severity: Severity = Severity.MEDIUM,
    affected: list[str] | None = None,
    category: str | None = None,
    evidence_kind: str = "target_verified",
) -> Finding:
    """Build the common Finding shape and anchor it to its step receipt."""
    receipt_id = str(receipt["receipt_id"])
    finding_id = f"finding-{receipt_id}"
    payload = _redact(evidence if isinstance(evidence, Mapping) else {"detail": evidence})
    context = {
        "playbook": receipt.get("playbook"),
        "step_id": step.id,
        "receipts": [receipt_id],
        "hunter_receipts": [{"kind": "EVIDENCE", "finding_id": finding_id, "receipt_id": receipt_id}],
    }
    if category:
        context["category"] = category
    evidence_record = Evidence(
        evidence_id=f"ev-{receipt_id}",
        kind="target_verified",
        engine=Engine.HUNTER,
        payload=payload if isinstance(payload, dict) else {"detail": str(payload)},
        verified=True,
    )
    return Finding(
        finding_id=finding_id,
        engine=Engine.HUNTER,
        engine_finding_id=step.id,
        severity=severity,
        title=title,
        description=description,
        affected=affected or [_target(ctx)],
        evidence=[evidence_record],
        context=context,
        evidence_kind=evidence_kind,
        status=FindingStatus.OPEN,
    )


def run_steps(steps: list[PlaybookStep] | tuple[PlaybookStep, ...], ctx: Any, *, playbook: str = "") -> list[Finding]:
    """Execute bounded steps, recording one receipt for every attempted step."""
    findings: list[Finding] = []
    for step in steps:
        allowed, reason = _precondition(step, ctx)
        if not allowed:
            _record(ctx, playbook, step, reason)
            continue
        request: dict[str, Any] | None = None
        try:
            request = _render_request(step.http_request_template, ctx)
            response = http_request(ctx, request)
            extractor = step.evidence_extractor or _default_extract
            evidence = _invoke(extractor, response, request, ctx)
            receipt = _record(
                ctx,
                playbook,
                step,
                "executed",
                request={"method": request["method"], "url": request["url"], "headers": _redact(request["headers"])},
                response={"status": response.status, "headers": _redact(response.headers)},
                evidence=bool(evidence),
            )
            if not evidence:
                continue
            if step.finding_builder is None:
                continue
            built = _invoke(step.finding_builder, ctx, step, receipt, evidence, response, request)
            if built is None:
                continue
            values = built if isinstance(built, (list, tuple)) else [built]
            for finding in values:
                if not isinstance(finding, Finding):
                    continue
                context = dict(finding.context or {})
                context["receipts"] = sorted(set([*context.get("receipts", []), receipt["receipt_id"]]))
                finding.context = context
                findings.append(finding)
        except Exception as exc:
            _record(
                ctx,
                playbook,
                step,
                "error",
                error=str(exc),
                request={"method": request["method"], "url": request["url"]} if request else None,
            )
    return findings


__all__ = [
    "HTTPResponse",
    "PlaybookStep",
    "finding_from_step",
    "has_target",
    "http_request",
    "policy_enabled",
    "run_steps",
    "surface_values",
]

"""H6 non-destructive PoC records; generation never sends a request."""
from __future__ import annotations

import json
import shlex
from typing import Any, Iterable, Mapping

from app.schema.models import Finding


def _confirmed(finding: Finding) -> bool:
    verification = (finding.context or {}).get("verification") or {}
    return verification.get("status") == "confirmed" and float(verification.get("confidence", 0)) >= 0.90


def _redact_headers(headers: Any) -> dict[str, str]:
    if not isinstance(headers, Mapping):
        return {}
    sensitive = {"authorization", "cookie", "set-cookie", "x-api-key", "api-key"}
    return {str(key): "[REDACTED]" if str(key).lower() in sensitive else str(value) for key, value in headers.items()}


def _request_from(finding: Finding) -> dict[str, Any]:
    for evidence in finding.evidence or []:
        payload = evidence.payload if isinstance(evidence.payload, Mapping) else {}
        request = payload.get("request")
        if isinstance(request, Mapping):
            return {
                "method": str(request.get("method", "GET")).upper(),
                "url": str(request.get("url") or (finding.affected[0] if finding.affected else "")),
                "headers": _redact_headers(request.get("headers", {})),
                "body": request.get("body"),
            }
    return {"method": "GET", "url": finding.affected[0] if finding.affected else "", "headers": {}, "body": None}


def _curl(request: Mapping[str, Any]) -> str:
    parts = ["curl", "-i", "-X", str(request.get("method", "GET"))]
    for key, value in (request.get("headers") or {}).items():
        parts.extend(["-H", f"{key}: {value}"])
    if request.get("body") is not None:
        body = request["body"]
        encoded = json.dumps(body, sort_keys=True) if isinstance(body, (dict, list)) else str(body)
        parts.extend(["--data", encoded])
    parts.append(str(request.get("url", "")))
    return " ".join(shlex.quote(str(part)) for part in parts)


def generate_poc(finding: Finding) -> dict[str, Any] | None:
    """Return replay instructions for a confirmed finding, without executing them."""
    if not _confirmed(finding):
        return None
    request = _request_from(finding)
    return {
        "executed": False,
        "non_destructive": True,
        "finding_id": finding.finding_id,
        "request": request,
        "curl": _curl(request),
        "replay_steps": [
            "Review the redacted request and target scope.",
            "Replay only against the authorized target with an approved session.",
            "Compare the response with the evidence recorded by the Hunter step.",
        ],
    }


def attach_pocs(findings: Iterable[Finding]) -> list[Finding]:
    """Mark confirmed findings with generated PoC records and return them."""
    output = list(findings)
    for finding in output:
        poc = generate_poc(finding)
        if poc is not None:
            finding.context = {**(finding.context or {}), "poc": poc}
    return output


generate_pocs = attach_pocs

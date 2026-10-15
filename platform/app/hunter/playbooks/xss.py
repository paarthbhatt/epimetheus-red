"""4.5 XSS hand-off to the installed/registered dalfox adapter."""
from __future__ import annotations

import importlib
import inspect
from typing import Any

from app.schema.models import Engine, Evidence, Finding, FindingStatus, Severity

from ._helpers import policy_value, value
from .base import PlaybookStep, has_target


def _receipt(ctx: Any, status: str, detail: dict[str, Any] | None = None) -> dict[str, Any]:
    receipts = value(ctx, "receipts")
    if receipts is None:
        receipts = []
        if isinstance(ctx, dict):
            ctx["receipts"] = receipts
        else:
            setattr(ctx, "receipts", receipts)
    item = {"receipt_id": "pb-xss-dalfox-" + str(len(receipts) + 1), "playbook": "xss", "step_id": "xss-dalfox", "status": status, **(detail or {})}
    receipts.append(item)
    return item


def _adapter(ctx: Any) -> Any:
    supplied = value(ctx, "dalfox") or value(ctx, "dalfox_adapter")
    if supplied is not None:
        return supplied
    try:
        return importlib.import_module("app.hunter.adapters.dalfox")
    except ImportError:
        return None


def run(ctx: Any) -> list[Finding]:
    if not has_target(ctx):
        _receipt(ctx, "skipped_no_target")
        return []
    if not bool(policy_value(ctx, "xss_probe", False)):
        _receipt(ctx, "skipped_policy_xss_probe")
        return []
    adapter = _adapter(ctx)
    if adapter is None:
        _receipt(ctx, "skipped_adapter_unavailable")
        return []
    handler = adapter if callable(adapter) else next((getattr(adapter, name, None) for name in ("scan", "probe", "run") if callable(getattr(adapter, name, None))), None)
    if handler is None:
        _receipt(ctx, "skipped_adapter_unavailable")
        return []
    target = value(ctx, "target", value(ctx, "endpoint", ""))
    try:
        try:
            result = handler(target, ctx)
        except TypeError:
            result = handler(target)
        if inspect.isawaitable(result):
            raise RuntimeError("async dalfox adapter cannot be used by synchronous playbook router")
        findings = result if isinstance(result, list) else []
    except Exception as exc:
        _receipt(ctx, "error", {"error": str(exc)})
        return []
    receipt = _receipt(ctx, "executed", {"findings": len(findings)})
    for finding in findings:
        if not isinstance(finding, Finding):
            continue
        finding.context = {
            **(finding.context or {}),
            "receipts": [receipt["receipt_id"]],
            "hunter_receipts": [{"kind": "EVIDENCE", "finding_id": finding.finding_id, "receipt_id": receipt["receipt_id"]}],
            "playbook": "xss",
        }
        if not finding.evidence:
            finding.evidence = [Evidence(evidence_id=receipt["receipt_id"], kind="scan_output", engine=Engine.HUNTER, payload={"source": "dalfox"})]
    return [finding for finding in findings if isinstance(finding, Finding)]


STEPS = (
    PlaybookStep(
        id="xss-dalfox",
        description="Delegate an explicitly enabled XSS probe to dalfox.",
        policy_key="xss_probe",
    ),
)

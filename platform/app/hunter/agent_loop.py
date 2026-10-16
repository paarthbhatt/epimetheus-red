"""Bounded, scope-guarded ReAct reasoning for one Hunter phase."""
from __future__ import annotations

import importlib
import inspect
import json
import re
from dataclasses import dataclass
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Mapping
from urllib.parse import urlsplit

from .plan import HuntPlan
from .prompts import render_cycle_prompt

MAX_CYCLES_PER_PHASE = 25
_METHODOLOGY = Path(__file__).with_name("methodology") / "METHODOLOGY.md"
_HEADINGS = re.compile(r"^## PHASE (\d+)\b", re.MULTILINE)
_TARGET_KEYS = frozenset({"url", "urls", "target", "targets", "endpoint", "endpoints", "uri"})
class LoopLimitError(RuntimeError):
    pass


class ScopeDeniedError(RuntimeError):
    """Raised when a URL fails Hunter's hard scope guard."""


@dataclass(frozen=True)
class CycleResult:
    done: bool
    action: str
    tool: str | None = None
    result: Any = None
    receipt: Any = None
    phase_output: dict[str, Any] | None = None
    scope_allowed: bool | None = None
    error: str | None = None

    @property
    def tool_result(self) -> Any:
        return self.result
def _load_w2a() -> Any:
    try:
        importlib.import_module("app.hunter.state_machine")
        return importlib.import_module("app.hunter.receipts")
    except ImportError as exc:
        raise RuntimeError(
            "Hunter agent loop requires Wave 2a (state_machine.py/receipts.py); W2a is pending."
        ) from exc
def methodology_excerpt(phase: str) -> str:
    number_match = re.search(r"(?:H|PHASE\s*)(\d+)", str(phase).upper())
    wanted = int(number_match.group(1)) if number_match else 2
    text = _METHODOLOGY.read_text(encoding="utf-8")
    headings = list(_HEADINGS.finditer(text))
    for index, heading in enumerate(headings):
        if int(heading.group(1)) == wanted:
            end = headings[index + 1].start() if index + 1 < len(headings) else len(text)
            return text[heading.start() : end].strip()
    raise ValueError(f"methodology has no PHASE {wanted} section")
def _phase(ctx: Any) -> str:
    value = getattr(ctx, "phase", None) or getattr(ctx, "current_phase", None)
    value = value or getattr(ctx, "current_state", None) or "H2-Active"
    return str(getattr(value, "value", value))
def _dump(value: Any) -> str:
    return json.dumps(value, default=str, sort_keys=True, separators=(",", ":"))


def _plan_dict(value: Any) -> dict[str, Any]:
    if hasattr(value, "to_dict"):
        result = value.to_dict()
        if isinstance(result, dict):
            return result
    if isinstance(value, Mapping):
        return dict(value)
    if value is None:
        return {"vectors": []}
    return {"primary_vector": str(value), "vectors": [str(value)]}


def _prompt(ctx: Any, plan: Any, tools: Mapping[str, Any], phase: str) -> str:
    return render_cycle_prompt(
        phase=phase,
        plan=_dump(_plan_dict(plan)),
        tools=_dump(sorted(str(name) for name in tools)),
        methodology=methodology_excerpt(phase),
        observation=_dump(getattr(ctx, "phase_outputs", {}) or {}),
        receipts=_dump(getattr(ctx, "receipts", []) or []),
    )
def _parse_action(raw: Any) -> tuple[str, str | None, dict[str, Any], str]:
    if isinstance(raw, Mapping):
        data = dict(raw)
        raw_text = _dump(data)
    else:
        raw_text = str(raw).strip()
        if raw_text.upper() == "DONE":
            return "done", None, {}, raw_text
        try:
            data = json.loads(raw_text)
        except (TypeError, json.JSONDecodeError):
            match = re.match(r"TOOL\s+([\w.-]+)\s*(.*)$", raw_text, re.I | re.S)
            if not match:
                raise ValueError("LLM response must be DONE or one JSON action object")
            args = json.loads(match.group(2) or "{}")
            if not isinstance(args, dict):
                raise ValueError("tool args must be a JSON object")
            return "tool", match.group(1), args, raw_text
        if not isinstance(data, dict):
            raise ValueError("LLM response must be a JSON object")
    action = str(data.get("action", "tool")).lower().strip()
    tool = data.get("tool", data.get("next_tool"))
    if action in {"done", "finish", "complete"} or str(tool).upper() == "DONE":
        return "done", None, {}, raw_text
    if action not in {"tool", "call", "act"} or not tool:
        raise ValueError("LLM action must select a known tool or DONE")
    args = data.get("args", data.get("arguments"))
    args = args if args is not None else {
        key: value for key, value in data.items() if key not in {"action", "tool", "next_tool"}
    }
    if not isinstance(args, dict):
        raise ValueError("tool args must be a JSON object")
    return "tool", str(tool), args, raw_text
def _targets(value: Any, key: str | None = None) -> list[str]:
    if isinstance(value, Mapping):
        return [target for name, child in value.items() if str(name).lower() in _TARGET_KEYS
                for target in _targets(child, str(name))]
    if isinstance(value, (list, tuple, set, frozenset)):
        return [target for child in value for target in _targets(child, key)]
    return [value.strip()] if key and isinstance(value, str) and value.strip() else []
def _scope(scope: Any, target: str) -> tuple[bool, dict[str, Any]]:
    checker = getattr(scope, "check", None) or (scope if callable(scope) else None)
    if not callable(checker):
        return False, {"url": target, "decision": False, "reason": "SCOPE DENIED: no scope checker"}
    decision = checker(target)
    allowed = bool(getattr(decision, "allowed", decision))
    reason = str(getattr(decision, "reason", "SCOPE ALLOWED" if allowed else "SCOPE DENIED"))
    recorder = getattr(scope, "receipt", None)
    detail = recorder(target, decision) if callable(recorder) else {
        "url": target, "decision": allowed, "reason": reason,
    }
    detail = dict(detail) if isinstance(detail, Mapping) else {}
    detail.update({"url": target, "decision": allowed, "reason": reason})
    return allowed, detail
def _invoke(handler: Any, args: dict[str, Any]) -> Any:
    handler = getattr(handler, "handler", handler)
    if not callable(handler):
        raise TypeError("configured Hunter tool is not callable")
    try:
        signature = inspect.signature(handler)
        try:
            signature.bind(**args)
        except TypeError:
            signature.bind(args)
            return handler(args)
    except (TypeError, ValueError):
        pass
    return handler(**args)
def _record_phase(ctx: Any, phase: str, output: dict[str, Any]) -> None:
    outputs = getattr(ctx, "phase_outputs", None)
    if outputs is None:
        outputs = {}
        setattr(ctx, "phase_outputs", outputs)
    bucket = outputs.setdefault(phase, [])
    outputs[phase] = [*bucket, output] if isinstance(bucket, list) else [bucket, output]
class HunterAgent:
    def __init__(self, llm: Any, scope: Any, tools: Mapping[str, Any]):
        if not callable(getattr(llm, "complete", None)):
            raise TypeError("llm must provide complete(prompt: str) -> str")
        self.llm, self.scope, self.tools = llm, scope, dict(tools)
        self._cycles: dict[str, int] = {}
    def run_cycle(self, ctx: Any, plan_hint: Any) -> CycleResult:
        receipts_api = _load_w2a()
        phase = _phase(ctx)
        count = self._cycles.get(phase, 0)
        if count >= MAX_CYCLES_PER_PHASE:
            raise LoopLimitError(f"{phase} exceeded {MAX_CYCLES_PER_PHASE} cycles")
        self._cycles[phase] = count + 1
        try:
            action, tool, args, raw = _parse_action(self.llm.complete(_prompt(ctx, plan_hint, self.tools, phase)))
        except ValueError as exc:
            output = {"action": "invalid", "error": str(exc)}
            _record_phase(ctx, phase, output)
            return CycleResult(False, "invalid", phase_output=output, error=str(exc))
        if action == "done":
            output = {"action": "done", "llm": raw}
            _record_phase(ctx, phase, output)
            return CycleResult(True, "done", phase_output=output)
        assert tool is not None
        if tool not in self.tools:
            error = f"unknown Hunter tool: {tool}"
            output = {"action": "invalid", "tool": tool, "error": error}
            _record_phase(ctx, phase, output)
            return CycleResult(False, "invalid", tool=tool, phase_output=output, error=error)
        targets = _targets(args)
        if not targets and isinstance(getattr(ctx, "target", None), str):
            targets = [ctx.target]
        if not targets:
            detail = {"url": "", "decision": False, "reason": "SCOPE DENIED: no target URL supplied"}
            return self._denied(ctx, phase, tool, receipts_api, detail)
        scope_details: list[dict[str, Any]] = []
        for target in targets:
            allowed, detail = _scope(self.scope, target)
            if allowed and hasattr(self.scope, "acquire"):
                host = urlsplit(target).hostname or target
                if not self.scope.acquire(host):
                    allowed = False
                    detail = {**detail, "decision": False, "reason": "SCOPE DENIED: rate limit exhausted"}
            if not allowed:
                return self._denied(ctx, phase, tool, receipts_api, detail)
            scope_details.append(detail)
        for detail in scope_details:
            ctx.receipts.append(receipts_api.Receipt(receipts_api.ReceiptKind.SCOPE_OK, {"tool": tool, **detail}))
        try:
            result = _invoke(self.tools[tool], args)
            status, error = "executed", None
        except Exception as exc:
            result, status, error = {"error": str(exc)}, "tool_error", str(exc)
        detail = {"tool": tool, "args": args, "result": result, "status": status}
        receipt = receipts_api.Receipt(receipts_api.ReceiptKind.PROBE, detail)
        ctx.receipts.append(receipt)
        output = {"action": "tool", "tool": tool, "status": status, "result": result}
        _record_phase(ctx, phase, output)
        return CycleResult(False, "tool", tool, result, receipt, output, True, error)
    @staticmethod
    def _denied(ctx: Any, phase: str, tool: str, receipts_api: Any, detail: dict[str, Any]) -> CycleResult:
        receipt = receipts_api.Receipt(receipts_api.ReceiptKind.SCOPE_DENIED, {"tool": tool, **detail})
        ctx.receipts.append(receipt)
        output = {"action": "tool", "tool": tool, "status": "scope_denied", "receipt": detail}
        _record_phase(ctx, phase, output)
        return CycleResult(False, "tool", tool, output, receipt, output, False, detail["reason"])
    def run(self, ctx: Any, plan_hint: Any) -> CycleResult:
        for _ in range(MAX_CYCLES_PER_PHASE):
            result = self.run_cycle(ctx, plan_hint)
            if result.done:
                return result
        raise LoopLimitError(f"{_phase(ctx)} exceeded {MAX_CYCLES_PER_PHASE} cycles")


def _hunter_host(endpoint: str) -> str:
    parsed = urlsplit(endpoint)
    if parsed.scheme.lower() not in {"http", "https"} or not parsed.netloc or not parsed.hostname:
        raise ValueError("Hunter endpoint must be an absolute HTTP(S) URL")
    return parsed.hostname


def _scope_detail(guard: Any, endpoint: str, decision: Any) -> dict[str, Any]:
    recorder = getattr(guard, "receipt", None)
    if callable(recorder):
        detail = recorder(endpoint, decision)
        if isinstance(detail, Mapping):
            return dict(detail)
    return {
        "url": endpoint,
        "decision": bool(getattr(decision, "allowed", decision)),
        "reason": str(getattr(decision, "reason", decision)),
    }


async def run(
    endpoint: str,
    *,
    out_dir: str | Path = "reports/hunter",
    scope_policy: Any | None = None,
    scope_guard: Any | None = None,
    binaries_dir: str | Path | None = None,
    detailed: bool = False,
) -> list[Any] | dict[str, Any]:
    """Run the bounded URL Hunter entry point.

    The campaign runner consumes the default list-of-Finding result. The CLI
    requests ``detailed=True`` for the operator summary and standalone report.
    All network-capable adapters are imported lazily so scope denial and
    ``--help`` remain safe and deterministic.
    """
    host = _hunter_host(endpoint)
    from .plan import make_plan
    from .receipts import Receipt, ReceiptKind
    from .scope_guard import ScopeGuard, ScopePolicy
    from .state_machine import HunterContext, HunterState, PhaseError

    if scope_guard is None:
        if scope_policy is None:
            scope_policy = ScopePolicy(
                allowed_hosts={host},
                allowed_schemes={"http", "https"},
                include_subdomains=True,
            )
        scope_guard = ScopeGuard(scope_policy)

    context = HunterContext(target=endpoint, scope_policy=scope_guard)
    phase_receipts = {state.value: 0 for state in HunterState}
    phases_completed: list[str] = []

    def record(phase: HunterState, kind: ReceiptKind, detail: Any) -> str:
        receipt_id = f"phase-{phase.value}-{phase_receipts[phase.value] + 1}"
        if isinstance(detail, dict):
            detail = {**detail, "receipt_id": receipt_id}
        context.receipts.append(Receipt(kind, detail))
        phase_receipts[phase.value] += 1
        return receipt_id

    decision = scope_guard.check(endpoint)
    if not getattr(decision, "allowed", decision):
        detail = _scope_detail(scope_guard, endpoint, decision)
        record(HunterState.H0_SCOPE, ReceiptKind.SCOPE_DENIED, detail)
        raise ScopeDeniedError(str(detail.get("reason") or "SCOPE DENIED"))
    if hasattr(scope_guard, "acquire") and not scope_guard.acquire(host):
        detail = {
            "url": endpoint,
            "decision": False,
            "reason": "SCOPE DENIED: rate limit exhausted",
        }
        record(HunterState.H0_SCOPE, ReceiptKind.SCOPE_DENIED, detail)
        raise ScopeDeniedError(detail["reason"])

    record(HunterState.H0_SCOPE, ReceiptKind.SCOPE_OK, _scope_detail(scope_guard, endpoint, decision))
    context.transition(HunterState.H1_PASSIVE)
    phases_completed.extend((HunterState.H0_SCOPE.value, HunterState.H1_PASSIVE.value))

    binary_path = Path(binaries_dir) if binaries_dir is not None else Path(__file__).resolve().parents[2] / "bin"
    scope_config = getattr(scope_guard, "policy", None)
    configured_rate = getattr(scope_config, "rate_limit_rps", 1)
    try:
        rate_limit = max(1, int(float(configured_rate)))
    except (TypeError, ValueError):
        rate_limit = 1
    policy = SimpleNamespace(
        scope_guard=scope_guard,
        binaries_dir=binary_path,
        rate_limit=rate_limit,
        full_autonomy=bool(getattr(scope_config, "full_autonomy", True)),
        mcp_selfserve=bool(getattr(scope_config, "mcp_selfserve", True)),
        vector=getattr(scope_config, "vector", None),
        principals=getattr(scope_config, "principals", []),
        allow_info=False,
        degraded_reasons=[],
        receipts=[],
    )
    context.policy = policy
    context.scope_guard = scope_guard
    tools_run: list[str] = []
    findings: list[Any] = []

    # H1: passive OSINT recon — crt.sh and Wayback only, no egress to the target,
    # so no rate-limit acquire is needed. Both adapters degrade honestly: a network
    # or transport failure appends a degraded_reason and yields [] instead of raising.
    from .adapters import crtsh, wayback

    passive_subdomains = (await crtsh.subdomains(host, scope_config)) or []
    passive_endpoints = (await wayback.endpoints(host, scope_config)) or []
    context.phase_outputs[HunterState.H1_PASSIVE.value] = {
        "crtsh_subdomains": passive_subdomains,
        "wayback_endpoints": passive_endpoints,
    }
    tools_run.extend(["crtsh", "wayback"])
    record(HunterState.H1_PASSIVE, ReceiptKind.PROBE, {
        "tool": "crtsh", "target": host, "records": len(passive_subdomains),
    })
    record(HunterState.H1_PASSIVE, ReceiptKind.PROBE, {
        "tool": "wayback", "target": host, "records": len(passive_endpoints),
    })

    # H2: a scope-approved live probe. The adapter is fixture-testable and
    # degrades to an empty result when the bundled binary is unavailable.
    context.transition(HunterState.H2_ACTIVE)
    phases_completed.append(HunterState.H2_ACTIVE.value)
    from .adapters import httpx_recon

    tools_run.append("httpx")
    recon = await httpx_recon.probe([endpoint], policy)
    record(HunterState.H2_ACTIVE, ReceiptKind.PROBE, {
        "tool": "httpx",
        "target": endpoint,
        "records": len(recon),
    })
    from .adapters import wafw00f

    waf = await wafw00f.detect(endpoint, policy, binary_path)
    waf = waf or []
    tools_run.append("wafw00f")
    context.phase_outputs[HunterState.H2_ACTIVE.value] = {"httpx": recon, "wafw00f": waf}
    record(HunterState.H2_ACTIVE, ReceiptKind.PROBE, {
        "tool": "wafw00f",
        "target": endpoint,
        "records": len(waf),
    })
    context.transition(HunterState.H3_SURFACE)
    phases_completed.append(HunterState.H3_SURFACE.value)

    from .adapters import katana
    from .adapters import gobuster

    crawled = await katana.crawl(endpoint, policy, binary_path)
    crawled = crawled or []
    discovered_urls = [str(item.get("url")) for item in crawled if isinstance(item, dict) and item.get("url")]
    directories = await gobuster.enumerate(endpoint, policy, binary_path)
    directories = directories or []
    tools_run.extend(["katana", "gobuster"])
    surface = {"endpoints": [{"url": url, "route": url} for url in [endpoint, *discovered_urls]], "urls": discovered_urls, "directories": directories, "waf": waf}
    context.surface = surface
    context.phase_outputs[HunterState.H3_SURFACE.value] = surface
    record(HunterState.H3_SURFACE, ReceiptKind.PROBE, {"tool": "katana", "target": endpoint, "records": len(crawled)})
    record(HunterState.H3_SURFACE, ReceiptKind.PROBE, {"tool": "gobuster", "target": endpoint, "records": len(directories)})

    from .mcp_selfserve import self_serve
    needed_capability = context.phase_outputs.get("needed_capability")
    if needed_capability:
        self_serve(context, str(needed_capability), reason="H3 surface phase capability gap")

    # H4: select one methodology vector and scan for candidates. Nuclei maps
    # its output directly into the platform Finding/Evidence contract.
    requested_vector = getattr(scope_config, "vector", None) if scope_config is not None else None
    requested_vector = requested_vector or "authz"
    plan = make_plan({"types": ["web_api_endpoint"], "type": requested_vector})
    context.phase_outputs["plan"] = plan.to_dict()
    context.transition(HunterState.H4_HUNT)
    phases_completed.append(HunterState.H4_HUNT.value)
    from .adapters import nuclei

    tools_run.append("nuclei")
    findings = (await nuclei.scan(endpoint, policy, binary_path)) or []
    for finding in findings:
        if isinstance(getattr(finding, "context", None), dict):
            finding.context.setdefault("hunter_candidate", True)
            finding.context.setdefault("hunter_vector", plan.primary_vector)
            finding.context.setdefault("hunter_receipts", []).append({
                "kind": ReceiptKind.EVIDENCE.value,
                "finding_id": getattr(finding, "finding_id", ""),
            })
        context.findings_so_far.append(finding)
        evidence_receipt_id = record(HunterState.H4_HUNT, ReceiptKind.EVIDENCE, {
            "finding_id": getattr(finding, "finding_id", ""),
            "candidate": True,
        })

    from . import playbook_router

    if policy.full_autonomy:
        record(HunterState.H4_HUNT, ReceiptKind.EVIDENCE, {
            "playbook": requested_vector,
            "vector": plan.primary_vector,
            "attempted": True,
        })
        playbook_findings = playbook_router.run(context, requested_vector)
        receipt_ids = {
            str(item.get("receipt_id"))
            for item in context.receipts
            if isinstance(item, dict) and item.get("receipt_id")
        }
        for finding in playbook_findings:
            finding_context = dict(finding.context or {})
            evidence_receipts = [
                item
                for item in finding_context.get("hunter_receipts", [])
                if isinstance(item, dict)
                and item.get("kind") == ReceiptKind.EVIDENCE.value
                and item.get("finding_id") == finding.finding_id
                and (not item.get("receipt_id") or str(item["receipt_id"]) in receipt_ids)
            ]
            if not evidence_receipts:
                record(HunterState.H4_HUNT, ReceiptKind.IRON_LAW_BLOCK, {
                    "finding_id": finding.finding_id,
                    "reason": "playbook finding has no valid evidence receipt",
                    "source": "playbook",
                })
                continue
            finding.context = {
                **finding_context,
                "hunter_candidate": True,
                "hunter_vector": requested_vector,
            }
            findings.append(finding)
            context.findings_so_far.append(finding)
            record(HunterState.H4_HUNT, ReceiptKind.EVIDENCE, {
                "finding_id": finding.finding_id,
                "candidate": True,
                "source": "playbook",
                "playbook": requested_vector,
                "vector": plan.primary_vector,
            })
    else:
        record(HunterState.H4_HUNT, ReceiptKind.PROBE, {
            "playbook": requested_vector,
            "vector": plan.primary_vector,
            "status": "skipped_full_autonomy_disabled",
        })
        if isinstance(getattr(finding, "context", None), dict):
            finding.context.setdefault("hunter_receipts", []).append({
                "kind": ReceiptKind.EVIDENCE.value,
                "finding_id": getattr(finding, "finding_id", ""),
                "receipt_id": evidence_receipt_id,
            })

    # H5/H6/H7 append-only autonomy hooks. Each module is fixture-safe and
    # degrades to an empty/needs-review result rather than fabricating proof.
    from .chain import build_causal_chains
    from .poc import attach_pocs
    from .verify_bridge import verify_hunter_findings

    chain_findings = build_causal_chains(list(findings), campaign_id=endpoint, context=context)
    if chain_findings:
        findings.extend(chain_findings)
        context.findings_so_far.extend(chain_findings)
        record(HunterState.H5_CHAIN, ReceiptKind.EVIDENCE, {"chains": len(chain_findings)})
    findings = attach_pocs(findings)
    record(HunterState.H6_POC, ReceiptKind.PROBE, {"pocs": sum(1 for finding in findings if (getattr(finding, "context", None) or {}).get("poc"))})
    findings = verify_hunter_findings(findings)
    context.findings_so_far = list(findings)
    record(HunterState.H7_REPORT, ReceiptKind.VERIFY, {"findings": len(findings)})

    # Advance only when the existing methodology gates pass. In particular,
    # authz candidates without two principals remain candidates for review.
    block_reason: str | None = None
    for state in (HunterState.H5_CHAIN, HunterState.H6_POC, HunterState.H7_REPORT):
        try:
            context.transition(state)
        except PhaseError as exc:
            block_reason = str(exc)
            record(state, ReceiptKind.IRON_LAW_BLOCK, {"reason": block_reason})
            policy.degraded_reasons.append(f"Iron Law blocked Hunter findings: {block_reason}")
            findings = []
            break
        phases_completed.append(state.value)

    confirmed_count = sum(
        1
        for finding in findings
        if isinstance(getattr(finding, "context", None), dict)
        and (finding.context.get("verification") or {}).get("status") == "confirmed"
    )
    report_path = Path(out_dir) / "hunter-report.json"
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report = {
        "endpoint": endpoint,
        "url": endpoint,
        "phases_completed": phases_completed,
        "tools_run": tools_run,
        "candidate_count": len(findings),
        "confirmed_count": confirmed_count,
        "per_phase_receipts": phase_receipts,
        "degraded_reasons": list(policy.degraded_reasons),
        "status": "blocked" if block_reason else "completed",
        "block_reason": block_reason,
        "findings": [
            finding.model_dump(mode="json") if hasattr(finding, "model_dump") else finding
            for finding in findings
        ],
    }
    report_path.write_text(json.dumps(report, indent=2, default=str), encoding="utf-8")

    if not detailed:
        return findings
    return {
        **report,
        "receipts_by_phase": phase_receipts,
        "report_path": str(report_path),
    }


run_hunter = run

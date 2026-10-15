"""Bounded, scope-guarded ReAct reasoning for one Hunter phase."""
from __future__ import annotations

import importlib
import inspect
import json
import re
from dataclasses import dataclass
from pathlib import Path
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

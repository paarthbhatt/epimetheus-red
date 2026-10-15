"""TDD coverage for the Hunter reasoning loop and one-vector planner."""
from __future__ import annotations

from types import SimpleNamespace

import pytest

from app.hunter.agent_loop import HunterAgent, LoopLimitError
from app.hunter.plan import make_plan
from app.hunter.receipts import ReceiptKind
from app.hunter.scope_guard import ScopeGuard, ScopePolicy


class StubLLM:
    def __init__(self, responses: list[str]):
        self.responses = list(responses)
        self.prompts: list[str] = []

    def complete(self, prompt: str) -> str:
        self.prompts.append(prompt)
        return self.responses.pop(0)


def context() -> SimpleNamespace:
    return SimpleNamespace(
        target="https://example.com",
        phase="H2-Active",
        phase_outputs={},
        receipts=[],
    )


def guard(*, burst: int = 5) -> ScopeGuard:
    return ScopeGuard(
        ScopePolicy(allowed_hosts={"example.com"}, burst=burst, rate_limit_rps=0)
    )


def test_tool_action_runs_records_receipt_and_done_is_clean() -> None:
    calls: list[str] = []
    llm = StubLLM(
        [
            '{"action":"tool","tool":"probe","args":{"url":"https://example.com"}}',
            "DONE",
        ]
    )
    agent = HunterAgent(llm, guard(), {"probe": lambda url: calls.append(url) or {"ok": True}})
    ctx = context()
    plan = make_plan({"types": ["web_api_endpoint"]})

    cycle = agent.run_cycle(ctx, plan)

    assert cycle.done is False
    assert cycle.tool == "probe"
    assert calls == ["https://example.com"]
    assert ctx.receipts[-1].kind == ReceiptKind.PROBE
    assert ctx.phase_outputs["H2-Active"][-1]["tool"] == "probe"
    assert "PHASE 2" in llm.prompts[0]
    assert "SCOPE" not in llm.prompts[0].split("METHODOLOGY EXCERPT", 1)[-1]
    assert "authz" in llm.prompts[0]

    finished = agent.run_cycle(ctx, plan)
    assert finished.done is True
    assert finished.tool is None


def test_scope_refusal_records_denial_without_invoking_tool() -> None:
    invoked = False

    def probe(url: str) -> None:
        nonlocal invoked
        invoked = True

    llm = StubLLM(['{"tool":"probe","args":{"url":"https://other.example"}}'])
    agent = HunterAgent(llm, guard(), {"probe": probe})
    ctx = context()

    result = agent.run_cycle(ctx, make_plan({"types": ["web"]}))

    assert invoked is False
    assert result.scope_allowed is False
    assert result.receipt.kind == ReceiptKind.SCOPE_DENIED
    assert "SCOPE DENIED" in result.receipt.detail["reason"]


def test_loop_cap_allows_25_cycles_then_raises() -> None:
    llm = StubLLM(
        ['{"tool":"probe","args":{"url":"https://example.com"}}'] * 26
    )
    agent = HunterAgent(llm, guard(burst=30), {"probe": lambda url: url})

    with pytest.raises(LoopLimitError):
        agent.run(context(), make_plan({"types": ["web"]}))

    assert len(llm.prompts) == 25


@pytest.mark.parametrize(
    ("profile", "expected"),
    [
        ({"types": ["web_api_endpoint"]}, "authz"),
        ({"types": ["repo"]}, "code"),
        ({"types": ["mcp_http_endpoint"]}, "tool-authz"),
    ],
)
def test_make_plan_selects_exactly_one_vector(profile: dict[str, object], expected: str) -> None:
    plan = make_plan(profile)

    assert plan.primary_vector == expected
    assert plan.vectors == (expected,)
    assert plan.methodology_citation
    assert len(plan.vectors) == 1

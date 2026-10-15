"""Deterministic prompt templates for the Hunter ReAct loop."""
from __future__ import annotations


SYSTEM_PROMPT = """You are the Epimetheus Hunter reasoning core.
Stay inside the supplied target scope and selected primary vector. Automation
generates hypotheses; do not claim a confirmed vulnerability from a tool result
alone. Choose exactly one next tool or finish the phase.
Reply with one JSON object only:
{"action":"tool","tool":"name","args":{}}
or
{"action":"done","summary":"..."}
"""

REACT_PROMPT_TEMPLATE = """{system}

PHASE: {phase}
ONE-VECTOR PLAN: {plan}
AVAILABLE TOOLS: {tools}

METHODOLOGY EXCERPT (this phase only):
{methodology}

OBSERVE (phase outputs):
{observation}

CURRENT RECEIPTS:
{receipts}

Select one in-scope tool call or DONE. Never invent a second vector.
"""


def render_cycle_prompt(
    *,
    phase: str,
    plan: str,
    tools: str,
    methodology: str,
    observation: str,
    receipts: str,
) -> str:
    """Render one bounded Observe/Think prompt."""
    return REACT_PROMPT_TEMPLATE.format(
        system=SYSTEM_PROMPT,
        phase=phase,
        plan=plan,
        tools=tools,
        methodology=methodology,
        observation=observation,
        receipts=receipts,
    )

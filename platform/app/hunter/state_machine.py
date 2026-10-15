"""The explicit H0-H7 Hunter state machine and its phase entry gates."""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any

from .gates import iron_law, one_vector, two_account
from .receipts import Receipt, ReceiptKind


class HunterState(str, Enum):
    H0_SCOPE = "H0-Scope"
    H1_PASSIVE = "H1-Passive"
    H2_ACTIVE = "H2-Active"
    H3_SURFACE = "H3-Surface"
    H4_HUNT = "H4-Hunt"
    H5_CHAIN = "H5-Chain"
    H6_POC = "H6-PoC"
    H7_REPORT = "H7-Report"

    # Short aliases keep call sites readable while the public values retain
    # the methodology's H0-H7 labels.
    H0 = H0_SCOPE
    H1 = H1_PASSIVE
    H2 = H2_ACTIVE
    H3 = H3_SURFACE
    H4 = H4_HUNT
    H5 = H5_CHAIN
    H6 = H6_POC
    H7 = H7_REPORT

    def entry_gate(self, ctx: "HunterContext") -> tuple[bool, str]:
        """Evaluate this phase's gate without repeating the phase argument."""
        return entry_gate(self, ctx)


class PhaseError(ValueError):
    """Raised when a Hunter phase cannot be entered safely."""


@dataclass
class HunterContext:
    target: str | None = None
    scope_policy: Any = None
    findings_so_far: list[Any] = field(default_factory=list)
    phase_outputs: dict[str, Any] = field(default_factory=dict)
    receipts: list[Receipt] = field(default_factory=list)
    current_state: HunterState = HunterState.H0_SCOPE

    def receipts_of(self, kind: ReceiptKind | str) -> list[Receipt]:
        """Return receipts of ``kind`` without modifying the receipt ledger."""
        wanted = kind if isinstance(kind, ReceiptKind) else ReceiptKind(str(kind).upper())
        return [receipt for receipt in self.receipts if receipt.kind == wanted]

    def transition(self, destination: HunterState | str) -> bool:
        """Move one phase forward after the destination gate passes."""
        destination = _state(destination)
        can_transition(self.current_state, destination)
        allowed, reason = entry_gate(destination, self)
        if not allowed:
            raise PhaseError(f"{destination.value} entry gate blocked: {reason}")
        self.current_state = destination
        return True


def _state(value: HunterState | str) -> HunterState:
    if isinstance(value, HunterState):
        return value
    raw = str(value).strip()
    for state in HunterState:
        short_name = state.name.split("_", 1)[0]
        if raw in {short_name, state.name, state.value, state.name.replace("_", "-")}:
            return state
    raise PhaseError(f"unknown Hunter phase: {value!r}")


def can_transition(src: HunterState | str, dst: HunterState | str) -> bool:
    """Allow exactly one forward transition; reject skips and reversals."""
    source = _state(src)
    destination = _state(dst)
    distance = list(HunterState).index(destination) - list(HunterState).index(source)
    if distance != 1:
        if distance > 1:
            reason = "phase skip is not allowed"
        elif distance < 0:
            reason = "backward transition is not allowed"
        else:
            reason = "self-transition is not allowed"
        raise PhaseError(f"{source.value} -> {destination.value}: {reason}")
    return True


def _target_gate(ctx: HunterContext) -> tuple[bool, str]:
    if not ctx.target or not str(ctx.target).strip():
        return False, "target is required"
    return True, "target present"


def _scope_gate(ctx: HunterContext) -> tuple[bool, str]:
    if ctx.scope_policy is None:
        return False, "scope policy is required"
    if not ctx.receipts_of(ReceiptKind.SCOPE_OK):
        return False, "SCOPE_OK receipt is required after the scope guard check"
    return True, "scope guard passed"


def _findings_gate(ctx: HunterContext) -> tuple[bool, str]:
    for finding in ctx.findings_so_far:
        allowed, reason = iron_law(ctx, finding)
        if not allowed:
            return False, reason
        allowed, reason = two_account(ctx, finding)
        if not allowed:
            return False, reason
    return True, "all findings have evidence"


def _always_open(_: HunterContext) -> tuple[bool, str]:
    return True, "phase gate satisfied"


_PHASE_GATES = {
    HunterState.H0_SCOPE: _target_gate,
    HunterState.H1_PASSIVE: _target_gate,
    HunterState.H2_ACTIVE: _scope_gate,
    HunterState.H3_SURFACE: _always_open,
    HunterState.H4_HUNT: one_vector,
    HunterState.H5_CHAIN: _findings_gate,
    HunterState.H6_POC: _findings_gate,
    HunterState.H7_REPORT: _findings_gate,
}
PHASE_GATES = _PHASE_GATES


def entry_gate(state: HunterState | str, ctx: HunterContext) -> tuple[bool, str]:
    """Evaluate the gate for entering one explicit Hunter phase."""
    return _PHASE_GATES[_state(state)](ctx)


phase_entry_gate = entry_gate


def transition(ctx: HunterContext, destination: HunterState | str) -> bool:
    """Functional wrapper for callers that do not use ``ctx.transition``."""
    return ctx.transition(destination)

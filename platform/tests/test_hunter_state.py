"""TDD coverage for the Hunter H0-H7 state machine and hard gates."""
from __future__ import annotations

import pytest

from app.hunter.gates import iron_law, one_vector, two_account
from app.hunter.receipts import Receipt, ReceiptKind
from app.hunter.state_machine import (
    HunterContext,
    HunterState,
    PhaseError,
    can_transition,
    entry_gate,
)


def _receipt(kind: ReceiptKind, **detail: str) -> Receipt:
    return Receipt(kind=kind, detail=detail)


def test_states_are_explicit_and_only_adjacent_transitions_are_valid():
    assert [state.value for state in HunterState] == [
        "H0-Scope",
        "H1-Passive",
        "H2-Active",
        "H3-Surface",
        "H4-Hunt",
        "H5-Chain",
        "H6-PoC",
        "H7-Report",
    ]
    assert can_transition(HunterState.H0_SCOPE, HunterState.H1_PASSIVE)
    assert can_transition("H0", "H1")

    with pytest.raises(PhaseError):
        can_transition(HunterState.H0_SCOPE, HunterState.H2_ACTIVE)
    with pytest.raises(PhaseError):
        can_transition(HunterState.H2_ACTIVE, HunterState.H1_PASSIVE)


def test_context_transition_runs_the_destination_entry_gate():
    context = HunterContext(target="https://example.test")

    assert context.transition(HunterState.H1_PASSIVE) is True
    with pytest.raises(PhaseError, match="scope policy"):
        context.transition(HunterState.H2_ACTIVE)

    context.scope_policy = object()
    context.receipts.append(_receipt(ReceiptKind.SCOPE_OK, target=context.target))
    assert context.transition(HunterState.H2_ACTIVE) is True


def test_h2_requires_scope_policy_and_a_scope_ok_receipt():
    context = HunterContext(target="https://example.test")

    allowed, reason = entry_gate(HunterState.H2_ACTIVE, context)
    assert not allowed
    assert "scope policy" in reason

    context.scope_policy = object()
    allowed, reason = entry_gate(HunterState.H2_ACTIVE, context)
    assert not allowed
    assert "SCOPE_OK" in reason

    context.receipts.append(_receipt(ReceiptKind.SCOPE_OK, target=context.target))
    assert entry_gate(HunterState.H2_ACTIVE, context) == (True, "scope guard passed")


def test_iron_law_blocks_finding_without_an_evidence_receipt():
    context = HunterContext(target="https://example.test")
    finding = {"finding_id": "finding-1", "evidence": []}

    allowed, reason = iron_law(context, finding)
    assert not allowed
    assert "finding-1" in reason
    assert "EVIDENCE" in reason

    context.receipts.append(
        _receipt(ReceiptKind.EVIDENCE, finding_id="finding-1", request="req-1")
    )
    assert iron_law(context, finding) == (True, "evidence receipt present")


def test_h6_gate_requires_every_candidate_to_satisfy_iron_law():
    context = HunterContext(
        target="https://example.test",
        findings_so_far=[
            {"finding_id": "finding-1", "evidence": []},
            {"finding_id": "finding-2", "evidence": []},
        ],
    )
    context.receipts.append(_receipt(ReceiptKind.EVIDENCE, finding_id="finding-1"))

    allowed, reason = entry_gate(HunterState.H6_POC, context)
    assert not allowed
    assert "finding-2" in reason

    context.receipts.append(_receipt(ReceiptKind.EVIDENCE, finding_id="finding-2"))
    assert entry_gate(HunterState.H6_POC, context) == (True, "all findings have evidence")


def test_two_account_blocks_single_principal_authz_finding():
    context = HunterContext(target="https://example.test")
    finding = {
        "finding_id": "idor-1",
        "category": "authz",
        "evidence": [{"principal": "attacker"}],
    }

    allowed, reason = two_account(context, finding)
    assert not allowed
    assert "needs_review" in reason
    assert finding["status"] == "needs_review"

    finding["evidence"].append({"principal": "victim"})
    assert two_account(context, finding) == (True, "two distinct principals evidenced")


def test_two_account_allows_non_authz_findings_without_two_principals():
    finding = {"finding_id": "xss-1", "category": "xss", "evidence": []}

    assert two_account(HunterContext(target="https://example.test"), finding) == (
        True,
        "not an authorization finding",
    )


def test_chain_gate_does_not_let_single_account_authz_leave_h5():
    context = HunterContext(
        target="https://example.test",
        findings_so_far=[
            {
                "finding_id": "idor-2",
                "category": "authz",
                "evidence": [{"principal": "attacker"}],
            }
        ],
    )
    context.receipts.append(_receipt(ReceiptKind.EVIDENCE, finding_id="idor-2"))

    allowed, reason = entry_gate(HunterState.H5_CHAIN, context)
    assert not allowed
    assert "needs_review" in reason


def test_one_vector_rejects_two_named_vectors_and_accepts_one():
    context = HunterContext(
        target="https://example.test",
        phase_outputs={"plan": {"vectors": ["idor", "xss"]}},
    )
    allowed, reason = one_vector(context)
    assert not allowed
    assert "one primary vector" in reason

    context.phase_outputs["plan"] = {"vectors": ["idor"]}
    assert one_vector(context) == (True, "one primary vector selected")


def test_receipts_of_accepts_enum_or_string_kinds():
    context = HunterContext(target="https://example.test")
    context.receipts.extend(
        [
            _receipt(ReceiptKind.SCOPE_OK, target=context.target),
            _receipt(ReceiptKind.PROBE, host="example.test"),
        ]
    )

    assert len(context.receipts_of(ReceiptKind.SCOPE_OK)) == 1
    assert len(context.receipts_of("PROBE")) == 1

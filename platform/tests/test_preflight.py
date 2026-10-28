"""Tests for the pre-flight compliance/authorization gate."""
from __future__ import annotations

from pathlib import Path
import pytest

from app.engagement.preflight import (
    Gate,
    PreflightGate,
    PreflightNotSatisfied,
    assert_ready,
    check_preflight,
)
from app.engagement.orchestrator import run_engagement
from app.graph.store import init_db
from tests.demo_paths import demo_target_path as resolve_demo_target


@pytest.fixture(autouse=True)
def _offline_verifier(monkeypatch):
    """Verification is mandatory; give the engagement loop an offline backend."""
    from app.verify.llm_verifier import Verdict

    class _Confirmed:
        name = "offline-test"
        model = "offline-test"

        def verify(self, prompt: str) -> Verdict:
            return Verdict("true_positive", 0.95, "offline deterministic verdict", "high")

    monkeypatch.setattr(
        "app.engagement.orchestrator.resolve_verify_backend", lambda: _Confirmed()
    )
    yield


# ── Unit: PreflightGate ──────────────────────────────────────────────────────

def _all_met_config() -> dict:
    return {
        "preflight": {
            "signed_roe": "RoE v1 signed 2026-01-15",
            "scope_defined": "api.acme.com staging only",
            "out_of_scope_ack": "production DB excluded",
            "data_handling": "DPA executed 2026-01-10",
            "point_of_contact": "Jane Doe, jane@acme.com",
            "emergency_stop": "SOC hotline +1-555-0100",
        }
    }


def test_all_gates_met_passes():
    result = check_preflight(_all_met_config())
    assert result["passed"] is True
    assert result["blocking"] == []
    assert len(result["gates"]) >= 6


def test_missing_required_gate_blocks():
    config = _all_met_config()
    del config["preflight"]["signed_roe"]
    result = check_preflight(config)
    assert result["passed"] is False
    assert "signed_roe" in result["blocking"]


def test_assert_ready_raises_on_missing():
    config = {"preflight": {"signed_roe": "yes"}}
    with pytest.raises(PreflightNotSatisfied) as exc_info:
        assert_ready(config)
    assert len(exc_info.value.blocking) > 0
    assert "scope_defined" in exc_info.value.blocking


def test_assert_ready_succeeds_when_all_met():
    assert_ready(_all_met_config())  # should not raise


# ── Integration: run_engagement with preflight ───────────────────────────────

@pytest.fixture
def demo_target_path() -> str:
    p = resolve_demo_target()
    assert p.exists(), f"demo-target fixture not found at {p}"
    return str(p)


def test_run_engagement_blocked_preflight(demo_target_path: str, tmp_path: Path):
    """When preflight gates are unmet, run_engagement returns blocked_preflight
    and does NOT create a campaign."""
    db_path = tmp_path / "preflight_block.db"
    init_db(db_path)
    config = {"preflight": {"signed_roe": "yes"}}  # most gates missing

    result = run_engagement(
        demo_target_path,
        "BlockedClient",
        output_dir=tmp_path / "reports",
        path=db_path,
        engagement_config=config,
    )

    assert result["status"] == "blocked_preflight"
    assert len(result["blocking"]) > 0
    assert "campaign_id" not in result


def test_run_engagement_all_gates_met_proceeds(demo_target_path: str, tmp_path: Path):
    """Preflight may pass, but degraded evidence still cannot be published."""
    db_path = tmp_path / "preflight_pass.db"
    init_db(db_path)

    from app.report.generator import CampaignNotPublishable

    with pytest.raises(CampaignNotPublishable, match="not publishable"):
        run_engagement(
            demo_target_path,
            "PassClient",
            output_dir=tmp_path / "reports",
            path=db_path,
            engagement_config=_all_met_config(),
        )


def test_run_engagement_no_preflight_preserves_behavior(demo_target_path: str, tmp_path: Path):
    """Without preflight, scanning still cannot publish degraded evidence."""
    db_path = tmp_path / "no_preflight.db"
    init_db(db_path)

    from app.report.generator import CampaignNotPublishable

    with pytest.raises(CampaignNotPublishable, match="not publishable"):
        run_engagement(
            demo_target_path,
            "LegacyClient",
            output_dir=tmp_path / "reports",
            path=db_path,
        )

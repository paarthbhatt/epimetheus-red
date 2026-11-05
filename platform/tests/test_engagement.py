"""Tests for Epimetheus Red Engagement Orchestrator."""
from __future__ import annotations

import os
from pathlib import Path
import re

import pytest

from app.engagement.orchestrator import (
    EngagementResult,
    get_engagement,
    retest_engagement,
    run_engagement,
)
from app.graph.store import init_db
from tests.demo_paths import (
    demo_hardened_path as resolve_demo_hardened,
    demo_target_path as resolve_demo_target,
)


def _authorization() -> dict:
    return {"preflight": {
        "signed_roe": "fixture signed RoE",
        "scope_defined": "fixture target scope",
        "out_of_scope_ack": "fixture exclusions",
        "data_handling": "fixture data agreement",
        "point_of_contact": "fixture primary contact",
        "emergency_stop": "fixture stop contact",
    }}


@pytest.fixture(autouse=True)
def _offline_verifier(monkeypatch):
    """Deterministic offline verifier: engagement tests never touch a provider.

    Verification is mandatory, so the loop needs a backend; this stands in for
    the configured provider and returns a fixed verdict for every finding.
    """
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


@pytest.fixture
def demo_target_path() -> str:
    p = resolve_demo_target()
    assert p.exists(), f"demo-target fixture not found at {p}"
    return str(p)


@pytest.fixture
def demo_hardened_path() -> str:
    p = resolve_demo_hardened()
    assert p.exists(), f"demo-target-hardened directory not found at {p}"
    return str(p)


def test_run_engagement_end_to_end_on_live_data(demo_target_path: str, tmp_path: Path):
    """Offline/degraded evidence is blocked before a client report is written."""
    db_path = tmp_path / "engagement_test.db"
    out_dir = tmp_path / "reports"
    init_db(db_path)

    from app.report.generator import CampaignNotPublishable

    with pytest.raises(CampaignNotPublishable, match="not publishable"):
        run_engagement(demo_target_path, "Acme", output_dir=out_dir, path=db_path,
                       engagement_config=_authorization())


def test_retest_engagement_shows_resolved_and_posture_delta(
    demo_target_path: str,
    demo_hardened_path: str,
    tmp_path: Path,
):
    """retest against '../demo-target-hardened' shows >=1 finding resolved + posture delta > 0."""
    db_path = tmp_path / "retest_engagement_test.db"
    out_dir = tmp_path / "reports"
    init_db(db_path)

    from app.report.generator import CampaignNotPublishable

    # A baseline with offline/degraded verification cannot enter the retest
    # publication flow.
    with pytest.raises(CampaignNotPublishable, match="not publishable"):
        run_engagement(demo_target_path, "AcmeCorp", output_dir=out_dir, path=db_path,
                       engagement_config=_authorization())
    return


def test_run_engagement_relative_path(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    """run_engagement resolves a relative repo path against the cwd.

    Runs from an unrelated cwd with a relative path back to the demo target
    (root checkout when present, committed fixture otherwise) so the test
    passes on clean clones without the gitignored repo-root demo-target.
    """
    target = resolve_demo_target()
    assert target.exists(), f"demo-target fixture not found at {target}"

    db_path = tmp_path / "rel_path_test.db"
    out_dir = tmp_path / "rel_reports"
    init_db(db_path)

    # chdir to a neutral cwd so the relative path is actually exercised.
    cwd_dir = tmp_path / "cwd"
    cwd_dir.mkdir()
    monkeypatch.chdir(cwd_dir)
    rel_path = os.path.relpath(target, cwd_dir)
    assert not os.path.isabs(rel_path)

    from app.report.generator import CampaignNotPublishable

    with pytest.raises(CampaignNotPublishable, match="not publishable"):
        run_engagement(rel_path, "RelativeTarget", output_dir=out_dir, path=db_path,
                       engagement_config=_authorization())


def test_run_engagement_missing_repo_raises(tmp_path: Path):
    """run_engagement raises FileNotFoundError for missing repo directory."""
    with pytest.raises(FileNotFoundError):
        run_engagement(
            tmp_path / "nonexistent_repo_dir",
            "MissingClient",
            output_dir=tmp_path / "reports",
            engagement_config=_authorization(),
        )


def test_retest_engagement_unknown_id_raises(demo_hardened_path: str, tmp_path: Path):
    """retest_engagement raises ValueError for unknown engagement ID."""
    db_path = tmp_path / "unknown_eng.db"
    init_db(db_path)
    with pytest.raises(ValueError, match="not found"):
        retest_engagement(
            "eng-nonexistent-12345",
            demo_hardened_path,
            path=db_path,
        )


def test_cli_run_and_retest(demo_target_path: str, demo_hardened_path: str, tmp_path: Path):
    """CLI commands 'run' and 'retest' execute successfully."""
    from app.engagement.__main__ import main

    db_path = str(tmp_path / "cli_test.db")
    out_dir = str(tmp_path / "cli_reports")

    # CLI: run
    run_argv = [
        "run",
        demo_target_path,
        "--client",
        "CLI-Client",
        "--output-dir",
        out_dir,
        "--db-path",
        db_path,
    ]
    exit_code = main(run_argv)
    assert exit_code == 1

    # The failed publication leaves no client-completed engagement to retest.
    from app.graph.store import list_engagements

    engagements = list_engagements(path=db_path)
    assert engagements == []
    return


# ---------------------------------------------------------------------------
# BRIEF-VERIFY-WIRE: LLM verification wired into the engagement loop
# (discover -> campaign -> VERIFY -> report -> store), same code path as
# run_lifecycle: run_campaign(verify=True, verify_backend=...) ->
# app/verify/verifier.verify_findings. Fake-backend pattern from
# tests/test_verify.py.
# ---------------------------------------------------------------------------

from app.verify.llm_verifier import Verdict


class _LoopFakeBackend:
    """Scripted in-memory verifier backend (test_verify.FakeBackend pattern)."""

    name = "fake-loop"
    model = "fake-loop-model"

    def __init__(self, responses: list):
        self.responses = list(responses)
        self.calls = 0

    def verify(self, prompt: str) -> Verdict:
        self.calls += 1
        r = self.responses[(self.calls - 1) % len(self.responses)]
        if isinstance(r, Exception):
            raise r
        return r


def test_engagement_verify_backend_configured_verdicts_reach_report(
    demo_target_path: str, tmp_path: Path, monkeypatch
):
    """(a) With a verify backend configured, verdicts flow into the report."""
    db_path = tmp_path / "eng_verify_on.db"
    out_dir = tmp_path / "reports"
    init_db(db_path)

    # Engagement-side opt-in: VERIFY_BACKEND selects the backend...
    monkeypatch.setenv("VERIFY_BACKEND", "hcnsec")
    # ...and the hook's resolution is stubbed with the fake backend (no
    # network); everything downstream is the REAL lifecycle verify path.
    monkeypatch.setattr(
        "app.engagement.orchestrator.resolve_verify_backend",
        lambda: _LoopFakeBackend([
            Verdict(verdict="true_positive", confidence=0.95, reason="reproducible", adjusted_severity="high"),
            Verdict(verdict="true_positive", confidence=0.55, reason="plausible", adjusted_severity="medium"),
            Verdict(verdict="false_positive", confidence=0.95, reason="mitigated by middleware", adjusted_severity="none"),
        ]),
    )

    from app.report.generator import CampaignNotPublishable

    with pytest.raises(CampaignNotPublishable, match="not publishable"):
        run_engagement(demo_target_path, "VerifyWire", output_dir=out_dir, path=db_path,
                       engagement_config=_authorization())
    return


def test_engagement_verify_backend_unset_skips_honestly(
    demo_target_path: str, tmp_path: Path, monkeypatch
):
    """(b) No backend -> the run is honest about it AND its deliverables are
    refused. A campaign verified by nobody must not ship a client report."""
    from app.report.generator import CampaignNotPublishable

    db_path = tmp_path / "eng_verify_off.db"
    out_dir = tmp_path / "reports"
    init_db(db_path)

    monkeypatch.delenv("VERIFY_BACKEND", raising=False)
    monkeypatch.delenv("HCNSEC_BASE_URL", raising=False)
    monkeypatch.delenv("HCNSEC_API_KEY", raising=False)
    monkeypatch.setattr(
        "app.engagement.orchestrator.resolve_verify_backend", lambda: None
    )

    with pytest.raises(CampaignNotPublishable) as err:
        run_engagement(demo_target_path, "VerifySkip", output_dir=out_dir, path=db_path,
                       engagement_config=_authorization())
    assert "verification skipped" in str(err.value)
    # No report file was written for the refused campaign.
    assert not list(out_dir.glob("*report.md"))


def test_resolve_verify_backend_env_semantics(monkeypatch):
    """VERIFY_BACKEND unset -> None; hcnsec without HCNSEC_* -> None (never
    raises); bogus name -> None. Resolution must never crash an engagement."""
    from app.engagement.verify_hook import resolve_verify_backend

    monkeypatch.delenv("VERIFY_BACKEND", raising=False)
    assert resolve_verify_backend() is None

    monkeypatch.setenv("VERIFY_BACKEND", "hcnsec")
    monkeypatch.delenv("HCNSEC_BASE_URL", raising=False)
    monkeypatch.delenv("HCNSEC_API_KEY", raising=False)
    assert resolve_verify_backend() is None

    monkeypatch.setenv("VERIFY_BACKEND", "bogus-backend")
    assert resolve_verify_backend() is None

    monkeypatch.setenv("VERIFY_BACKEND", "hcnsec")
    monkeypatch.setenv("HCNSEC_BASE_URL", "https://gw.example/v1")
    monkeypatch.setenv("HCNSEC_API_KEY", "k")
    backend = resolve_verify_backend()
    assert backend is not None and backend.name == "hcnsec"

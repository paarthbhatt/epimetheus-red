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
    """run_engagement('../demo-target', 'Acme') end-to-end on live data returns findings>0,
    a posture score, and writes a report file that exists on disk.
    """
    db_path = tmp_path / "engagement_test.db"
    out_dir = tmp_path / "reports"
    init_db(db_path)

    summary = run_engagement(
        demo_target_path,
        "Acme",
        output_dir=out_dir,
        path=db_path,
    )

    # Assertions required by acceptance criteria:
    assert isinstance(summary, dict)
    assert summary["findings"] > 0
    assert "posture" in summary
    assert isinstance(summary["posture"], int)
    assert 0 <= summary["posture"] <= 100
    assert "engagement_id" in summary
    assert "campaign_id" in summary
    assert "report_path" in summary
    assert "trust_path" in summary

    # Report and Trust Center files exist on disk
    report_file = Path(summary["report_path"])
    trust_file = Path(summary["trust_path"])
    assert report_file.exists()
    assert report_file.is_file()
    assert report_file.stat().st_size > 0
    assert trust_file.exists()
    assert trust_file.is_file()
    assert trust_file.stat().st_size > 0

    # Verify report content
    report_text = report_file.read_text(encoding="utf-8")
    assert "Security Assessment Report" in report_text
    assert "Acme" in report_text
    assert summary["campaign_id"] in report_text

    # Verify trust center content
    trust_text = trust_file.read_text(encoding="utf-8")
    assert "Trust Center" in trust_text
    assert str(summary["posture"]) in trust_text

    # Verify engagement record persisted in graph DB
    record = get_engagement(summary["engagement_id"], path=db_path)
    assert record is not None
    assert record["client"] == "Acme"
    assert record["campaign_id"] == summary["campaign_id"]
    assert record["findings"] == summary["findings"]
    assert record["posture"] == summary["posture"]
    assert record["status"] == "baseline_completed"


def test_retest_engagement_shows_resolved_and_posture_delta(
    demo_target_path: str,
    demo_hardened_path: str,
    tmp_path: Path,
):
    """retest against '../demo-target-hardened' shows >=1 finding resolved + posture delta > 0."""
    db_path = tmp_path / "retest_engagement_test.db"
    out_dir = tmp_path / "reports"
    init_db(db_path)

    # 1. Run baseline engagement
    baseline = run_engagement(
        demo_target_path,
        "AcmeCorp",
        output_dir=out_dir,
        path=db_path,
    )
    assert baseline["findings"] > 0

    # 2. Retest against hardened target
    retest = retest_engagement(
        baseline["engagement_id"],
        demo_hardened_path,
        output_dir=out_dir,
        path=db_path,
    )

    assert isinstance(retest, dict)
    assert retest["engagement_id"] == baseline["engagement_id"]
    assert retest["baseline_campaign_id"] == baseline["campaign_id"]
    assert retest["candidate_campaign_id"] != baseline["campaign_id"]

    # Hard acceptance assertions:
    assert retest["resolved_findings"] >= 1
    assert len(retest["resolved_findings"]) >= 1
    assert retest["posture_delta"] > 0
    assert retest["posture_delta"]["delta"] > 0
    assert retest["verdict"] == "improved"

    # Updated report file exists on disk and reflects retest
    retest_report_file = Path(retest["report_path"])
    assert retest_report_file.exists()
    assert retest_report_file.stat().st_size > 0
    retest_report_text = retest_report_file.read_text(encoding="utf-8")
    assert "Fix Verification & Retest" in retest_report_text
    assert "fixed" in retest_report_text.lower()

    # Verify engagement record updated in graph DB
    updated_record = get_engagement(baseline["engagement_id"], path=db_path)
    assert updated_record is not None
    assert updated_record["status"] == "retest_completed"
    assert updated_record["candidate_campaign_id"] == retest["candidate_campaign_id"]
    assert updated_record["fixed_repo_path"] == str(Path(demo_hardened_path).resolve())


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

    summary = run_engagement(
        rel_path,
        "RelativeTarget",
        output_dir=out_dir,
        path=db_path,
    )
    assert summary["findings"] > 0
    assert Path(summary["report_path"]).exists()
    # The relative path was resolved to the real target, not the cwd.
    record = get_engagement(summary["engagement_id"], path=db_path)
    assert record is not None
    assert record["repo_path"] == str(target.resolve())


def test_run_engagement_missing_repo_raises(tmp_path: Path):
    """run_engagement raises FileNotFoundError for missing repo directory."""
    with pytest.raises(FileNotFoundError):
        run_engagement(
            tmp_path / "nonexistent_repo_dir",
            "MissingClient",
            output_dir=tmp_path / "reports",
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
    assert exit_code == 0

    # Retrieve created engagement ID from DB
    from app.graph.store import list_engagements

    engagements = list_engagements(path=db_path)
    assert len(engagements) >= 1
    eng_id = engagements[0]["engagement_id"]

    # CLI: retest
    retest_argv = [
        "retest",
        eng_id,
        demo_hardened_path,
        "--output-dir",
        out_dir,
        "--db-path",
        db_path,
    ]
    retest_exit_code = main(retest_argv)
    assert retest_exit_code == 0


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

    summary = run_engagement(demo_target_path, "VerifyWire", output_dir=out_dir, path=db_path)
    assert summary["findings"] > 0
    assert summary["verify"].get("backend") == "fake-loop"
    assert summary["verify"].get("skipped") is None

    report_text = Path(summary["report_path"]).read_text(encoding="utf-8")
    assert "Verification precision:" in report_text
    # At least one real verdict must be attributed (anchor validation may
    # downgrade unanchored true positives to needs review — either is a
    # verdict; 'all unverified' is the failure mode this wires against).
    line = next(l for l in report_text.splitlines() if "Verification precision:" in l)
    numbers = [int(x) for x in re.findall(r"(\d+) (?:confirmed|needs review|suspected)", line)]
    assert len(numbers) == 3
    assert numbers[0] + numbers[1] > 0, f"no verdicts attributed: {line}"
    assert numbers[2] > 0, "false_positive verdict should mark a suspected FP"
    assert "AI verification backend:** `fake-loop`" in report_text
    assert "verify stage skipped" not in report_text

    record = get_engagement(summary["engagement_id"], path=db_path)
    assert record["verify"]["backend"] == "fake-loop"
    assert record["verify"]["verified"] > 0


def test_engagement_verify_backend_unset_skips_honestly(
    demo_target_path: str, tmp_path: Path, monkeypatch
):
    """(b) No backend configured -> honest skip label, zero fake verdicts."""
    db_path = tmp_path / "eng_verify_off.db"
    out_dir = tmp_path / "reports"
    init_db(db_path)

    monkeypatch.delenv("VERIFY_BACKEND", raising=False)
    monkeypatch.delenv("HCNSEC_BASE_URL", raising=False)
    monkeypatch.delenv("HCNSEC_API_KEY", raising=False)

    summary = run_engagement(demo_target_path, "VerifySkip", output_dir=out_dir, path=db_path)
    assert summary["findings"] > 0
    assert summary["verify"]["skipped"] is True
    assert "no verify backend configured" in summary["verify"]["reason"]

    report_text = Path(summary["report_path"]).read_text(encoding="utf-8")
    assert "verify stage skipped" in report_text
    line = next(l for l in report_text.splitlines() if "Verification precision:" in l)
    assert "0 confirmed" in line and "0 needs review" in line and "0 suspected" in line

    record = get_engagement(summary["engagement_id"], path=db_path)
    assert record["verify"]["skipped"] is True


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

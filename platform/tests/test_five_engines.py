"""All five engines must fire against the demo target.

Pins the wiring added for Agentyc (runtime trace) and Atreides (MCP tool
surface): a clean-DB campaign against demo-target must produce at least one
finding from EACH of guardiant, entropy, leviathan, agentyc, and atreides, and
must skip nothing.
"""
from __future__ import annotations

import asyncio
from pathlib import Path

import pytest

from app.campaign.runner import run_campaign
from app.graph.store import init_db


REPO_ROOT = Path(__file__).resolve().parent.parent.parent
ALL_ENGINES = {"guardiant", "entropy", "leviathan", "agentyc", "atreides"}


@pytest.fixture
def demo_target_dir() -> Path:
    p = REPO_ROOT / "demo-target"
    assert p.exists(), f"demo-target not found at {p}"
    return p


def test_all_five_engines_fire_against_demo_target(
    demo_target_dir: Path, tmp_path: Path, monkeypatch
):
    db_path = tmp_path / "five_engines.db"
    init_db(db_path)
    monkeypatch.setattr("app.graph.store._DB_PATH", db_path)

    summary = asyncio.run(
        run_campaign({"repo_path": str(demo_target_dir)})
    )

    by_engine = summary.get("by_engine", {})
    missing = [e for e in sorted(ALL_ENGINES) if by_engine.get(e, 0) < 1]
    assert not missing, (
        f"expected all 5 engines to fire; missing/zero: {missing}. by_engine={by_engine}"
    )
    assert summary.get("skipped_engines") == [], (
        f"no engine should be skipped; got {summary.get('skipped_engines')}"
    )
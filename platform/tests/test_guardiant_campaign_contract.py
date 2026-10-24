"""Offline Guardiant adapter/campaign publication-contract regressions."""
from __future__ import annotations

import asyncio
from pathlib import Path

from app.adapters import guardiant
from app.campaign import runner
from app.graph.store import init_db


def _run(monkeypatch, tmp_path: Path, target: dict) -> dict:
    db_path = tmp_path / "guardiant-contract.db"
    init_db(db_path)
    monkeypatch.setattr("app.graph.store._DB_PATH", db_path)
    # Keep this contract test offline and independent of optional engines.
    monkeypatch.setattr(runner.entropy, "campaign", _empty_campaign)
    monkeypatch.setattr(runner, "leviathan", None)
    monkeypatch.setattr(runner, "agentyc", None)
    return asyncio.run(runner.run_campaign(target, verify=False))


async def _empty_campaign(*args, **kwargs):
    return []


def test_guardiant_adapter_maps_offline_mock_output(tmp_path: Path) -> None:
    """The public adapter path accepts only local synthetic output in this test."""
    repo = tmp_path / "repo"
    repo.mkdir()
    findings = asyncio.run(
        guardiant.scan(
            {
                "repo_path": str(repo),
                "mock_output": {
                    "findings": [
                        {
                            "id": "MOCK-GUARDIANT-ADAPTER",
                            "title": "Synthetic adapter finding",
                            "severity": "medium",
                            "evidence": {"file": "fixture.py", "line": 3},
                        }
                    ]
                },
            }
        )
    )

    assert len(findings) == 1
    assert findings[0].engine_finding_id == "MOCK-GUARDIANT-ADAPTER"
    assert findings[0].affected == ["fixture.py:3"]


def test_mock_guardiant_output_is_diagnostic_only(monkeypatch, tmp_path: Path) -> None:
    """A successful synthetic adapter response can never become publishable."""
    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / "app.py").write_text("print('offline fixture')\n", encoding="utf-8")

    summary = _run(
        monkeypatch,
        tmp_path,
        {
            "repo_path": str(repo),
            "manifest": {},
            "mock_output": {
                "findings": [
                    {
                        "id": "MOCK-GUARDIANT-1",
                        "title": "Synthetic finding",
                        "description": "Offline adapter fixture",
                        "severity": "high",
                        "evidence": {"file": "app.py", "line": 1},
                    }
                ]
            },
        },
    )

    assert summary["findings"] >= 1
    assert summary["publishable"] is False
    assert summary["degraded"] is True
    assert any(
        receipt.get("status") == "synthetic_mock_input"
        for receipt in summary["execution"]["workers"]
    )
    assert any(
        "subprocess executions failed or were refused" in reason
        for reason in summary["degraded_reasons"]
    )


def test_static_fallback_campaign_is_never_publishable(monkeypatch, tmp_path: Path) -> None:
    """Fallback findings stay private diagnostics when the CLI is unavailable."""
    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / "app.py").write_text(
        "def run(user_input):\n    return eval(user_input)\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(runner, "guardiant", None)

    summary = _run(monkeypatch, tmp_path, {"repo_path": str(repo), "manifest": {}})

    assert summary["guardiant_mode"] == "fallback_only"
    assert summary["findings"] >= 1
    assert summary["publishable"] is False
    assert summary["degraded"] is True
    guardiant_findings = [
        detail for detail in summary["findings_detail"] if detail["engine"] == "guardiant"
    ]
    assert guardiant_findings
    assert all(
        detail["context"].get("guardiant_origin") == "static_fallback"
        and detail["context"].get("requires_ai_review") is True
        for detail in guardiant_findings
    )


def test_guardiant_campaign_timeout_is_degraded(monkeypatch, tmp_path: Path) -> None:
    """An intentionally short engine deadline cannot yield static-only success."""
    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / "app.py").write_text("print('offline fixture')\n", encoding="utf-8")
    monkeypatch.setenv("ER_ENGINE_TIMEOUT_SECONDS", "0.05")

    async def blocked_scan(*args, **kwargs):
        await asyncio.sleep(10)

    monkeypatch.setattr(runner.guardiant, "scan", blocked_scan)
    summary = _run(monkeypatch, tmp_path, {"repo_path": str(repo), "manifest": {}})

    assert summary["publishable"] is False
    assert summary["degraded"] is True
    assert any(
        item.get("engine") == "guardiant"
        and item.get("degraded") is True
        and "TimeoutError" in item.get("error", "")
        for item in summary["skipped_engines"]
    )

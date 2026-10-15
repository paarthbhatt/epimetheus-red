"""Fixture-driven tests for the httpx Hunter recon adapter."""
from __future__ import annotations

import asyncio
import subprocess
from pathlib import Path
from types import SimpleNamespace

from app.hunter.adapters import httpx_recon
from app.hunter.scope_guard import ScopeGuard, ScopePolicy


FIXTURE = Path(__file__).parent / "fixtures" / "httpx_sample.jsonl"


class _ScopeGuard:
    def __init__(self, events: list[str]) -> None:
        self.events = events

    def check(self, target: str) -> bool:
        self.events.append(f"guard:{target}")
        return "off-target" not in target


def _binary_dir(tmp_path: Path) -> Path:
    directory = tmp_path / "bin"
    directory.mkdir()
    (directory / "httpx").write_text("fixture binary", encoding="utf-8")
    return directory


def test_fixture_lines_map_to_structured_recon_records(monkeypatch, tmp_path: Path) -> None:
    fixture = FIXTURE.read_text()
    calls: list[tuple[list[str], dict]] = []

    def fake_run(command, **kwargs):
        calls.append((command, kwargs))
        return subprocess.CompletedProcess(command, 0, stdout=fixture, stderr="")

    monkeypatch.setattr(httpx_recon.subprocess, "run", fake_run)
    policy = SimpleNamespace(binaries_dir=_binary_dir(tmp_path))
    results = asyncio.run(httpx_recon.probe(["https://one.example"], policy))

    assert results == [
        {
            "url": "https://one.example",
            "status": 200,
            "title": "One Example",
            "tech": ["nginx", "React"],
            "content_length": 4312,
        },
        {
            "url": "https://two.example/login",
            "status": 302,
            "title": "Sign in",
            "tech": ["Caddy"],
            "content_length": 128,
        },
        {
            "url": "https://three.example",
            "status": 404,
            "title": "Not Found",
            "tech": [],
            "content_length": 22,
        },
        {
            "url": "https://four.example",
            "status": 500,
            "title": "Error",
            "tech": ["Express", "Node.js"],
            "content_length": 87,
        },
    ]

    assert len(calls) == 1
    command, kwargs = calls[0]
    assert command[:7] == [
        str(policy.binaries_dir / "httpx"),
        "-json",
        "-silent",
        "-status-code",
        "-title",
        "-tech-detect",
        "-no-color",
    ]
    assert command[-1] == "https://one.example"
    assert kwargs["timeout"] == 120


def test_scope_guard_denies_before_subprocess_and_records_receipt(monkeypatch, tmp_path: Path) -> None:
    events: list[str] = []
    policy = SimpleNamespace(
        binaries_dir=_binary_dir(tmp_path),
        scope_guard=_ScopeGuard(events),
        receipts=[],
    )

    def fake_run(command, **kwargs):
        events.append("run")
        return subprocess.CompletedProcess(command, 0, stdout=FIXTURE.read_text(), stderr="")

    monkeypatch.setattr(httpx_recon.subprocess, "run", fake_run)
    results = asyncio.run(
        httpx_recon.probe(
            ["https://allowed.example", "https://off-target.example"],
            policy,
        )
    )

    assert events == ["guard:https://allowed.example", "guard:https://off-target.example", "run"]
    assert results
    assert all(receipt["target"] == "https://off-target.example" for receipt in policy.receipts)
    assert all(receipt["decision"] == "deny" for receipt in policy.receipts)


def test_all_scope_denied_targets_never_start_subprocess(monkeypatch, tmp_path: Path) -> None:
    events: list[str] = []
    policy = SimpleNamespace(
        binaries_dir=_binary_dir(tmp_path),
        scope_guard=lambda target: False,
        receipts=[],
    )

    def fake_run(command, **kwargs):
        events.append("run")
        raise AssertionError("scope-denied targets must not invoke httpx")

    monkeypatch.setattr(httpx_recon.subprocess, "run", fake_run)
    results = asyncio.run(httpx_recon.probe(["https://off-target.example"], policy))

    assert results == []
    assert events == []
    assert policy.receipts[0]["decision"] == "deny"


def test_scopeguard_decision_object_is_checked_before_httpx(monkeypatch, tmp_path: Path) -> None:
    policy = SimpleNamespace(
        binaries_dir=_binary_dir(tmp_path),
        scope_guard=ScopeGuard(ScopePolicy(allowed_hosts={"allowed.example"})),
        receipts=[],
    )
    calls: list[list[str]] = []

    def fake_run(command, **kwargs):
        calls.append(command)
        return subprocess.CompletedProcess(command, 0, stdout=FIXTURE.read_text(), stderr="")

    monkeypatch.setattr(httpx_recon.subprocess, "run", fake_run)
    asyncio.run(
        httpx_recon.probe(
            ["https://allowed.example", "https://off-target.example"],
            policy,
        )
    )

    assert len(calls) == 1
    assert calls[0][-1] == "https://allowed.example"
    assert policy.receipts[0]["url"] == "https://off-target.example"
    assert policy.receipts[0]["decision"] is False


def test_path_httpx_is_used_when_platform_binary_is_absent(monkeypatch, tmp_path: Path) -> None:
    empty_dir = tmp_path / "empty-bin"
    empty_dir.mkdir()
    calls: list[list[str]] = []

    def fake_run(command, **kwargs):
        calls.append(command)
        if command[-1] == "-version":
            return subprocess.CompletedProcess(command, 0, stdout="httpx version", stderr="")
        return subprocess.CompletedProcess(command, 0, stdout=FIXTURE.read_text(), stderr="")

    monkeypatch.setattr(httpx_recon.shutil, "which", lambda name: "/usr/bin/httpx")
    monkeypatch.setattr(httpx_recon.subprocess, "run", fake_run)
    policy = SimpleNamespace(binaries_dir=empty_dir)

    asyncio.run(httpx_recon.probe(["https://one.example"], policy))

    assert calls[-1][0] == "/usr/bin/httpx"


def test_nonzero_httpx_exit_is_recorded_as_degraded(monkeypatch, tmp_path: Path) -> None:
    calls: list[list[str]] = []

    def fake_run(command, **kwargs):
        calls.append(command)
        return subprocess.CompletedProcess(command, 7, stdout="", stderr="fixture failure")

    monkeypatch.setattr(httpx_recon.subprocess, "run", fake_run)
    policy = SimpleNamespace(binaries_dir=_binary_dir(tmp_path), degraded_reasons=[])

    assert asyncio.run(httpx_recon.probe(["https://one.example"], policy)) == []
    assert "httpx exited 7: fixture failure" in policy.degraded_reasons

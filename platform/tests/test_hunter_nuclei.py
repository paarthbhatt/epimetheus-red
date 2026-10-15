"""Fixture-driven tests for the Nuclei Hunter adapter.

These tests replace the Nuclei process boundary with committed JSONL.  No
test in this module is allowed to contact a target or the network.
"""
from __future__ import annotations

import asyncio
import subprocess
from pathlib import Path
from types import SimpleNamespace

from app.hunter.adapters import nuclei
from app.schema.models import Engine, Severity


FIXTURE = Path(__file__).parent / "fixtures" / "nuclei_sample.jsonl"


def _policy(**overrides):
    values = {
        "allow_info": False,
        "rate_limit": 17,
        "degraded_reasons": [],
    }
    values.update(overrides)
    return SimpleNamespace(**values)


def _binary_dir(tmp_path: Path) -> Path:
    directory = tmp_path / "bin"
    directory.mkdir()
    (directory / "nuclei").write_text("fixture binary", encoding="utf-8")
    return directory


def test_fixture_lines_map_to_findings_and_safe_command(monkeypatch, tmp_path: Path) -> None:
    calls: list[tuple[list[str], dict]] = []

    def fake_run(command, **kwargs):
        calls.append((command, kwargs))
        return subprocess.CompletedProcess(command, 0, stdout=FIXTURE.read_text(), stderr="")

    monkeypatch.setattr(nuclei.subprocess, "run", fake_run)
    binaries_dir = _binary_dir(tmp_path)
    findings = asyncio.run(nuclei.scan("https://target.example", _policy(), binaries_dir))

    assert len(findings) == 6  # seven fixture records, with info excluded by policy
    assert [finding.severity for finding in findings] == [
        Severity.CRITICAL,
        Severity.HIGH,
        Severity.MEDIUM,
        Severity.LOW,
        Severity.HIGH,
        Severity.LOW,
    ]
    assert all(finding.engine is Engine.HUNTER for finding in findings)
    assert all(finding.affected for finding in findings)
    assert findings[0].title == "cve-2024-0001: Example Remote Code Execution"
    assert findings[0].description == "version banner matched vulnerable release"
    assert findings[0].evidence[0].kind == "scan_output"
    assert findings[0].evidence[0].payload["matched-at"] == findings[0].affected[0]
    assert set(findings[0].evidence[0].payload) == {"curl-command", "matched-at", "extract"}
    assert "template-id" in findings[0].context["nuclei"]

    assert len(calls) == 1
    command, kwargs = calls[0]
    assert command[:2] == [str(binaries_dir / "nuclei"), "-u"]
    assert command[2] == "https://target.example"
    assert "-jsonl" in command
    assert "-silent" in command
    assert command[command.index("-etags") + 1] == "dos,intrusive"
    assert command[command.index("-timeout") + 1] == "120"
    assert command[command.index("-rate-limit") + 1] == "17"
    assert command[command.index("-exclude-severity") + 1] == "info"
    # Interactsh is disabled: no out-of-band callbacks to third-party servers.
    assert "-ni" in command
    # Bounded, high-signal template set (a full template sweep is a separate DAST phase).
    assert command[command.index("-tags") + 1] == "cve,exposure,misconfig,default-login,takeover"
    # Overall scan budget is generous by default: a full run at low rate-limit
    # cannot finish inside a 2-minute cap (live regression on 2026-10-15).
    assert kwargs["timeout"] == 600


def test_info_findings_are_kept_when_policy_allows_them(monkeypatch, tmp_path: Path) -> None:
    def fake_run(command, **kwargs):
        return subprocess.CompletedProcess(command, 0, stdout=FIXTURE.read_text(), stderr="")

    monkeypatch.setattr(nuclei.subprocess, "run", fake_run)
    findings = asyncio.run(
        nuclei.scan("https://target.example", _policy(allow_info=True), _binary_dir(tmp_path))
    )

    assert len(findings) == 7
    assert any(finding.severity is Severity.INFO for finding in findings)


def test_long_extract_is_redacted_and_truncated(monkeypatch, tmp_path: Path) -> None:
    def fake_run(command, **kwargs):
        return subprocess.CompletedProcess(command, 0, stdout=FIXTURE.read_text(), stderr="")

    monkeypatch.setattr(nuclei.subprocess, "run", fake_run)
    findings = asyncio.run(
        nuclei.scan("https://target.example", _policy(allow_info=True), _binary_dir(tmp_path))
    )

    long_finding = next(f for f in findings if f.engine_finding_id == "exposure-long-extract")
    extract = long_finding.evidence[0].payload["extract"]
    assert len(extract) == 200
    assert "Bearer super-secret-token" not in extract


def test_missing_binary_returns_empty_and_records_degraded_reason() -> None:
    policy = _policy()

    findings = asyncio.run(nuclei.scan("https://target.example", policy, Path("/nonexistent")))

    assert findings == []
    assert policy.degraded_reasons
    assert "nuclei" in policy.degraded_reasons[0].lower()


def test_nonzero_nuclei_exit_is_recorded_while_parsing_partial_output(monkeypatch, tmp_path) -> None:
    def fake_run(command, **kwargs):
        return subprocess.CompletedProcess(
            command,
            3,
            stdout=FIXTURE.read_text(),
            stderr="fixture nuclei failure",
        )

    monkeypatch.setattr(nuclei.subprocess, "run", fake_run)
    policy = _policy()

    findings = asyncio.run(nuclei.scan("https://target.example", policy, _binary_dir(tmp_path)))

    assert findings
    assert "Nuclei exited 3: fixture nuclei failure" in policy.degraded_reasons

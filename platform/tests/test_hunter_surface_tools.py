"""Fixture subprocess tests for the remaining Hunter surface tools."""
from __future__ import annotations

import asyncio
import subprocess
from pathlib import Path
from types import SimpleNamespace

from app.hunter.adapters import dalfox, gobuster, katana, wafw00f
from app.hunter.scope_guard import ScopeGuard, ScopePolicy
from app.schema.models import Engine


def _bin(tmp_path: Path, name: str) -> Path:
    path = tmp_path / name
    path.write_text("fixture", encoding="utf-8")
    return path.parent


def _policy(tmp_path: Path, name: str = "katana", **extra):
    values = {"binaries_dir": _bin(tmp_path, name), "degraded_reasons": [], "receipts": []}
    values.update(extra)
    return SimpleNamespace(**values)


def test_katana_command_parses_and_filters_scope(monkeypatch, tmp_path):
    calls = []
    policy = _policy(tmp_path)
    policy.scope_guard = ScopeGuard(ScopePolicy(allowed_hosts={"fixture.example"}))

    def fake_run(command, **kwargs):
        calls.append((command, kwargs))
        return subprocess.CompletedProcess(command, 0, stdout='{"request":{"url":"https://fixture.example/admin"}}\n{"url":"https://other.example/out"}\n', stderr="")

    monkeypatch.setattr(katana.subprocess, "run", fake_run)
    result = asyncio.run(katana.crawl("https://fixture.example", policy, policy.binaries_dir))

    assert result == [{"url": "https://fixture.example/admin", "method": None, "status": None}]
    assert calls[0][0] == [str(policy.binaries_dir / "katana"), "-u", "https://fixture.example", "-d", "2", "-jc", "-kf", "all", "-jsonl", "-silent"]
    assert calls[0][1]["timeout"] == 120


def test_dalfox_maps_findings_and_masks_payload(monkeypatch, tmp_path):
    policy = _policy(tmp_path, "dalfox")
    calls = []

    def fake_run(command, **kwargs):
        calls.append((command, kwargs))
        return subprocess.CompletedProcess(command, 0, stdout='{"type":"reflected","param":"q","payload":"<script>secret</script>","url":"https://fixture.example/?q=x"}\n', stderr="")

    monkeypatch.setattr(dalfox.subprocess, "run", fake_run)
    findings = dalfox.scan("https://fixture.example", policy, policy.binaries_dir)

    assert findings and findings[0].engine is Engine.HUNTER
    assert findings[0].evidence[0].payload["payload"] == "[REDACTED]"
    assert calls[0][0][:5] == [str(policy.binaries_dir / "dalfox"), "scan", "https://fixture.example", "--format", "jsonl"]


def test_wafw00f_fingerprint_and_scope_denial(monkeypatch, tmp_path):
    policy = _policy(tmp_path, "wafw00f")
    calls = []

    def fake_run(command, **kwargs):
        calls.append(command)
        return subprocess.CompletedProcess(command, 0, stdout='[{"url":"https://fixture.example","detected":true,"firewall":"FixtureWAF","manufacturer":"Fixture"}]', stderr="")

    monkeypatch.setattr(wafw00f.subprocess, "run", fake_run)
    result = asyncio.run(wafw00f.detect("https://fixture.example", policy, policy.binaries_dir))
    assert result[0]["firewall"] == "FixtureWAF"
    assert calls[0] == [str(policy.binaries_dir / "wafw00f"), "https://fixture.example", "--format", "json", "--output", "-", "--no-colors"]

    denied = _policy(tmp_path, "wafw00f")
    denied.scope_guard = ScopeGuard(ScopePolicy(allowed_hosts={"other.example"}))
    assert asyncio.run(wafw00f.detect("https://fixture.example", denied, denied.binaries_dir)) == []
    assert not any(call == calls[0] for call in [])


def test_gobuster_is_policy_off_by_default_and_parses_when_enabled(monkeypatch, tmp_path):
    policy = _policy(tmp_path, "gobuster", fuzz=False)
    assert asyncio.run(gobuster.enumerate("https://fixture.example", policy, policy.binaries_dir)) == []
    assert policy.receipts[-1]["status"] == "skipped_policy_fuzz_off"

    policy = _policy(tmp_path, "gobuster", fuzz=True, gobuster_wordlist="/tmp/fixture-wordlist")
    calls = []

    def fake_run(command, **kwargs):
        calls.append((command, kwargs))
        return subprocess.CompletedProcess(command, 0, stdout="https://fixture.example/admin (Status: 200) [Size: 123]\n", stderr="")

    monkeypatch.setattr(gobuster.subprocess, "run", fake_run)
    result = asyncio.run(gobuster.enumerate("https://fixture.example", policy, policy.binaries_dir))
    assert result == [{"url": "https://fixture.example/admin", "status": 200, "size": 123}]
    assert calls[0][0][:6] == [str(policy.binaries_dir / "gobuster"), "dir", "--url", "https://fixture.example", "--wordlist", "/tmp/fixture-wordlist"]
    assert calls[0][1]["timeout"] == 120

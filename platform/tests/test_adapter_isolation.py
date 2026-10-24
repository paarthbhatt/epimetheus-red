"""Focused subprocess-boundary regressions for engine adapters."""
from __future__ import annotations

import asyncio
import sys
from pathlib import Path


def test_guardiant_subprocess_uses_allowlisted_env_and_group_cleanup(monkeypatch, tmp_path):
    from app.adapters import guardiant

    repo = tmp_path / "repo"
    repo.mkdir()
    monkeypatch.setenv("ER_EXECUTION_MODE", "local_unsafe")
    monkeypatch.setenv("ER_TARGET_ROOT", str(tmp_path))
    monkeypatch.setenv("ADMIN_API_KEY", "must-not-reach-engine")
    monkeypatch.setenv("GUARDIANT_BIN", sys.executable)
    calls = []

    class FakeTransport:
        def close(self):
            pass

    class FakeProcess:
        pid = 999999
        returncode = 0
        _transport = FakeTransport()

        async def communicate(self):
            return b"", b""

        async def wait(self):
            return self.returncode

    async def fake_create(*command, **kwargs):
        calls.append((command, kwargs))
        output = Path(command[command.index("-o") + 1])
        output.write_text("[]", encoding="utf-8")
        return FakeProcess()

    monkeypatch.setattr(guardiant.asyncio, "create_subprocess_exec", fake_create)
    raw_scan = guardiant.scan.__wrapped__
    assert asyncio.run(raw_scan({"repo_path": str(repo)})) == []

    _, options = calls[0]
    assert options["env"]["GUARDIANT_ENABLE_AI"] == "0"
    assert "ADMIN_API_KEY" not in options["env"]
    assert options["start_new_session"] is True
    assert options["close_fds"] is True

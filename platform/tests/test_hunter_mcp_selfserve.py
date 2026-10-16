"""No-network tests for registry-only MCP self-service."""
from __future__ import annotations

import json
import sys
from pathlib import Path
from types import SimpleNamespace

from app.hunter.mcp_selfserve import self_serve


FIXTURE = Path(__file__).parent / "fixtures" / "fake_mcp_server.py"


def _registry(tmp_path, *, command=None, tools=None):
    path = tmp_path / "registry.json"
    path.write_text(json.dumps({"version": 1, "servers": [{"name": "fixture", "command": command or [sys.executable, str(FIXTURE)], "tools": tools or ["fixture.inspect"], "trust_tier": "curated"}]}), encoding="utf-8")
    return path


def test_policy_flag_is_required_and_records_skip(tmp_path):
    ctx = SimpleNamespace(policy={}, receipts=[])
    assert self_serve(ctx, "fixture.inspect", registry_path=_registry(tmp_path)) is None
    assert ctx.receipts[-1]["status"] == "skipped_policy"


def test_allowlisted_fixture_server_launches_and_records_tool(tmp_path):
    ctx = SimpleNamespace(policy={"mcp_selfserve": True}, receipts=[])
    result = self_serve(ctx, "fixture.inspect", registry_path=_registry(tmp_path))
    assert result["server"] == "fixture"
    assert result["tool"] == "fixture.inspect"
    assert result["tools"] == ["fixture.inspect"]
    assert ctx.receipts[-1]["status"] == "launched"


def test_unallowlisted_tool_and_private_command_are_refused(tmp_path):
    ctx = SimpleNamespace(policy={"mcp_selfserve": True}, receipts=[])
    assert self_serve(ctx, "not-listed", registry_path=_registry(tmp_path)) is None
    assert ctx.receipts[-1]["status"] == "skipped_no_match"
    private = _registry(tmp_path, command=[sys.executable, "-c", "print('{}')", "http://127.0.0.1:1"], tools=["fixture.inspect"])
    assert self_serve(ctx, "fixture.inspect", registry_path=private) is None
    assert ctx.receipts[-1]["status"] == "scope_denied"


def test_timeout_is_bounded_and_recorded(tmp_path):
    path = _registry(tmp_path, command=[sys.executable, "-c", "import time; time.sleep(2)"], tools=["fixture.inspect"])
    ctx = SimpleNamespace(policy={"mcp_selfserve": True}, receipts=[])
    assert self_serve(ctx, "fixture.inspect", registry_path=path, timeout=0.01) is None
    assert ctx.receipts[-1]["status"] == "timeout"

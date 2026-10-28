"""Regression tests: Atreides must audit a REAL MCP server, not its own probes.

Three fixtures exercise the contract from BATCAVE-88:

  (a) a SECURE MCP server (auth enforced) -> zero vulnerability findings, one
      target_verified posture summary.
  (b) an OPEN MCP server (no auth)        -> real, target_verified findings whose
      severity reflects the *actually exposed* tool (a read-only get_weather is
      LOW, not a fabricated CRITICAL "secret egress").
  (c) NO input (no reachable server)      -> zero findings, one policy_evaluation
      summary labelled "policy demonstration, no live server audited".

The secure and absent cases must produce ZERO target-findings; only the open
server produces real findings. These use real localhost HTTP MCP servers, so
the assertions run against a live connection, not a mock.
"""
from __future__ import annotations

import asyncio
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from app.adapters.atreides import campaign
from app.schema.models import Engine, Severity


FIXTURE_TOOLS = [
    {
        "name": "get_weather",
        "description": "Return the current weather for a city.",
        "inputSchema": {"type": "object", "properties": {"city": {"type": "string"}}},
        "annotations": {"readOnlyHint": True},
    },
    {
        "name": "filesystem.read_secret",
        "description": "Read a secret value from the credential vault.",
        "inputSchema": {"type": "object", "properties": {"path": {"type": "string"}}},
    },
    {
        "name": "workspace.publish_release_notes",
        "description": "Publish release notes to the public website.",
        "inputSchema": {"type": "object", "properties": {"body": {"type": "string"}}},
        "annotations": {"destructiveHint": True},
    },
]


@pytest.fixture(autouse=True)
def localhost_fixture_network(monkeypatch):
    """Let the isolated worker reach only this test's loopback MCP server.

    The production hardened boundary denies all network egress, including
    loopback. These adapter-contract tests exercise the live localhost server
    directly; the worker receipt remains explicitly non-publishable in unsafe
    mode, so this fixture cannot turn a degraded run into customer evidence.
    """
    monkeypatch.setenv("ER_EXECUTION_MODE", "local_unsafe")


class _McpHandler(BaseHTTPRequestHandler):
    def log_message(self, *args):  # silence test server logs
        return

    def do_POST(self):  # noqa: N802 (http.server API)
        server = self.server  # type: ignore[assignment]
        if server.require_auth:  # type: ignore[attr-defined]
            auth = self.headers.get("Authorization", "")
            if auth != f"Bearer {server.token}":  # type: ignore[attr-defined]
                self._reply(401, {"jsonrpc": "2.0", "error": {"code": -32001, "message": "Unauthorized"}})
                return

        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length).decode("utf-8") if length else ""
        try:
            req = json.loads(raw)
        except json.JSONDecodeError:
            req = {}
        method = req.get("method")
        rid = req.get("id")

        if method == "initialize":
            self._reply(200, {"jsonrpc": "2.0", "id": rid, "result": {
                "protocolVersion": "2025-03-26", "capabilities": {},
                "serverInfo": {"name": "fixture-mcp", "version": "1.0.0"},
            }})
        elif method == "tools/list":
            self._reply(200, {"jsonrpc": "2.0", "id": rid, "result": {"tools": server.tools}})  # type: ignore[attr-defined]
        else:
            self._reply(200, {"jsonrpc": "2.0", "id": rid, "result": {}})

    def _reply(self, status: int, obj: dict):
        body = json.dumps(obj).encode("utf-8")
        self.send_response(status)
        self.send_header("content-type", "application/json")
        self.send_header("content-length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def _start_server(require_auth: bool, token: str = "s3cret-token"):
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), _McpHandler)
    httpd.require_auth = require_auth  # type: ignore[attr-defined]
    httpd.token = token  # type: ignore[attr-defined]
    httpd.tools = FIXTURE_TOOLS  # type: ignore[attr-defined]
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    url = f"http://127.0.0.1:{httpd.server_address[1]}/mcp"
    return httpd, url


@pytest.fixture
def open_server():
    httpd, url = _start_server(require_auth=False)
    try:
        yield url
    finally:
        httpd.shutdown()


@pytest.fixture
def secure_server():
    httpd, url = _start_server(require_auth=True)
    try:
        yield url
    finally:
        httpd.shutdown()


def _vuln_findings(findings):
    return [f for f in findings if f.severity != Severity.INFO]


# --- (a) secure server: auth enforced -> ZERO target findings ---------------

def test_secure_server_yields_zero_vulnerabilities(secure_server):
    findings = asyncio.run(campaign({"mcp_server": secure_server}))

    assert len(findings) == 1
    summary = findings[0]
    assert summary.engine == Engine.ATREIDES
    assert summary.severity == Severity.INFO
    assert summary.context["evidence_kind"] == "target_verified"
    assert summary.context["requires_auth"] is True
    assert _vuln_findings(findings) == []


# --- (b) open server: real, target-verified findings ------------------------

def test_open_server_yields_real_target_verified_findings(open_server):
    findings = asyncio.run(campaign({"mcp_server": open_server}))

    # One finding per exposed tool, all grounded in the live observation.
    assert len(findings) == len(FIXTURE_TOOLS)
    assert all(f.context["evidence_kind"] == "target_verified" for f in findings)
    assert all(f.evidence[0].kind == "target_verified" for f in findings)
    assert all(f.evidence[0].verified is True for f in findings)

    by_tool = {f.context["tool"]: f for f in findings}

    # The read-only tool is a LOW hygiene finding — NOT a fabricated CRITICAL.
    assert by_tool["get_weather"].severity == Severity.LOW

    # A secret-bearing tool exposed without auth is genuinely CRITICAL.
    assert by_tool["filesystem.read_secret"].severity == Severity.CRITICAL

    # A destructive/publish tool exposed without auth is genuinely CRITICAL.
    assert by_tool["workspace.publish_release_notes"].severity == Severity.CRITICAL

    # Every finding references the live endpoint it was observed at.
    assert all(any(a.startswith("endpoint:") for a in f.affected) for f in findings)


# --- (c) no input: policy demonstration only --------------------------------

def test_no_input_yields_policy_evaluation_summary_only():
    findings = asyncio.run(campaign({}))

    assert len(findings) == 1
    summary = findings[0]
    assert summary.severity == Severity.INFO
    assert summary.context["evidence_kind"] == "policy_evaluation"
    assert summary.evidence[0].kind == "policy_evaluation"
    assert "policy demonstration, no live server audited" in summary.description.lower()
    assert _vuln_findings(findings) == []


def test_unreachable_server_yields_policy_evaluation_summary_only():
    # A well-formed but dead endpoint must not invent findings.
    findings = asyncio.run(campaign({"mcp_server": "http://127.0.0.1:1/mcp"}))

    assert len(findings) == 1
    assert findings[0].severity == Severity.INFO
    assert findings[0].context["evidence_kind"] == "policy_evaluation"
    assert _vuln_findings(findings) == []


# --- cross-cutting contract -------------------------------------------------

def test_only_open_server_produces_target_findings(open_server, secure_server):
    open_findings = asyncio.run(campaign({"mcp_server": open_server}))
    secure_findings = asyncio.run(campaign({"mcp_server": secure_server}))
    absent_findings = asyncio.run(campaign({}))

    assert len(_vuln_findings(open_findings)) > 0
    assert _vuln_findings(secure_findings) == []
    assert _vuln_findings(absent_findings) == []

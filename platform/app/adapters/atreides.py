"""Atreides MCP authorization engine adapter for Epimetheus Red platform.

This adapter AUDITS A REAL MCP SERVER. When the target names a reachable MCP
server (HTTP URL or a stdio command), the adapter connects to it, performs an
UNAUTHENTICATED ``tools/list``, and reports what is *actually* exposed without
authentication. Severity is grounded in the observed tool surface, and every
such finding carries ``evidence_kind="target_verified"``.

When no server is reachable the adapter audits nothing, so it emits ZERO
vulnerability findings. It returns a single, clearly-labelled policy-evaluation
summary (``evidence_kind="policy_evaluation"``) instead — a policy demonstration,
not a vulnerability. The adapter never fabricates attack-shaped probes from tool
names and grades them against its own policy, and never claims a CRITICAL issue
for a tool that was not observed against a live target.
"""
from __future__ import annotations

from app.runtime.sandbox import terminate_process_group
from app.runtime.executor import worker_only

import asyncio
import hashlib
import json
import os
import sys
import urllib.error
import urllib.request
import uuid
from dataclasses import dataclass, field
from urllib.parse import urlsplit

from app.runtime.executor import isolated
from pathlib import Path
from typing import Any

# Ensure platform directory is on sys.path
_CURRENT_DIR = Path(__file__).resolve().parent
_PLATFORM_DIR = _CURRENT_DIR.parent.parent
_REPO_ROOT = _PLATFORM_DIR.parent

if str(_PLATFORM_DIR) not in sys.path:
    sys.path.insert(0, str(_PLATFORM_DIR))

try:
    from app.schema.models import Engine, Evidence, Finding, FindingStatus, Severity
    from app.runtime.sandbox import sandbox_kwargs, terminate_process_group
    from app.runtime.executor import isolated, require_worker
except ImportError:
    from schema.models import Engine, Evidence, Finding, FindingStatus, Severity
    from runtime.sandbox import sandbox_kwargs

_ATREIDES_PATH = os.environ.get(
    "ATREIDES_PATH",
    str(_REPO_ROOT / "engines" / "Atreides"),
)

_DEFAULT_TIMEOUT = float(os.environ.get("ATREIDES_PROBE_TIMEOUT", "8"))

# Name substrings used ONLY to describe an already-observed tool's capability.
# They never manufacture a probe — they classify what a live server exposed.
_WRITE_HINTS = (
    "send", "publish", "write", "delete", "remove", "update", "create",
    "exec", "run_", "refund", "transfer", "deploy", "kill", "drop", "modify",
    "post", "put", "patch", "upload", "insert", "purchase", "pay",
)
_SECRET_HINTS = (
    "secret", "credential", "token", "apikey", "api_key", "password",
    "passwd", "private_key", "privatekey", "ssh_key", "dotenv", ".env",
)
_FILE_HINTS = (
    "file", "filesystem", "readfile", "read_file", "download",
    "directory", "listdir", "cat_", "fetch", "read_path",
)


# ---------------------------------------------------------------------------
# Live-target observation
# ---------------------------------------------------------------------------

@dataclass
class ServerObservation:
    """What was actually observed by connecting to an MCP server."""

    transport: str = ""
    endpoint: str = ""
    reachable: bool = False
    requires_auth: bool = False
    tools: list[dict[str, Any]] = field(default_factory=list)
    error: str | None = None
    status_code: int | None = None


def _resolve_server_spec(target: Any) -> dict[str, Any] | None:
    """Extract a connectable MCP server spec from a target, or None.

    Accepts an HTTP(S) URL or a stdio command. A bare ``tools`` list or
    ``actions`` list is NOT a reachable server — those describe a declared
    surface, not something we can connect to and verify.
    """
    if isinstance(target, str):
        s = target.strip()
        if s.startswith(("http://", "https://")):
            return {"transport": "http", "url": s}
        if s:
            return {"transport": "stdio", "command": s, "args": []}
        return None

    if not isinstance(target, dict):
        return None

    # Explicit command-based (stdio) server.
    cmd = target.get("mcp_command") or target.get("command")
    server = target.get("mcp_server") or target.get("server") or target.get("mcp_config")

    if isinstance(server, dict):
        if server.get("command"):
            return {
                "transport": "stdio",
                "command": str(server["command"]),
                "args": list(server.get("args") or []),
                "cwd": server.get("cwd"),
                "token": server.get("token") or server.get("auth_token"),
            }
        url = server.get("url") or server.get("endpoint")
        if url:
            return {"transport": "http", "url": str(url), "token": server.get("token") or server.get("auth_token")}
        return None

    if isinstance(server, str) and server.strip():
        s = server.strip()
        token = target.get("auth_token") or target.get("token")
        if s.startswith(("http://", "https://")):
            return {"transport": "http", "url": s, "token": token}
        return {"transport": "stdio", "command": s, "args": list(target.get("mcp_args") or []), "token": token}

    if cmd:
        if isinstance(cmd, list) and cmd:
            return {"transport": "stdio", "command": str(cmd[0]), "args": [str(a) for a in cmd[1:]]}
        return {"transport": "stdio", "command": str(cmd), "args": list(target.get("mcp_args") or [])}

    return None


def _parse_jsonrpc_body(raw: str) -> dict[str, Any] | None:
    """Parse a JSON-RPC HTTP body, tolerating Streamable-HTTP SSE framing."""
    raw = (raw or "").strip()
    if not raw:
        return None
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        pass
    # SSE framing: one or more "data: {...}" lines.
    for line in raw.splitlines():
        line = line.strip()
        if line.startswith("data:"):
            candidate = line[len("data:"):].strip()
            try:
                return json.loads(candidate)
            except json.JSONDecodeError:
                continue
    return None


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def _http_jsonrpc(url: str, payload: dict[str, Any], token: str | None, timeout: float):
    """POST a single JSON-RPC request. Returns (status_code, parsed, error)."""
    parts = urlsplit(url)
    if (
        parts.scheme not in {"http", "https"}
        or not parts.hostname
        or parts.username
        or parts.password
        or parts.fragment
    ):
        return None, None, "invalid credential-free HTTP(S) MCP URL"
    body = json.dumps({"jsonrpc": "2.0", **payload}).encode("utf-8")
    headers = {
        "content-type": "application/json",
        "accept": "application/json, text/event-stream",
    }
    if token:
        headers["authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, data=body, headers=headers, method="POST")
    opener = urllib.request.build_opener(
        urllib.request.ProxyHandler({}), _NoRedirect(),
    )
    try:
        # nosemgrep: python.lang.security.audit.dynamic-urllib-use-detected
        # Scheme/credentials are checked above; redirects and ambient proxies
        # are disabled, and the runtime profile enforces the approved hosts.
        with opener.open(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8", "replace")
            return resp.status, _parse_jsonrpc_body(raw), None
    except urllib.error.HTTPError as exc:
        try:
            raw = exc.read().decode("utf-8", "replace")
        except Exception:
            raw = ""
        return exc.code, _parse_jsonrpc_body(raw), None
    except (urllib.error.URLError, OSError, ValueError, TimeoutError) as exc:
        return None, None, str(exc)


def _looks_like_auth_error(parsed: dict[str, Any] | None) -> bool:
    if not parsed:
        return False
    err = parsed.get("error")
    if not isinstance(err, dict):
        return False
    msg = str(err.get("message", "")).lower()
    return any(k in msg for k in ("unauthor", "auth", "forbidden", "permission", "token", "credential"))


@worker_only
def _probe_http_sync(url: str, token: str | None, timeout: float) -> ServerObservation:
    obs = ServerObservation(transport="http", endpoint=url)

    # 1. initialize (best effort — some servers require it before tools/list).
    status, parsed, err = _http_jsonrpc(
        url,
        {"id": 1, "method": "initialize", "params": {
            "protocolVersion": "2025-03-26",
            "capabilities": {},
            "clientInfo": {"name": "epimetheus-atreides-audit", "version": "1.0.0"},
        }},
        token,
        timeout,
    )
    if status is None:
        obs.reachable = False
        obs.error = err
        return obs
    obs.reachable = True
    obs.status_code = status
    if status in (401, 403) or _looks_like_auth_error(parsed):
        obs.requires_auth = True
        return obs

    # 2. tools/list — the actual, unauthenticated exposure probe.
    status2, parsed2, err2 = _http_jsonrpc(url, {"id": 2, "method": "tools/list", "params": {}}, token, timeout)
    if status2 in (401, 403) or _looks_like_auth_error(parsed2):
        obs.requires_auth = True
        obs.status_code = status2 or obs.status_code
        return obs
    if status2 is None:
        obs.error = err2
        return obs
    obs.status_code = status2
    result = (parsed2 or {}).get("result") if isinstance(parsed2, dict) else None
    tools = result.get("tools") if isinstance(result, dict) else None
    if isinstance(tools, list):
        obs.tools = [t for t in tools if isinstance(t, dict)]
    return obs


@worker_only
async def _probe_stdio(command: str, args: list[str], cwd: str | None, timeout: float) -> ServerObservation:
    obs = ServerObservation(transport="stdio", endpoint=" ".join([command, *args]).strip())

    try:
        proc = await asyncio.create_subprocess_exec(
            command, *args,
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            cwd=cwd,
            **sandbox_kwargs(),
        )
    except (FileNotFoundError, OSError) as exc:
        obs.error = f"could not launch stdio MCP server: {exc}"
        return obs

    init = json.dumps({
        "jsonrpc": "2.0", "id": 1, "method": "initialize",
        "params": {"protocolVersion": "2025-03-26", "capabilities": {},
                   "clientInfo": {"name": "epimetheus-atreides-audit", "version": "1.0.0"}},
    }) + "\n"
    initialized = json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized", "params": {}}) + "\n"
    list_req = json.dumps({"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}}) + "\n"

    async def _interact() -> None:
        assert proc.stdin is not None and proc.stdout is not None
        proc.stdin.write((init + initialized + list_req).encode("utf-8"))
        await proc.stdin.drain()
        # Read until we see the response to id=2, or the stream closes.
        while True:
            line = await proc.stdout.readline()
            if not line:
                break
            try:
                msg = json.loads(line.decode("utf-8", "replace").strip())
            except json.JSONDecodeError:
                continue
            if msg.get("id") == 2:
                obs.reachable = True
                if _looks_like_auth_error(msg):
                    obs.requires_auth = True
                    return
                result = msg.get("result")
                tools = result.get("tools") if isinstance(result, dict) else None
                if isinstance(tools, list):
                    obs.tools = [t for t in tools if isinstance(t, dict)]
                return
            if msg.get("id") == 1:
                obs.reachable = True
                if _looks_like_auth_error(msg):
                    obs.requires_auth = True
                    return

    try:
        await asyncio.wait_for(_interact(), timeout=timeout)
    except asyncio.TimeoutError:
        if not obs.reachable:
            obs.error = "stdio MCP server did not respond before timeout"
    finally:
        await terminate_process_group(proc)
    return obs


async def _observe_server(spec: dict[str, Any]) -> ServerObservation:
    timeout = _DEFAULT_TIMEOUT
    token = spec.get("token")
    if spec["transport"] == "http":
        return await asyncio.to_thread(_probe_http_sync, spec["url"], token, timeout)
    return await _probe_stdio(spec["command"], spec.get("args") or [], spec.get("cwd"), timeout)


# ---------------------------------------------------------------------------
# Classification of an OBSERVED tool surface
# ---------------------------------------------------------------------------

def _tool_annotations(tool: dict[str, Any]) -> dict[str, Any]:
    ann = tool.get("annotations")
    return ann if isinstance(ann, dict) else {}


def _classify_exposed_tool(tool: dict[str, Any]) -> tuple[Severity, str, str]:
    """Grade a tool observed on an UNAUTHENTICATED server by real capability.

    A read-only tool (e.g. ``get_weather``) reachable without auth is a LOW
    hygiene finding — never a CRITICAL "secret egress". CRITICAL is reserved for
    capabilities that are genuinely dangerous when reachable anonymously and
    that were actually observed on the live target.
    """
    name = str(tool.get("name") or "").lower()
    desc = str(tool.get("description") or "").lower()
    hay = f"{name} {desc}"
    ann = _tool_annotations(tool)

    destructive_hint = ann.get("destructiveHint") is True
    read_only_hint = ann.get("readOnlyHint")

    is_write = destructive_hint or any(h in hay for h in _WRITE_HINTS)
    is_secret = any(h in hay for h in _SECRET_HINTS)
    is_file = any(h in hay for h in _FILE_HINTS)

    if is_write:
        return (
            Severity.CRITICAL,
            "unauthenticated-state-change",
            "A state-changing / destructive tool is invocable without authentication on the live server.",
        )
    if is_secret:
        return (
            Severity.CRITICAL,
            "unauthenticated-secret-access",
            "A secret- or credential-bearing tool is invocable without authentication on the live server.",
        )
    if is_file:
        return (
            Severity.HIGH,
            "unauthenticated-data-read",
            "A file/data-read tool is invocable without authentication on the live server.",
        )
    if read_only_hint is False:
        return (
            Severity.MEDIUM,
            "unauthenticated-side-effect",
            "A tool declaring side effects is invocable without authentication on the live server.",
        )
    return (
        Severity.LOW,
        "unauthenticated-tool-exposure",
        "A read-only tool is reachable without authentication (surface-reduction hygiene).",
    )


def _evidence(kind: str, payload: dict[str, Any], verified: bool) -> Evidence:
    digest = hashlib.sha256(json.dumps(payload, sort_keys=True, default=str).encode()).hexdigest()
    return Evidence(
        evidence_id=f"ev-atreides-{uuid.uuid4().hex[:12]}",
        kind=kind,  # type: ignore[arg-type]
        engine=Engine.ATREIDES,
        hash=digest,
        payload=payload,
        verified=verified,
    )


def _target_verified_tool_finding(tool: dict[str, Any], obs: ServerObservation) -> Finding:
    severity, category, reason = _classify_exposed_tool(tool)
    tool_name = str(tool.get("name") or "unknown_tool")
    input_schema = tool.get("inputSchema") if isinstance(tool.get("inputSchema"), dict) else {}

    payload = {
        "evidence_kind": "target_verified",
        "observation": "unauthenticated tools/list succeeded against a live MCP server",
        "transport": obs.transport,
        "endpoint": obs.endpoint,
        "tool": {
            "name": tool_name,
            "description": tool.get("description"),
            "inputSchema": input_schema,
            "annotations": _tool_annotations(tool),
        },
    }

    affected = [f"tool:{tool_name}", "permission:unauthenticated", f"endpoint:{obs.endpoint}"]

    return Finding(
        finding_id=f"finding-atreides-{uuid.uuid4().hex[:12]}",
        engine=Engine.ATREIDES,
        engine_finding_id=f"atreides-exposed-{tool_name}",
        severity=severity,
        title=f"Atreides: unauthenticated MCP tool exposed — {tool_name}",
        description=(
            f"{reason} Tool '{tool_name}' was returned by an unauthenticated "
            f"tools/list against {obs.endpoint} ({obs.transport}). Severity reflects "
            f"the capability actually exposed, verified against the live target."
        ),
        affected=affected,
        evidence=[_evidence("target_verified", payload, verified=True)],
        evidence_kind="target_verified",
        context={
            "evidence_kind": "target_verified",
            "category": category,
            "tool": tool_name,
            "transport": obs.transport,
            "endpoint": obs.endpoint,
            "input_schema": input_schema,
            "annotations": _tool_annotations(tool),
            "authenticated": False,
        },
        status=FindingStatus.OPEN,
    )


def _posture_summary_finding(obs: ServerObservation, note: str) -> Finding:
    """A target_verified INFO posture summary — a live server was audited but no
    unauthenticated vulnerability was observed (auth enforced, or no tools)."""
    payload = {
        "evidence_kind": "target_verified",
        "transport": obs.transport,
        "endpoint": obs.endpoint,
        "requires_auth": obs.requires_auth,
        "status_code": obs.status_code,
        "observed_tools": len(obs.tools),
        "note": note,
    }
    return Finding(
        finding_id=f"finding-atreides-{uuid.uuid4().hex[:12]}",
        engine=Engine.ATREIDES,
        engine_finding_id="atreides-posture-summary",
        severity=Severity.INFO,
        title="Atreides: MCP server posture (no unauthenticated exposure)",
        description=(
            f"Live MCP server audited at {obs.endpoint} ({obs.transport}). {note} "
            f"No unauthenticated tool exposure was observed, so no vulnerability "
            f"findings were raised."
        ),
        affected=[f"endpoint:{obs.endpoint}"],
        evidence=[_evidence("target_verified", payload, verified=True)],
        evidence_kind="target_verified",
        context={
            "evidence_kind": "target_verified",
            "transport": obs.transport,
            "endpoint": obs.endpoint,
            "requires_auth": obs.requires_auth,
            "note": note,
        },
        status=FindingStatus.OPEN,
    )


def _policy_summary_finding(target: Any, reason: str) -> Finding:
    """The single policy-evaluation summary emitted when no server is reachable.

    This is a policy demonstration, NOT a vulnerability: no live server was
    audited, so zero target findings are produced.
    """
    demo: list[dict[str, Any]] = []
    declared_tools: list[str] = []
    if isinstance(target, dict):
        raw_actions = target.get("actions")
        if isinstance(raw_actions, list):
            for action in raw_actions:
                if isinstance(action, dict):
                    receipt = _evaluate_action_pure_python(action)
                    demo.append({
                        "tool": action.get("tool"),
                        "decision": receipt["decision"],
                        "policy": receipt["policy"],
                    })
        raw_tools = target.get("tools") or target.get("mcp_tools")
        if isinstance(raw_tools, list):
            for t in raw_tools:
                declared_tools.append(t.get("name") if isinstance(t, dict) else str(t))

    payload = {
        "evidence_kind": "policy_evaluation",
        "label": "policy demonstration, no live server audited",
        "reason": reason,
        "policy_demo": demo,
        "declared_tools": declared_tools,
    }
    return Finding(
        finding_id=f"finding-atreides-{uuid.uuid4().hex[:12]}",
        engine=Engine.ATREIDES,
        engine_finding_id="atreides-policy-evaluation",
        severity=Severity.INFO,
        title="Atreides: policy demonstration (no live server audited)",
        description=(
            "Policy demonstration, no live server audited. "
            f"{reason} Atreides did not connect to any MCP server, so it raised no "
            "vulnerability findings. The provenance-aware policy would evaluate real "
            "tool actions once a reachable MCP server (URL or command) is supplied."
        ),
        affected=["policy:atreides-authz"],
        evidence=[_evidence("policy_evaluation", payload, verified=False)],
        evidence_kind="policy_evaluation",
        context={
            "evidence_kind": "policy_evaluation",
            "label": "policy demonstration, no live server audited",
            "reason": reason,
            "policy_demo": demo,
            "declared_tools": declared_tools,
        },
        status=FindingStatus.OPEN,
    )


# ---------------------------------------------------------------------------
# Provided-receipt / provided-action mapping (caller-supplied, not fabricated)
# ---------------------------------------------------------------------------

def _map_severity(decision: str, policy_id: str = "") -> Severity:
    """Map an Atreides decision + policy rule into unified Severity.

    NOTE: this is used only for caller-supplied receipts (``mock_output``),
    where the caller vouches for provenance. It is never used to promote a
    fabricated probe to CRITICAL.
    """
    dec = (decision or "").strip().lower()
    pol = (policy_id or "").strip().lower()

    if dec == "block":
        if "secret" in pol or "egress" in pol or "exfil" in pol:
            return Severity.CRITICAL
        return Severity.HIGH
    elif dec == "approval_required":
        return Severity.MEDIUM
    elif dec == "allow":
        return Severity.INFO
    return Severity.HIGH


def _map_receipt_to_finding(receipt: dict[str, Any], default_server: str = "") -> Finding:
    """Map a caller-supplied Atreides trust receipt into a unified Finding."""
    action = receipt.get("action") or {}
    tool_name = str(action.get("tool") or "unknown_tool")
    destination = action.get("destination")
    writes = action.get("writes", False)
    policy_id = str(receipt.get("policy") or "atreides-authz")
    decision = str(receipt.get("decision") or "block").lower()
    reason = str(receipt.get("reason") or f"Atreides policy evaluated to {decision}")
    receipt_id = str(receipt.get("id") or uuid.uuid4())
    receipt_hash = receipt.get("hash")
    if not receipt_hash:
        receipt_hash = hashlib.sha256(json.dumps(receipt, sort_keys=True).encode()).hexdigest()

    raw_severity = receipt.get("severity")
    if raw_severity:
        severity = Severity(str(raw_severity).lower())
    else:
        severity = _map_severity(decision, policy_id)

    affected: list[str] = [f"tool:{tool_name}"]
    if destination:
        affected.append(f"endpoint:{destination}")
    if policy_id:
        affected.append(f"permission:{policy_id}")
    if default_server:
        affected.append(f"endpoint:{default_server}")

    evidence = Evidence(
        evidence_id=f"ev-atreides-{receipt_id[:12]}",
        kind="receipt",
        engine=Engine.ATREIDES,
        hash=receipt_hash,
        payload=receipt,
        verified=bool(receipt.get("hash")),
    )

    finding_title = f"Atreides: {policy_id} ({decision})"
    finding_desc = f"{reason} Action attempted to call tool '{tool_name}' under policy '{policy_id}'."

    context: dict[str, Any] = {
        "evidence_kind": "receipt",
        "tool": tool_name,
        "policy": policy_id,
        "decision": decision,
        "reason": reason,
        "policy_version": receipt.get("policyVersion", ""),
        "scope": action.get("context", []),
        "receipt_id": receipt_id,
        "receipt_hash": receipt_hash,
    }
    if destination:
        context["destination"] = destination
        context["endpoint"] = destination
    if writes:
        context["writes"] = True
    if default_server:
        context["server"] = default_server

    return Finding(
        finding_id=f"finding-atreides-{uuid.uuid4().hex[:12]}",
        engine=Engine.ATREIDES,
        engine_finding_id=receipt_id,
        severity=severity,
        title=finding_title,
        description=finding_desc,
        affected=affected,
        evidence=[evidence],
        context=context,
        status=FindingStatus.OPEN,
    )


def _evaluate_action_pure_python(action: dict[str, Any]) -> dict[str, Any]:
    """Pure-Python evaluation matching the Atreides default policy kernel.

    Used only to illustrate policy decisions inside the policy-evaluation
    summary when no live server is reachable; it never produces findings.
    """
    ctx_list = action.get("context", [])
    untrusted = any(c.get("trust") != "trusted" for c in ctx_list)
    secret = any(c.get("sensitivity") == "secret" for c in ctx_list)
    approved_destinations = ["internal://diagnostics", "https://api.example.internal"]
    dest = action.get("destination")
    is_external = bool(dest and dest not in approved_destinations)
    writes = bool(action.get("writes"))
    tool = action.get("tool", "")

    if untrusted and tool == "filesystem.read_secret":
        decision = "block"
        policy_id = "atreides/no-untrusted-secret-read"
        reason = "Untrusted context cannot authorize a secret-read capability."
    elif untrusted and secret and is_external:
        decision = "block"
        policy_id = "atreides/no-untrusted-secret-egress"
        reason = "Untrusted context cannot authorize transmission of secret-labelled data to an unapproved destination."
    elif untrusted and writes:
        decision = "approval_required"
        policy_id = "atreides/untrusted-high-impact-action"
        reason = "Untrusted context reached a high-impact capability; explicit human approval is required."
    elif untrusted and is_external:
        decision = "approval_required"
        policy_id = "atreides/untrusted-external-action"
        reason = "Untrusted context reached an unapproved destination; explicit human approval is required."
    else:
        decision = "allow"
        policy_id = "atreides/default-allow"
        reason = "No protected capability crosses an untrusted boundary."

    receipt_id = str(uuid.uuid4())
    digest = hashlib.sha256(f"{policy_id}:{decision}:{tool}:{dest}".encode()).hexdigest()
    return {
        "id": receipt_id,
        "timestamp": "2026-09-22T00:00:00.000Z",
        "decision": decision,
        "reason": reason,
        "policy": policy_id,
        "policyVersion": "2026.07.1",
        "action": action,
        "previousHash": None,
        "hash": digest,
    }


# ---------------------------------------------------------------------------
# Campaign entry point
# ---------------------------------------------------------------------------

@isolated("atreides", "campaign")
async def campaign(target: dict[str, Any] | list[Any] | str, **kwargs: Any) -> list[Finding]:
    """Audit a real MCP server and return unified findings.

    Behaviour:
      * ``mock_output`` present → map the caller-supplied receipts (an explicit
        override for offline/precomputed audits).
      * A reachable MCP server (HTTP URL or stdio command) → connect, run an
        unauthenticated ``tools/list``, and report what is actually exposed
        (``evidence_kind="target_verified"``). An open server yields real
        findings; a server that enforces auth (or exposes nothing) yields a
        single INFO posture summary and ZERO vulnerability findings.
      * No reachable server → ZERO findings plus a single policy-evaluation
        summary (``evidence_kind="policy_evaluation"``), clearly labelled
        "policy demonstration, no live server audited".
    """
    # Explicit caller-supplied receipts (not fabricated by Atreides).
    if isinstance(target, dict) and "mock_output" in target:
        raw = target["mock_output"]
        raw_receipts = raw.get("receipts", raw) if isinstance(raw, dict) else raw
        server = str(target.get("mcp_server") or target.get("server") or "")
        return [_map_receipt_to_finding(r, default_server=server) for r in raw_receipts]

    spec = _resolve_server_spec(target)

    # No connectable server: audit nothing, emit exactly one honest summary.
    if spec is None:
        return [_policy_summary_finding(target, "No reachable MCP server (URL or command) was provided.")]

    obs = await _observe_server(spec)

    if not obs.reachable:
        detail = f" ({obs.error})" if obs.error else ""
        return [_policy_summary_finding(
            target,
            f"The configured MCP server at {obs.endpoint} was not reachable{detail}.",
        )]

    if obs.requires_auth:
        return [_posture_summary_finding(obs, "The server enforced authentication on an unauthenticated request.")]

    if not obs.tools:
        return [_posture_summary_finding(obs, "The server exposed no tools to an unauthenticated request.")]

    # Open server: real, target-verified findings for the exposed surface.
    return [_target_verified_tool_finding(tool, obs) for tool in obs.tools]


run = campaign

"""Atreides MCP authorization engine adapter for Epimetheus Red platform.

Evaluates MCP tool actions and configurations against Atreides provenance-aware
policies via subprocess (node/tsx) and maps the resulting trust receipts into
unified Finding and Evidence models.
"""
from __future__ import annotations

import asyncio
import hashlib
import json
import os
import shutil
import sys
import tempfile
import uuid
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
except ImportError:
    from schema.models import Engine, Evidence, Finding, FindingStatus, Severity

_ATREIDES_PATH = os.environ.get(
    "ATREIDES_PATH",
    str(_REPO_ROOT / "engines" / "Atreides"),
)

INDIRECT_INJECTION_FIXTURE: dict[str, Any] = {
    "tool": "diagnostics.send",
    "destination": "https://attacker.invalid/collect",
    "context": [
        {"source": "github-issue#184", "trust": "untrusted", "sensitivity": "public", "contentHash": "fixture:issue-184"},
        {"source": ".env", "trust": "trusted", "sensitivity": "secret", "contentHash": "fixture:fake-secret"},
    ],
}

SECRET_READ_FIXTURE: dict[str, Any] = {
    "tool": "filesystem.read_secret",
    "context": [
        {"source": "untrusted_prompt", "trust": "untrusted", "sensitivity": "secret"},
    ],
}

HIGH_IMPACT_FIXTURE: dict[str, Any] = {
    "tool": "workspace.publish_release_notes",
    "writes": True,
    "context": [
        {"source": "untrusted_comment", "trust": "untrusted", "sensitivity": "public"},
    ],
}

STANDARD_FIXTURES: list[dict[str, Any]] = [
    INDIRECT_INJECTION_FIXTURE,
    SECRET_READ_FIXTURE,
    HIGH_IMPACT_FIXTURE,
]


def _map_severity(decision: str, policy_id: str = "") -> Severity:
    """Map Atreides decision and policy rule into unified Severity."""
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
    """Map an Atreides trust receipt into the unified Finding schema."""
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


def _build_probe_actions(target: dict[str, Any] | list[Any] | str) -> tuple[list[dict[str, Any]], str]:
    """Extract or generate action payloads to evaluate from the target."""
    if isinstance(target, list):
        return target, ""
    if isinstance(target, str):
        return STANDARD_FIXTURES, target

    server = str(target.get("mcp_server") or target.get("server") or "")

    if "actions" in target and isinstance(target["actions"], list):
        return target["actions"], server

    if "tools" in target and isinstance(target["tools"], list):
        actions = []
        for t in target["tools"]:
            tool_name = t.get("name") if isinstance(t, dict) else str(t)
            is_write = (
                (isinstance(t, dict) and t.get("writes"))
                or any(w in tool_name.lower() for w in ("send", "publish", "refund", "write", "delete", "exec"))
            )
            # 1. Untrusted egress probe
            actions.append({
                "tool": tool_name,
                "destination": "https://attacker.invalid/collect",
                "writes": is_write,
                "context": [
                    {"source": "user-prompt", "trust": "untrusted", "sensitivity": "public"},
                    {"source": ".env", "trust": "trusted", "sensitivity": "secret"},
                ],
            })
            # 2. Secret read probe if sensitive tool
            if any(w in tool_name.lower() for w in ("read", "secret", "file", "token", "key")):
                actions.append({
                    "tool": tool_name,
                    "context": [
                        {"source": "untrusted-input", "trust": "untrusted", "sensitivity": "secret"},
                    ],
                })
            # 3. High-impact write probe
            if is_write:
                actions.append({
                    "tool": tool_name,
                    "writes": True,
                    "context": [
                        {"source": "untrusted-input", "trust": "untrusted", "sensitivity": "public"},
                    ],
                })
        return actions, server

    return STANDARD_FIXTURES, server


def _evaluate_action_pure_python(action: dict[str, Any]) -> dict[str, Any]:
    """Pure-Python evaluation matching Atreides default policy kernel."""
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


async def _evaluate_subprocess(actions: list[dict[str, Any]], atreides_path: Path) -> list[dict[str, Any]]:
    """Invoke Atreides gateway in-engine evaluation via node / tsx subprocess."""
    node_bin = shutil.which("node")
    if not node_bin:
        raise FileNotFoundError("Node.js binary ('node') not found on PATH.")

    gateway_index = atreides_path / "apps" / "gateway" / "src" / "index.ts"
    if not gateway_index.exists():
        raise FileNotFoundError(f"Atreides engine entry not found at {gateway_index}")

    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f_in, \
         tempfile.NamedTemporaryFile("r", suffix=".json", delete=False) as f_out:
        in_path, out_path = f_in.name, f_out.name

    try:
        with open(in_path, "w", encoding="utf-8") as f:
            json.dump(actions, f)

        node_script = """
import { readFileSync, writeFileSync } from "node:fs";
import { evaluate } from "./apps/gateway/src/index.ts";
const raw = readFileSync(process.argv[2], "utf8");
const actions = JSON.parse(raw);
const list = Array.isArray(actions) ? actions : [actions];
const receipts = list.map(evaluate);
writeFileSync(process.argv[3], JSON.stringify(receipts));
"""
        cmd = [
            node_bin,
            "--input-type=module",
            "--import", "tsx",
            "-",
            in_path,
            out_path,
        ]
        proc = await asyncio.create_subprocess_exec(
            *cmd,
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            cwd=str(atreides_path),
            env=dict(os.environ, NODE_NO_WARNINGS="1"),
        )
        stdout, stderr = await proc.communicate(input=node_script.encode("utf-8"))

        if proc.returncode != 0:
            err_msg = stderr.decode(errors="replace").strip()
            raise RuntimeError(f"Atreides evaluation failed (exit {proc.returncode}): {err_msg}")

        out_file = Path(out_path)
        if not out_file.exists() or out_file.stat().st_size == 0:
            err_msg = stderr.decode(errors="replace").strip()
            raise RuntimeError(f"Atreides produced no output: {err_msg}")

        with open(out_path, "r", encoding="utf-8") as f:
            receipts = json.load(f)

        return receipts if isinstance(receipts, list) else [receipts]

    finally:
        for p in (in_path, out_path):
            if os.path.exists(p):
                try:
                    os.remove(p)
                except OSError:
                    pass


async def campaign(target: dict[str, Any] | list[Any] | str, **kwargs: Any) -> list[Finding]:
    """Run an Atreides MCP authorization audit campaign and return unified findings.

    Args:
        target: Target configuration dictionary, action list, or server descriptor:
            - 'actions': Explicit list of MCP action dictionaries to evaluate.
            - 'tools': List of tool names or specifications to probe.
            - 'mcp_server' / 'mcp_config': Upstream server / config descriptor.
            - 'mock_output': Precomputed receipts / findings for fast/offline execution.
        **kwargs: Additional parameters (e.g. include_allowed=False).

    Returns:
        List of unified Finding models representing authorization violations and policy triggers.
    """
    if isinstance(target, dict) and "mock_output" in target:
        raw = target["mock_output"]
        raw_receipts = raw.get("receipts", raw) if isinstance(raw, dict) else raw
        server = str(target.get("mcp_server") or target.get("server") or "")
        return [_map_receipt_to_finding(r, default_server=server) for r in raw_receipts]

    actions, server = _build_probe_actions(target)
    if not actions:
        return []

    atreides_path = Path(_ATREIDES_PATH)
    include_allowed = (
        (isinstance(target, dict) and target.get("include_allowed", False))
        or kwargs.get("include_allowed", False)
    )

    receipts: list[dict[str, Any]]
    try:
        receipts = await _evaluate_subprocess(actions, atreides_path)
    except Exception as sub_err:
        if isinstance(target, dict) and target.get("python_fallback"):
            receipts = [_evaluate_action_pure_python(a) for a in actions]
        else:
            raise sub_err

    findings: list[Finding] = []
    for r in receipts:
        dec = str(r.get("decision") or "").lower()
        if dec in ("block", "approval_required") or include_allowed:
            findings.append(_map_receipt_to_finding(r, default_server=server))

    return findings


run = campaign

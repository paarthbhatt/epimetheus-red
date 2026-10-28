"""Policy-gated, registry-only MCP capability self-provisioning."""
from __future__ import annotations

import ipaddress
import importlib.util
import json
import shlex
import subprocess
import uuid
from pathlib import Path
from typing import Any, Mapping
from urllib.parse import urlsplit

from app.runtime.sandbox import sandbox_kwargs, terminate_process_group_sync


REGISTRY_PATH = Path(__file__).with_name("mcp_registry.json")
DEFAULT_TIMEOUT = 5.0
MAX_STDOUT = 64 * 1024


def _value(ctx: Any, name: str, default: Any = None) -> Any:
    if isinstance(ctx, Mapping):
        return ctx.get(name, default)
    return getattr(ctx, name, default)


def _policy(ctx: Any) -> Any:
    return _value(ctx, "policy", ctx)


def _receipts(ctx: Any) -> list[Any]:
    receipts = _value(ctx, "receipts")
    if receipts is None:
        receipts = []
        if isinstance(ctx, dict):
            ctx["receipts"] = receipts
        else:
            setattr(ctx, "receipts", receipts)
    return receipts


def _receipt(ctx: Any, status: str, **detail: Any) -> dict[str, Any]:
    item = {"receipt_id": f"mcp-selfserve-{uuid.uuid4().hex[:10]}", "kind": "MCP_SELF_SERVE", "status": status, **detail}
    receipts = _receipts(ctx)
    if hasattr(ctx, "current_state"):
        try:
            from app.hunter.receipts import Receipt, ReceiptKind

            receipts.append(Receipt(ReceiptKind.PROBE, item))
        except ImportError:  # pragma: no cover
            receipts.append(item)
    else:
        receipts.append(item)
    return item


def load_registry(path: str | Path = REGISTRY_PATH) -> dict[str, Any]:
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(raw, Mapping) or not isinstance(raw.get("servers"), list):
        raise ValueError("MCP registry must contain a servers list")
    for server in raw["servers"]:
        if not isinstance(server, Mapping) or not server.get("name") or not isinstance(server.get("tools"), list):
            raise ValueError("invalid MCP registry server entry")
        if not isinstance(server.get("command"), (list, str)):
            raise ValueError("MCP registry command must be argv or string")
    return dict(raw)


def find_capability(capability: str, registry: Mapping[str, Any] | None = None) -> dict[str, Any] | None:
    data = registry or load_registry()
    wanted = str(capability).strip().lower()
    for server in data.get("servers", []):
        tools = {str(tool).lower() for tool in server.get("tools", [])}
        if wanted in tools or any(wanted in tool for tool in tools):
            return dict(server)
    return None


def _private_url_in_command(command: list[str]) -> bool:
    for argument in command:
        text = str(argument)
        if not text.startswith(("http://", "https://")):
            continue
        parsed = urlsplit(text)
        host = parsed.hostname or ""
        if host == "localhost" or host.endswith(".localhost"):
            return True
        try:
            address = ipaddress.ip_address(host)
            if address.is_private or address.is_loopback or address.is_link_local:
                return True
        except ValueError:
            pass
    return False


def _argv(server: Mapping[str, Any]) -> list[str]:
    command = server.get("command", [])
    return [str(value) for value in command] if isinstance(command, list) else shlex.split(str(command))


def _command_resolves(command: list[str]) -> tuple[bool, str | None]:
    """Refuse registry entries whose Python module/file is absent before Popen."""
    if "-m" in command:
        index = command.index("-m")
        if index + 1 >= len(command):
            return False, "module absent"
        module_name = command[index + 1]
        if importlib.util.find_spec(module_name) is None:
            return False, "module absent"
    elif command and command[0].endswith("python") and len(command) > 1 and not str(command[1]).startswith("-"):
        script = Path(command[1])
        if not script.is_file():
            return False, "module absent"
    return True, None


def _tool_names(payload: Any) -> list[str]:
    if isinstance(payload, Mapping):
        if isinstance(payload.get("tools"), list):
            payload = payload["tools"]
        elif isinstance(payload.get("result"), Mapping):
            return _tool_names(payload["result"])
    if not isinstance(payload, list):
        return []
    names: list[str] = []
    for item in payload:
        name = item.get("name") if isinstance(item, Mapping) else item
        if name:
            names.append(str(name))
    return names


def self_serve(
    ctx: Any,
    capability: str,
    *,
    registry_path: str | Path = REGISTRY_PATH,
    timeout: float = DEFAULT_TIMEOUT,
    stdout_cap: int = MAX_STDOUT,
    reason: str = "phase capability required",
) -> dict[str, Any] | None:
    """Launch only a reviewed registry server when explicitly enabled."""
    if not bool(_value(_policy(ctx), "mcp_selfserve", False)):
        _receipt(ctx, "skipped_policy", capability=capability, reason=reason)
        return None
    try:
        server = find_capability(capability, load_registry(registry_path))
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        _receipt(ctx, "error", capability=capability, error=str(exc))
        return None
    if server is None:
        _receipt(ctx, "skipped_no_match", capability=capability, reason=reason)
        return None
    command = _argv(server)
    if not command or _private_url_in_command(command):
        _receipt(ctx, "scope_denied", server=server.get("name"), capability=capability, reason="private or loopback MCP command")
        return None
    resolves, error = _command_resolves(command)
    if not resolves:
        _receipt(ctx, "error", server=server.get("name"), tool=capability, error=error or "module absent")
        return None
    allowlisted = {str(tool) for tool in server.get("tools", [])}
    if capability not in allowlisted:
        _receipt(ctx, "skipped_not_allowlisted", server=server.get("name"), capability=capability)
        return None
    process = None
    try:
        process = subprocess.Popen(
            command,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            **sandbox_kwargs(),
        )
        stdout, stderr = process.communicate("tools/list\n", timeout=float(timeout))
    except subprocess.TimeoutExpired:
        terminate_process_group_sync(process)
        process.communicate()
        _receipt(ctx, "timeout", server=server.get("name"), tool=capability, reason=reason)
        return None
    except (OSError, ValueError) as exc:
        _receipt(ctx, "error", server=server.get("name"), tool=capability, error=str(exc))
        return None
    finally:
        if process is not None:
            terminate_process_group_sync(process)
    if len(stdout) > stdout_cap:
        _receipt(ctx, "stdout_capped", server=server.get("name"), tool=capability, cap=stdout_cap)
        return None
    if process.returncode:
        _receipt(ctx, "error", server=server.get("name"), tool=capability, error=stderr[:500])
        return None
    try:
        payload = json.loads(stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        _receipt(ctx, "error", server=server.get("name"), tool=capability, error="invalid tools/list JSON")
        return None
    offered = [tool for tool in _tool_names(payload) if tool in allowlisted]
    result = {"server": server.get("name"), "tool": capability, "tools": offered, "trust_tier": server.get("trust_tier"), "reason": reason}
    _receipt(ctx, "launched", **result)
    return result


request_capability = self_serve
provision = self_serve

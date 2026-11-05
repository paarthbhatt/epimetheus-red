"""Target provenance: what, exactly, a finding was observed against.

A retest only proves a fix if it re-runs against the SAME target the finding
came from. Without a recorded identity, "fixed" is forgeable: point the retest
at a clean repository and a live vulnerability in the original target is
reported as fixed. This module records the identity at discovery time and
enforces it at retest time.

Identity is deliberately coarse enough to survive a normal fix workflow and
fine enough that a different project/deployment can never match:

    repo      project = normalised git remote (or canonical path when there is
              no remote), plus the content digest of the working tree
    endpoint  project = scheme://host[:port]/base-path of the live target
    mcp       project = the MCP server command/URL (or a digest of the config)
    trace     project = digest of the recorded agent trace
    callable  project = qualified name of the in-process target model

The content digest is what lets a retest distinguish "the code changed and the
issue is gone" (a real fix) from "nothing changed and the scanner just did not
fire this time" (nondeterminism — never a fix).
"""
from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

TARGET_IDENTITY_KEY = "target_identity"

_IGNORED_DIRS = frozenset({
    ".git", "__pycache__", "node_modules", ".venv", "venv", "env",
    "dist", "build", "target", ".pytest_cache", ".ruff_cache", ".mypy_cache",
})
_MAX_DIGEST_FILES = 4000
_MAX_FILE_BYTES = 1_000_000


def _git(repo: Path, *args: str) -> str | None:
    try:
        proc = subprocess.run(
            ["git", "-C", str(repo), *args],
            capture_output=True,
            text=True,
            timeout=10,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if proc.returncode != 0:
        return None
    out = (proc.stdout or "").strip()
    return out or None


def _normalise_remote(url: str | None) -> str | None:
    """Normalise a git remote so https/ssh/scp forms compare equal."""
    if not url:
        return None
    u = url.strip()
    if u.startswith("git@"):
        host, _, path = u[len("git@"):].partition(":")
        u = f"{host}/{path}"
    elif "://" in u:
        parts = urlsplit(u)
        u = f"{parts.hostname or ''}{parts.path}"
    u = u.lower().rstrip("/")
    if u.endswith(".git"):
        u = u[:-4]
    return u or None


_STATE_KEYS = (
    "state_digest",
    "deployment_digest",
    "deployment_revision",
    "release_id",
    "deployment_id",
)


def canonical_http_project(value: Any) -> str | None:
    """Return one credential-free HTTP target identity, including its query."""
    if not isinstance(value, str) or not value:
        return None
    try:
        parts = urlsplit(value)
        if (
            parts.scheme.lower() not in {"http", "https"}
            or not parts.hostname
            or parts.username
            or parts.password
            or parts.fragment
        ):
            return None
        try:
            port = parts.port
        except ValueError:
            return None
        default_port = 80 if parts.scheme.lower() == "http" else 443
        authority = (
            parts.hostname.lower()
            if port in {None, default_port}
            else f"{parts.hostname.lower()}:{port}"
        )
        project = f"{parts.scheme.lower()}://{authority}{(parts.path or '').rstrip('/')}"
        return f"{project}?{parts.query}" if parts.query else project
    except (TypeError, ValueError):
        return None


def deployment_state_digest(*sources: Any) -> str | None:
    """Hash an explicit deployment/release token without retaining its value."""
    for source in sources:
        if not isinstance(source, dict):
            continue
        for key in _STATE_KEYS:
            value = source.get(key)
            if value in (None, ""):
                continue
            text = str(value).strip()
            if not text:
                continue
            if key in {"state_digest", "deployment_digest"}:
                digest = text.removeprefix("sha256:")
                if len(digest) == 64 and all(char in "0123456789abcdef" for char in digest):
                    return "sha256:" + digest
            blob = json.dumps({key: value}, sort_keys=True, default=str, allow_nan=False)
            return "sha256:" + hashlib.sha256(blob.encode()).hexdigest()
    return None


def _with_state(identity: dict[str, Any], *sources: Any) -> dict[str, Any]:
    digest = deployment_state_digest(*sources)
    if digest:
        identity["state_digest"] = digest
    return identity


def source_digest(root: Path) -> str:
    """Content digest of a working tree (stable, path-relative, order-free)."""
    digest = hashlib.sha256()
    count = 0
    for path in sorted(root.rglob("*")):
        try:
            rel = path.relative_to(root)
        except ValueError:
            continue
        if any(part in _IGNORED_DIRS for part in rel.parts):
            continue
        if not path.is_file() or path.is_symlink():
            continue
        try:
            if path.stat().st_size > _MAX_FILE_BYTES:
                continue
            digest.update(rel.as_posix().encode("utf-8", "surrogateescape"))
            digest.update(b"\0")
            digest.update(hashlib.sha256(path.read_bytes()).digest())
        except OSError:
            continue
        count += 1
        if count >= _MAX_DIGEST_FILES:
            digest.update(b"::truncated::")
            break
    return "sha256:" + digest.hexdigest()


def repo_identity(
    repo_path: str | Path, project_id: str | None = None
) -> dict[str, Any]:
    """Identity of a repository working tree.

    ``project_id`` is an operator-declared project identity. It exists for the
    legitimate case where the patched build lives at a different path (or is a
    fresh clone) than the original: the operator states the two trees are the
    same project, and the evidence records that the match was *declared* rather
    than derived.
    """
    root = Path(repo_path).expanduser().resolve()
    remote = _git(root, "config", "--get", "remote.origin.url")
    if project_id:
        project, source = str(project_id), "declared"
    elif _normalise_remote(remote):
        project, source = str(_normalise_remote(remote)), "remote"
    else:
        project, source = str(root), "path"
    head = _git(root, "rev-parse", "HEAD")
    return {
        "kind": "repo",
        "project": project,
        "project_source": source,
        "path": str(root),
        "remote": remote,
        "commit": head,
        "dirty": bool(_git(root, "status", "--porcelain")),
        "content_digest": source_digest(root) if root.is_dir() else "",
    }


def endpoint_identity(
    endpoint: Any,
    *,
    model: str | None = None,
    state: dict[str, Any] | None = None,
) -> dict[str, Any] | None:
    """Identity of a live HTTP/chat endpoint (or an in-process target model)."""
    if endpoint is None:
        return None
    if callable(endpoint):
        # An in-process model has no address and no deployment identity, so every
        # callable is treated as the same in-process target. That is only sound
        # because the caller owns the single process; real targets are endpoints
        # and get an address-based identity below.
        return {
            "kind": "callable",
            "project": "in-process:callable",
            "name": getattr(endpoint, "__qualname__", None) or getattr(endpoint, "__name__", ""),
        }
    base = endpoint
    model_id = model
    if isinstance(endpoint, dict):
        model_id = model_id or str(endpoint.get("model") or endpoint.get("model_id") or "") or None
        base = (
            endpoint.get("base_url")
            or endpoint.get("url")
            or endpoint.get("endpoint")
            or endpoint.get("target")
        )
    if not base:
        if model_id:
            # A model id with no address cannot be replayed against a target;
            # it identifies configuration, not a deployment.
            return {"kind": "endpoint", "project": f"model:{model_id}", "url": None,
                    "addressable": False}
        return None
    url = str(base)
    project = canonical_http_project(url)
    if project is None:
        return None
    return _with_state({
        "kind": "endpoint",
        "project": project,
        "url": url,
        "model": model_id,
        "addressable": True,
    }, endpoint, state)


def mcp_identity(target: dict[str, Any]) -> dict[str, Any] | None:
    """Identity of a connectable MCP server / tool surface.

    Keep the transport in the identity kind because replaying an HTTP server is
    not equivalent to launching an unrelated stdio command with the same label.
    Declared tool lists/config blobs without a connectable URL or command are
    diagnostics, not target identities.
    """
    raw = (
        target.get("mcp_config")
        or target.get("mcp_server")
        or target.get("mcp")
        or target.get("atreides")
        or target.get("mcp_command")
        or target.get("command")
    )
    if raw is None:
        return None
    if isinstance(raw, dict):
        command = raw.get("command")
        url = raw.get("url") or raw.get("endpoint")
        if command:
            args = [str(arg) for arg in raw.get("args", [])]
            project = "stdio:" + " ".join([str(command), *args]).strip()
            return _with_state({
                "kind": "mcp_stdio", "project": project,
                "command": str(command), "args": args,
            }, raw, target)
        if url:
            endpoint = endpoint_identity(str(url), state=target)
            if endpoint is None:
                return None
            return {**endpoint, "kind": "mcp_http"}
        return None
    if isinstance(raw, list) and raw:
        command, *args = [str(value) for value in raw]
        return _with_state({
            "kind": "mcp_stdio",
            "project": "stdio:" + " ".join([command, *args]).strip(),
            "command": command,
            "args": args,
        }, target)
    value = str(raw).strip()
    if not value:
        return None
    if value.startswith(("http://", "https://")):
        endpoint = endpoint_identity(value, state=target)
        return {**endpoint, "kind": "mcp_http"} if endpoint is not None else None
    args = [str(arg) for arg in target.get("mcp_args", [])]
    return _with_state({
        "kind": "mcp_stdio",
        "project": "stdio:" + " ".join([value, *args]).strip(),
        "command": value,
        "args": args,
    }, target)


def trace_identity(trace: Any) -> dict[str, Any] | None:
    """Identity of a recorded agent trace (Agentyc replay input)."""
    if not trace:
        return None
    blob = json.dumps(trace, sort_keys=True, default=str)
    return {"kind": "trace", "project": "sha256:" + hashlib.sha256(blob.encode()).hexdigest()}


def identity_for_target(target: dict[str, Any], engine: Any) -> dict[str, Any] | None:
    """Return the identity a finding from ``engine`` must carry.

    Each engine observes a different surface, so the identity is per-engine:
    a code finding is bound to the repo, a prompt-injection finding to the live
    endpoint, an MCP finding to the server, a runtime finding to the trace.
    """
    eng = engine.value if hasattr(engine, "value") else str(engine).lower()
    target = target or {}
    if eng == "guardiant":
        repo = target.get("repo_path")
        if isinstance(repo, str) and repo:
            return repo_identity(repo, project_id=target.get("project_id"))
        return None
    if eng in {"entropy", "leviathan", "hunter"}:
        endpoint = target.get("endpoint")
        if endpoint is None:
            # Entropy accepts a bare target_model; Leviathan accepts a URL.
            endpoint = target.get("target_model") or target.get("target")
        model = None
        if isinstance(endpoint, dict):
            model = str(endpoint.get("model") or endpoint.get("model_id") or "") or None
        elif target.get("target_model") is not None and endpoint is target.get("target_model"):
            model = str(target.get("model") or "") or None
        return endpoint_identity(endpoint, model=model, state=target)
    if eng == "atreides":
        return mcp_identity(target)
    if eng == "agentyc":
        return trace_identity(target.get("trace"))
    return None


def attach_identity(finding: Any, identity: dict[str, Any] | None) -> None:
    """Record the identity on a finding's context (in place)."""
    if not identity or not isinstance(getattr(finding, "context", None), dict):
        return
    finding.context[TARGET_IDENTITY_KEY] = identity


def stored_identity(finding: Any) -> dict[str, Any] | None:
    ctx = getattr(finding, "context", None)
    if not isinstance(ctx, dict):
        return None
    ident = ctx.get(TARGET_IDENTITY_KEY)
    return ident if isinstance(ident, dict) and ident.get("project") else None


def describe(identity: dict[str, Any] | None) -> str:
    if not identity:
        return "unknown target"
    return f"{identity.get('kind', 'target')} `{identity.get('project', '?')}`"


def same_target(
    stored: dict[str, Any] | None,
    current: dict[str, Any] | None,
) -> tuple[bool, str]:
    """Return (matches, reason). A mismatch must block a "fixed" verdict."""
    if not stored:
        return False, (
            "finding has no recorded target provenance; re-run a campaign against "
            "the target to establish one before claiming a fix"
        )
    if not current:
        return False, "retest has no identifiable target to compare with the finding"
    if str(stored.get("kind")) != str(current.get("kind")):
        return False, (
            f"target kind changed ({stored.get('kind')} -> {current.get('kind')}); "
            "a different surface cannot prove a fix"
        )
    kind = str(stored.get("kind"))
    if kind in {"endpoint", "mcp_http"}:
        stored_project = canonical_http_project(stored.get("url"))
        current_project = canonical_http_project(current.get("url"))
        matches = (
            stored_project is not None
            and stored_project == current_project
            and stored.get("project") == stored_project
            and current.get("project") == current_project
        )
        if kind == "endpoint" and (stored.get("model") or current.get("model")):
            matches = matches and stored.get("model") == current.get("model")
    elif kind == "mcp_stdio":
        stored_project = "stdio:" + " ".join([
            str(stored.get("command") or ""),
            *(str(arg) for arg in stored.get("args", [])),
        ]).strip()
        current_project = "stdio:" + " ".join([
            str(current.get("command") or ""),
            *(str(arg) for arg in current.get("args", [])),
        ]).strip()
        matches = (
            stored.get("command") == current.get("command")
            and stored.get("args", []) == current.get("args", [])
            and stored.get("project") == stored_project
            and current.get("project") == current_project
        )
    else:
        matches = str(stored.get("project")) == str(current.get("project"))
    if not matches:
        return False, (
            f"retest target {describe(current)} is not the target this finding was "
            f"discovered in ({describe(stored)}); refusing to certify a fix against "
            "a different target"
        )
    return True, "same target"


def target_state_changed(
    stored: dict[str, Any] | None,
    current: dict[str, Any] | None,
) -> bool:
    """Whether a same-target replay has a recorded, changed target state."""
    same, _ = same_target(stored, current)
    if not same or not stored or not current:
        return False
    if stored.get("kind") == "repo":
        before = stored.get("content_digest")
        after = current.get("content_digest")
    else:
        before = stored.get("state_digest")
        after = current.get("state_digest")
    return bool(before and after and before != after)


def repo_content_changed(stored: dict[str, Any] | None, current: dict[str, Any] | None) -> bool:
    """Backward-compatible alias for callers migrating to target state proof."""
    return target_state_changed(stored, current)

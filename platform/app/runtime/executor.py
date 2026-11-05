"""Subprocess execution boundary for every adapter and local target command.

Default/hardened: private PID/user/mount/network namespaces via bubblewrap,
regular-file target snapshots bound read-only, a narrow trusted runtime, no
server home/config/data mounts, no inherited credentials, bounded output and
whole-group teardown. No installed/usable boundary means refusal, not a soft
rlimit fallback. Network is denied in hardened mode; approved_egress retains
the process/filesystem boundary and requires an externally enforced, attested
allowlist. local_unsafe is explicit and always non-publishable.
"""
from __future__ import annotations

import asyncio
import contextvars
import functools
import inspect
import json
import os
import selectors
import shutil
import signal
import site
import subprocess
import sys
import tempfile
import time
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from app.runtime.sandbox import engine_env, sandbox_kwargs
from app.runtime.profile import (
    APPROVED_EGRESS_MODE,
    ExecutionPolicyError,
    validate_approved_egress,
)
from app.runtime.targets import (
    TargetRefused, confine_target, read_source_bytes, resolve_target, snapshot_target,
)

MAX_OUTPUT_BYTES = 4 * 1024 * 1024
MAX_INPUT_BYTES = 1024 * 1024
_WORKER_ACTIVE = False
execution_log: contextvars.ContextVar[list[dict] | None] = contextvars.ContextVar("er_execution_log", default=None)
OPERATIONS = {
    ("guardiant", "scan"): ("app.adapters.guardiant", "scan"),
    ("guardiant_fallback", "scan"): ("app.adapters.guardiant_fallback", "scan"),
    ("taint", "scan"): ("app.adapters.taint_py", "scan"),
    ("taint", "scan_async"): ("app.adapters.taint_py", "scan_async"),
    ("entropy", "campaign"): ("app.adapters.entropy", "campaign"),
    ("entropy", "evaluate"): ("app.adapters.entropy", "evaluate"),
    ("entropy", "firewall_posture"): ("app.adapters.entropy", "firewall_posture"),
    ("leviathan", "campaign"): ("app.adapters.leviathan", "campaign"),
    ("agentyc", "campaign"): ("app.adapters.agentyc", "campaign"),
    ("atreides", "campaign"): ("app.adapters.atreides", "campaign"),
    ("discovery", "discover"): ("app.discovery.scanner", "discover_surface"),
    ("hunter", "run"): ("app.hunter.agent_loop", "run"),
    ("hcnsec", "post_json"): ("app.verify.http_worker", "post_json"),
}


class IsolationRefused(RuntimeError):
    """Execution could not satisfy the configured boundary; never a clean scan."""


@dataclass
class CommandResult:
    stdout: bytes
    stderr: bytes
    returncode: int
    execution: dict


def worker_active() -> bool:
    # This is process-local state, NOT an ER_ISOLATED_WORKER env bypass.
    return _WORKER_ACTIVE


def require_worker() -> None:
    if not worker_active():
        raise IsolationRefused("target/engine execution must use a subprocess worker entrypoint")


def worker_only(fn):
    """Protect private transport/target-resolution helpers from API bypasses."""
    if inspect.iscoroutinefunction(fn):
        @functools.wraps(fn)
        async def async_guarded(*args, **kwargs):
            require_worker()
            return await fn(*args, **kwargs)
        return async_guarded
    else:
        @functools.wraps(fn)
        def sync_guarded(*args, **kwargs):
            require_worker()
            return fn(*args, **kwargs)
        return sync_guarded


def activate_worker() -> None:
    global _WORKER_ACTIVE
    _WORKER_ACTIVE = True


def execution_mode() -> str:
    mode = os.environ.get("ER_EXECUTION_MODE", "hardened")
    if mode not in {"hardened", APPROVED_EGRESS_MODE, "local_unsafe"}:
        raise IsolationRefused(
            "ER_EXECUTION_MODE must be hardened, approved_egress or local_unsafe"
        )
    return mode


def boundary_binary() -> str | None:
    return shutil.which("bwrap") if sys.platform == "linux" else None


def _receipt(engine: str, mode: str) -> dict:
    bounded = mode in {"hardened", APPROVED_EGRESS_MODE}
    return {
        "engine": engine, "mode": mode, "boundary": "bubblewrap" if bounded else "none",
        "status": "starting", "publishable": False,
        "network": (
            "denied" if mode == "hardened"
            else "externally_restricted_egress" if mode == APPROVED_EGRESS_MODE
            else "unrestricted_unsafe"
        ),
        "filesystem": "sanitized_readonly_snapshot" if bounded else "host_unrestricted_unsafe",
        "environment": "allowlist", "process_group_cleanup": False,
    }


def _record(receipt: dict) -> None:
    log = execution_log.get()
    if log is not None:
        log.append(receipt)


def _kill_group(pid: int) -> None:
    if not hasattr(os, "killpg"):
        # Windows: no process groups; terminate the leader directly. An exited
        # pid can raise Access denied — the wait() below reaps it either way.
        try:
            os.kill(pid, 9)
        except (ProcessLookupError, PermissionError, OSError):
            pass
        return
    try:
        os.killpg(pid, signal.SIGKILL)
    except ProcessLookupError:
        pass


async def terminate_process_group(proc) -> None:
    """Kill the group even if the leader exited while descendants hold pipes."""
    _kill_group(proc.pid)
    # asyncio's subprocess transport does not consider wait() complete while
    # an unread pipe is still attached.  This matters on output-budget and
    # cancellation paths where a reader task intentionally stops consuming.
    # Close the transport after killing the group so wait cannot deadlock on a
    # pipe whose owner is already gone.
    transport = getattr(proc, "_transport", None)
    if transport is not None:
        transport.close()
    await proc.wait()


def _json_input(value: Any) -> bytes:
    try:
        def path_only(value):
            if isinstance(value, Path):
                return str(value)
            raise TypeError("non-JSON worker input")
        data = json.dumps(value, allow_nan=False, separators=(",", ":"), default=path_only).encode()
    except (TypeError, ValueError):
        raise IsolationRefused("worker inputs must be JSON; in-process callables are refused") from None
    if len(data) > MAX_INPUT_BYTES:
        raise IsolationRefused("worker input exceeds byte budget")
    return data


def _target_for(engine: str, operation: str, args: tuple, kwargs: dict) -> dict:
    if engine == "hcnsec":
        request = args[0] if args and isinstance(args[0], dict) else {}
        return confine_target({"provider_url": request.get("url")})
    if engine == "hunter":
        endpoint = args[0] if args else kwargs.get("endpoint")
        return confine_target({"endpoint": endpoint})
    if engine == "discovery":
        path = args[0] if args else kwargs.get("repo_path", kwargs.get("path"))
        return confine_target({"repo_path": path})
    if engine in {"guardiant_fallback", "taint"}:
        return confine_target(args[0] if args else kwargs.get("target", {}))
    if engine == "leviathan":
        return confine_target(args[1] if len(args) > 1 and isinstance(args[1], dict) else kwargs.get("backend") or {})
    if engine == "entropy" and operation in {"evaluate", "firewall_posture"}:
        context = kwargs.get("context", args[1] if len(args) > 1 else {})
        return confine_target(context) if isinstance(context, dict) else {}
    config = args[0] if args else kwargs.get("target_config", kwargs.get("target", {}))
    return confine_target(config or {})


def _has_http_target(target: dict) -> bool:
    for key, value in target.items():
        if key in {"endpoint", "url", "base_url", "target_model", "mcp_endpoint", "agent_endpoint"} and isinstance(value, str) and value.startswith(("http://", "https://")):
            return True
        if isinstance(value, dict) and _has_http_target(value):
            return True
    return False


def _require_supported(engine: str, target: dict, mode: str):
    if mode == "hardened" and (_has_http_target(target) or engine == "hunter"):
        raise IsolationRefused("hardened network egress is denied; an approved endpoint proxy is required")
    if engine == "guardiant" and "mock_output" not in target and "output_file" not in target:
        if os.environ.get("GUARDIANT_ENABLE_AI") != "1":
            raise IsolationRefused("Guardiant AI is disabled; this is not a real Guardiant scan")
        if mode == "hardened":
            raise IsolationRefused("Guardiant AI needs approved provider egress; hardened network remains denied")
    if engine == "hcnsec" and mode == "hardened":
        raise IsolationRefused(
            "HCNSEC needs approved provider egress; hardened network remains denied"
        )
    if mode == APPROVED_EGRESS_MODE:
        try:
            return validate_approved_egress(target, engine=engine)
        except ExecutionPolicyError as exc:
            raise IsolationRefused(str(exc)) from exc
    return None


@dataclass
class _Recipe:
    argv: list[str]
    cwd: str
    env: dict[str, str]
    execution: dict


def _runtime_bindings() -> tuple[list[tuple[str, str]], str, list[str]]:
    """Only the installed interpreter and package directory, never its home."""
    base = Path(sys.base_prefix).resolve()
    binary = Path(sys.executable).resolve()
    binds = []
    if base == Path("/usr"):
        python = str(binary)
    else:
        if not binary.is_relative_to(base):
            raise IsolationRefused("interpreter is outside its trusted runtime prefix")
        binds.append((str(base), "/runtime/python"))
        python = str(Path("/runtime/python") / binary.relative_to(base))
    packages = []
    package_dirs = list(site.getsitepackages())
    # ``python -I`` disables the user site on the worker.  The app's runtime
    # dependencies are installed there in the development environment, so bind
    # it explicitly or every adapter worker fails before importing its module.
    user_site = site.getusersitepackages()
    if user_site not in package_dirs:
        package_dirs.append(user_site)
    for index, package in enumerate(package_dirs):
        path = Path(package)
        if path.is_dir() and not path.is_relative_to("/usr"):
            dest = f"/runtime/packages-{index}"
            binds.append((str(path), dest))
            packages.append(dest)
    return binds, python, packages


def _cwd_paths(target: dict) -> list[Path]:
    roots = []
    for key in ("repo_path", "cwd"):
        if target.get(key):
            roots.append(Path(target[key]))
    for key in ("mcp", "mcp_server", "server", "mcp_config", "atreides"):
        nested = target.get(key)
        if isinstance(nested, dict) and nested.get("cwd"):
            roots.append(Path(nested["cwd"]))
    unique = sorted(set(roots), key=lambda p: len(p.parts))
    return [path for path in unique if not any(parent != path and parent in path.parents for parent in unique)]


def _stage_engine(engine: str, stage: Path) -> None:
    repo = Path(__file__).resolve().parents[3]
    choices = {
        "guardiant": ("engines/Guardiant",),
        "agentyc": ("engines/Agentyc/backend",),
        "entropy": ("engines/entropy-firewall",),
        "leviathan": ("engines/leviathan",),
    }
    suffixes = {
        "guardiant": {".js", ".mjs", ".cjs", ".json", ".yaml", ".yml", ".txt"},
    }
    for relative in choices.get(engine, ()):
        source = repo / relative
        if source.is_dir():
            snapshot_target(
                source,
                stage / relative,
                trusted=True,
                suffixes=suffixes.get(engine, {".py", ".json", ".yaml", ".yml", ".txt", ".csv"}),
            )


@contextmanager
def _prepare(argv: list[str], *, target: dict, engine: str, worker_input: bool = False):
    mode = execution_mode()
    receipt = _receipt(engine, mode)
    _record(receipt)
    try:
        policy = _require_supported(engine, target, mode)
        bounded = mode in {"hardened", APPROVED_EGRESS_MODE}
        binary = boundary_binary() if bounded else None
        if bounded and not binary:
            raise IsolationRefused("hardened OS boundary unavailable (requires Linux bubblewrap)")
        if policy is not None:
            receipt.update(policy.receipt_fields())
        if not argv or not all(isinstance(arg, str) and "\x00" not in arg for arg in argv):
            raise IsolationRefused("command must be a nonempty string argument list")
        with tempfile.TemporaryDirectory(prefix="er-worker-", dir="/tmp") as temp:
            stage = Path(temp)
            env = engine_env(engine)
            env["ER_EXECUTION_MODE"] = mode
            roots = _cwd_paths(target)
            cwd = target.get("repo_path") or target.get("cwd") or "/tmp"
            if mode == "local_unsafe":
                platform = str(Path(__file__).resolve().parents[2])
                env["ER_TARGET_ROOT"] = os.environ.get("ER_TARGET_ROOT") or os.pathsep.join(
                    str(root) for root in roots
                )
                if engine == "guardiant" and "GUARDIANT_PATH" not in env:
                    env["GUARDIANT_PATH"] = str(Path(__file__).resolve().parents[3] / "engines" / "Guardiant")
                if worker_input:
                    bootstrap = f"import sys;sys.path.insert(0,{platform!r});from app.runtime.worker import main;main()"
                    command = [sys.executable, "-I", "-c", bootstrap]
                else:
                    command = list(argv)
                yield _Recipe(command, str(cwd), env, receipt)
                return

            binds, python, packages = _runtime_bindings()
            # CPython builds with an absolute rpath (e.g. /opt/... on managed
            # runners) cannot find libpython inside the sandbox once the prefix
            # is re-rooted at /runtime/python; make the bound lib dir visible.
            if any(dest == "/runtime/python" for _, dest in binds):
                env["LD_LIBRARY_PATH"] = "/runtime/python/lib" + (
                    os.pathsep + env["LD_LIBRARY_PATH"] if env.get("LD_LIBRARY_PATH") else ""
                )
            snapshots = []
            for index, root in enumerate(roots):
                copy = stage / f"target-{index}"
                snapshots.append(snapshot_target(root, copy))
                binds.append((str(copy), str(root)))
            input_parents = []
            for name in ("trace_file", "output_file", "manifest_path", "config_path"):
                if target.get(name):
                    path = Path(target[name])
                    if any(path.is_relative_to(root) for root in roots):
                        continue
                    copy = stage / f"input-{name}"
                    copy.write_bytes(read_source_bytes(path.parent, path))
                    copy.chmod(0o444)
                    binds.append((str(copy), str(path)))
                    input_parents.append(path.parent)
            env["ER_TARGET_ROOT"] = os.pathsep.join(str(root) for root in roots + input_parents)
            if worker_input:
                snapshot_target(Path(__file__).resolve().parents[1], stage / "platform/app", trusted=True, suffixes={".py", ".json", ".yaml", ".yml", ".txt"})
                _stage_engine(engine, stage)
                binds.append((str(stage / "platform"), "/work/platform"))
                if (stage / "engines").is_dir():
                    binds.append((str(stage / "engines"), "/work/engines"))
                bootstrap = f"import sys;sys.path[:0]={packages + ['/work/platform']!r};from app.runtime.worker import main;main()"
                command = [python, "-I", "-c", bootstrap]
            else:
                command = list(argv)
                if command[0] in {sys.executable, "python", "python3", str(Path(sys.executable).resolve())}:
                    command[0] = python
            wrapped = [
                binary, "--unshare-all", "--die-with-parent", "--new-session", "--cap-drop", "ALL",
                "--ro-bind", "/usr", "/usr", "--proc", "/proc", "--dev", "/dev",
                "--tmpfs", "/tmp", "--dir", "/tmp/er-home",
            ]
            if mode == APPROVED_EGRESS_MODE:
                # The disposable host firewall named by the signed-off policy owns
                # network restriction. Bubblewrap still supplies the user/PID/
                # mount boundary and read-only target snapshots.
                wrapped.insert(2, "--share-net")
                network_runtime_paths = [
                    Path("/etc/resolv.conf"),
                    Path("/etc/hosts"),
                    Path("/etc/nsswitch.conf"),
                    Path("/etc/gai.conf"),
                    Path("/etc/ssl/certs"),
                    Path("/etc/pki/tls/certs"),
                ]
                available = [path for path in network_runtime_paths if path.exists()]
                parents: set[Path] = {Path("/etc")}
                for destination in available:
                    parent = destination.parent
                    while parent != Path("/") and parent != Path("/etc"):
                        parents.add(parent)
                        parent = parent.parent
                for directory in sorted(parents, key=lambda value: len(value.parts)):
                    wrapped += ["--dir", str(directory)]
                for destination in available:
                    wrapped += [
                        "--ro-bind", str(destination.resolve()), str(destination),
                    ]
            for path in ("/bin", "/sbin", "/lib", "/lib64"):
                if os.path.islink(path):
                    wrapped += ["--symlink", os.readlink(path), path]
                elif os.path.isdir(path):
                    wrapped += ["--ro-bind", path, path]
            for source, destination in binds:
                wrapped += ["--ro-bind", source, destination]
            wrapped += ["--chdir", str(cwd), "--"] + command
            receipt["snapshots"] = snapshots
            yield _Recipe(wrapped, "/tmp", env, receipt)
    except BaseException:
        receipt["status"] = "refused_or_failed"
        receipt["publishable"] = False
        raise


async def _run_async(recipe: _Recipe, data: bytes, timeout: float, max_output_bytes: int) -> CommandResult:
    options = sandbox_kwargs(allow_threads=True)
    options["env"] = recipe.env
    spawning = asyncio.create_task(asyncio.create_subprocess_exec(*recipe.argv, cwd=recipe.cwd, stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE, **options))
    try:
        proc = await asyncio.shield(spawning)
    except asyncio.CancelledError:
        proc = await spawning
        await terminate_process_group(proc)
        raise
    recipe.execution["worker_pid"] = proc.pid
    total = 0

    async def read(stream):
        nonlocal total
        chunks = []
        while chunk := await stream.read(65536):
            total += len(chunk)
            if total > max_output_bytes:
                raise IsolationRefused("worker output exceeds byte budget")
            chunks.append(chunk)
        return b"".join(chunks)

    async def feed():
        if data:
            proc.stdin.write(data)
            await proc.stdin.drain()
        proc.stdin.close()

    tasks = [asyncio.create_task(read(proc.stdout)), asyncio.create_task(read(proc.stderr)), asyncio.create_task(feed()), asyncio.create_task(proc.wait())]
    try:
        stdout, stderr, _, returncode = await asyncio.wait_for(asyncio.gather(*tasks), timeout=timeout)
        recipe.execution["status"] = "completed" if returncode == 0 else "failed"
        recipe.execution["isolation_satisfied"] = (
            returncode == 0
            and recipe.execution["mode"] in {"hardened", APPROVED_EGRESS_MODE}
            and (
                recipe.execution["mode"] != APPROVED_EGRESS_MODE
                or bool(recipe.execution.get("egress_policy_hash"))
            )
        )
        recipe.execution["publishable"] = recipe.execution["isolation_satisfied"]
        return CommandResult(stdout, stderr, returncode, recipe.execution)
    finally:
        await terminate_process_group(proc)
        for task in tasks:
            if not task.done():
                task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        recipe.execution["process_group_cleanup"] = True


def _run_sync(recipe: _Recipe, data: bytes, timeout: float, max_output_bytes: int) -> CommandResult:
    if os.name != "posix":
        # selectors.DefaultSelector cannot poll subprocess pipes on Windows
        # (they are not sockets); use communicate() with the same accounting.
        options = sandbox_kwargs(allow_threads=True)
        options["env"] = recipe.env
        proc = subprocess.Popen(recipe.argv, cwd=recipe.cwd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, **options)
        recipe.execution["worker_pid"] = proc.pid
        try:
            stdout, stderr = proc.communicate(input=data, timeout=timeout)
        except subprocess.TimeoutExpired:
            _kill_group(proc.pid)
            proc.wait()
            recipe.execution["process_group_cleanup"] = True
            raise TimeoutError("isolated worker timed out") from None
        recipe.execution["process_group_cleanup"] = True
        if len(stdout) + len(stderr) > max_output_bytes:
            raise IsolationRefused("worker output exceeds byte budget")
        recipe.execution["status"] = "completed" if proc.returncode == 0 else "failed"
        recipe.execution["isolation_satisfied"] = False
        return CommandResult(stdout, stderr, proc.returncode, recipe.execution)
    options = sandbox_kwargs(allow_threads=True)
    options["env"] = recipe.env
    proc = subprocess.Popen(recipe.argv, cwd=recipe.cwd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, **options)
    recipe.execution["worker_pid"] = proc.pid
    deadline = time.monotonic() + timeout
    buffers = {"stdout": bytearray(), "stderr": bytearray()}
    remaining = memoryview(data)
    total = 0
    try:
        with selectors.DefaultSelector() as sel:
            for label, stream in (("stdout", proc.stdout), ("stderr", proc.stderr)):
                os.set_blocking(stream.fileno(), False)
                sel.register(stream, selectors.EVENT_READ, label)
            if remaining:
                os.set_blocking(proc.stdin.fileno(), False)
                sel.register(proc.stdin, selectors.EVENT_WRITE, "stdin")
            else:
                proc.stdin.close()
            while sel.get_map():
                if time.monotonic() >= deadline:
                    raise TimeoutError("isolated worker timed out")
                for key, _ in sel.select(min(.05, max(0, deadline - time.monotonic()))):
                    if key.data == "stdin":
                        try:
                            written = os.write(key.fd, remaining[:65536])
                            remaining = remaining[written:]
                        except BrokenPipeError:
                            remaining = memoryview(b"")
                        if not remaining:
                            sel.unregister(key.fileobj)
                            proc.stdin.close()
                    else:
                        chunk = os.read(key.fd, 65536)
                        if not chunk:
                            sel.unregister(key.fileobj)
                            key.fileobj.close()
                        else:
                            total += len(chunk)
                            if total > max_output_bytes:
                                raise IsolationRefused("worker output exceeds byte budget")
                            buffers[key.data].extend(chunk)
            returncode = proc.wait(timeout=max(.001, deadline - time.monotonic()))
        recipe.execution["status"] = "completed" if returncode == 0 else "failed"
        recipe.execution["isolation_satisfied"] = (
            returncode == 0
            and recipe.execution["mode"] in {"hardened", APPROVED_EGRESS_MODE}
            and (
                recipe.execution["mode"] != APPROVED_EGRESS_MODE
                or bool(recipe.execution.get("egress_policy_hash"))
            )
        )
        recipe.execution["publishable"] = recipe.execution["isolation_satisfied"]
        return CommandResult(bytes(buffers["stdout"]), bytes(buffers["stderr"]), returncode, recipe.execution)
    finally:
        _kill_group(proc.pid)
        proc.wait()
        for stream in (proc.stdin, proc.stdout, proc.stderr):
            if stream is not None:
                stream.close()
        recipe.execution["process_group_cleanup"] = True


async def run_isolated_command(argv: list[str], *, repo_path=None, target=None, engine="command", timeout=60, max_output_bytes=MAX_OUTPUT_BYTES) -> CommandResult:
    config = confine_target(target if target is not None else {"repo_path": repo_path} if repo_path is not None else {})
    with _prepare(argv, target=config, engine=engine) as recipe:
        return await _run_async(recipe, b"", timeout, max_output_bytes)


def _decode(result: CommandResult, kind: str):
    try:
        response = json.loads(result.stdout)
    except (ValueError, UnicodeDecodeError):
        raise IsolationRefused("worker/boundary failed without a valid result envelope") from None
    if result.returncode != 0 or response.get("ok") is not True:
        import os as _os
        if _os.environ.get("ER_DEBUG_WORKER_STDERR"):
            import sys as _sys
            _sys.stderr.write("WORKER STDERR: " + result.stderr.decode(errors="replace")[-2000:] + " || OUT: " + result.stdout.decode(errors="replace")[-500:])
        # Do not embed stderr or provider response/credentials into API errors.
        raise IsolationRefused("isolated worker failed: " + str(response.get("error_type", "WorkerFailure")))
    data = response["result"]
    if kind == "dict":
        if not isinstance(data, dict):
            raise IsolationRefused("invalid worker dictionary result")
        data["execution"] = result.execution
        return data
    from app.schema.models import Finding
    if kind == "finding":
        findings = [Finding.model_validate(data)] if data is not None else []
    else:
        if not isinstance(data, list):
            raise IsolationRefused("invalid worker finding result")
        findings = [Finding.model_validate(value) for value in data]
    for finding in findings:
        finding.context = {**finding.context, "execution": result.execution}
    return (findings[0] if findings else None) if kind == "finding" else findings


def _adapter_timeout(timeout: float | None) -> float:
    if timeout is not None:
        return timeout
    return float(os.environ.get("ER_ADAPTER_TIMEOUT_SECONDS", "300"))


async def call_adapter(engine: str, operation: str, *args, kind="findings", timeout=None, **kwargs):
    if (engine, operation) not in OPERATIONS:
        raise IsolationRefused("unknown isolated adapter operation")
    config = _target_for(engine, operation, args, kwargs)
    if engine == "discovery" and isinstance(config.get("repo_path"), str):
        # The worker's cwd differs from the API process; hand it the resolved path.
        args = (config["repo_path"],) + tuple(args[1:])
    data = _json_input({"engine": engine, "operation": operation, "args": args, "kwargs": kwargs})
    with _prepare(["worker"], target=config, engine=engine, worker_input=True) as recipe:
        result = await _run_async(recipe, data, _adapter_timeout(timeout), MAX_OUTPUT_BYTES)
        if engine == "guardiant" and ("mock_output" in config or "output_file" in config):
            result.execution.update(publishable=False, status="synthetic_mock_input")
        return _decode(result, kind)


def call_adapter_sync(engine: str, operation: str, *args, kind="findings", timeout=None, **kwargs):
    if (engine, operation) not in OPERATIONS:
        raise IsolationRefused("unknown isolated adapter operation")
    config = _target_for(engine, operation, args, kwargs)
    if engine == "discovery" and isinstance(config.get("repo_path"), str):
        args = (config["repo_path"],) + tuple(args[1:])
    data = _json_input({"engine": engine, "operation": operation, "args": args, "kwargs": kwargs})
    with _prepare(["worker"], target=config, engine=engine, worker_input=True) as recipe:
        return _decode(_run_sync(recipe, data, _adapter_timeout(timeout), MAX_OUTPUT_BYTES), kind)


def isolated(engine: str, operation: str, *, kind="findings"):
    """Public adapter APIs always cross the worker boundary, including sync scans."""
    def decorate(function):
        if inspect.iscoroutinefunction(function):
            @functools.wraps(function)
            async def async_wrapper(*args, **kwargs):
                if worker_active():
                    return await function(*args, **kwargs)
                return await call_adapter(engine, operation, *args, kind=kind, **kwargs)
            return async_wrapper
        @functools.wraps(function)
        def sync_wrapper(*args, **kwargs):
            if worker_active():
                return function(*args, **kwargs)
            return call_adapter_sync(engine, operation, *args, kind=kind, **kwargs)
        return sync_wrapper
    return decorate

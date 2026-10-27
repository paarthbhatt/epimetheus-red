"""Subprocess hygiene and resource ceilings, NOT an OS isolation boundary.

Filesystem/network confinement is implemented by runtime.executor. These kwargs
only give a clean environment, a killable process group and POSIX rlimits. They
must never be presented as hardened isolation by themselves.
"""
from __future__ import annotations

import os
import signal
import subprocess
import tempfile
from pathlib import Path
from dataclasses import dataclass
from typing import Any

try:
    import resource
except ImportError:
    resource = None


@dataclass(frozen=True)
class ResourceLimits:
    cpu_seconds: int = 60
    address_space: int = 1536 * 1024 * 1024
    file_size: int = 16 * 1024 * 1024
    open_files: int = 128
    # Additional same-UID process/thread slots. RLIMIT_NPROC is UID-wide, so
    # setting it to 1/64 literally breaks on a populated desktop/API host.
    processes: int | None = 64


DEFAULT_LIMITS = ResourceLimits()


def minimal_env() -> dict[str, str]:
    """Never copy os.environ: target subprocesses receive no server credentials."""
    env = {
        # Node is installed under /usr/local/bin in the supported runtime; keep
        # the path explicit rather than inheriting the server's full PATH.
        "PATH": "/usr/local/bin:/usr/bin:/bin", "HOME": "/tmp/er-home", "TMPDIR": "/tmp",
        "LANG": "C.UTF-8", "LC_ALL": "C.UTF-8", "PYTHONDONTWRITEBYTECODE": "1",
        "PYTHONNOUSERSITE": "1", "GUARDIANT_ENABLE_AI": "0",
    }
    if os.name == "nt":
        # Windows child processes (including CPython itself) fail to start
        # without the system roots. Only machine-level paths are passed; no
        # user credentials or server configuration are inherited.
        for key in ("SystemRoot", "SystemDrive", "windir", "ComSpec", "PATHEXT", "TEMP", "TMP"):
            if key in os.environ:
                env[key] = os.environ[key]
        env["PATH"] = os.environ.get("PATH", env["PATH"])
        # Engines call Path.home(); give them a dedicated scratch profile
        # instead of failing with "Could not determine home directory".
        scratch = Path(tempfile.gettempdir()) / "er-home"
        try:
            scratch.mkdir(exist_ok=True)
        except OSError:
            scratch = Path(tempfile.gettempdir())
        env["USERPROFILE"] = str(scratch)
        env["HOME"] = str(scratch)
    return env


def engine_env(engine: str) -> dict[str, str]:
    """Only Guardiant's explicitly enabled, selected provider can receive a key.

    Target-command adapters must use minimal_env(), never this provider env.
    Hardened workers currently deny network entirely; approved egress needs a
    separate policy/proxy and cannot be enabled by target input.
    """
    env = minimal_env()
    if engine != "guardiant" or os.environ.get("GUARDIANT_ENABLE_AI") != "1":
        return env
    env["GUARDIANT_ENABLE_AI"] = "1"
    for key in (
        "GUARDIANT_AI_PROVIDER", "GUARDIANT_AI_BASE_URL", "GUARDIANT_AI_MODEL",
        "GUARDIANT_AI_MAX_TOKENS", "GUARDIANT_BIN", "GUARDIANT_PATH",
    ):
        if key in os.environ:
            env[key] = os.environ[key]
    key = os.environ.get("GUARDIANT_AI_API_KEY")
    if key:
        env["GUARDIANT_AI_API_KEY"] = key
    # Never cascade the verifier HCNSEC_* key/endpoint into a different engine.
    return env


def apply_resource_limits(limits: ResourceLimits = DEFAULT_LIMITS) -> None:
    if resource is None:
        raise RuntimeError("POSIX resource ceilings unavailable")
    # Failure is not silently ignored and reported as a protected worker.
    for res, value in (
        (resource.RLIMIT_CPU, limits.cpu_seconds),
        (resource.RLIMIT_AS, limits.address_space),
        (resource.RLIMIT_FSIZE, limits.file_size),
        (resource.RLIMIT_NOFILE, limits.open_files),
        (resource.RLIMIT_CORE, 0),
    ):
        _, hard = resource.getrlimit(res)
        ceiling = value if hard == resource.RLIM_INFINITY else min(value, hard)
        resource.setrlimit(res, (ceiling, ceiling))
    if limits.processes is not None and hasattr(resource, "RLIMIT_NPROC"):
        _, hard = resource.getrlimit(resource.RLIMIT_NPROC)
        ceiling = limits.processes if hard == resource.RLIM_INFINITY else min(limits.processes, hard)
        resource.setrlimit(resource.RLIMIT_NPROC, (ceiling, ceiling))


def _uid_thread_count() -> int:
    import sys
    from pathlib import Path
    if sys.platform != "linux":
        return 0
    total = 0
    for entry in Path("/proc").iterdir():
        if not entry.name.isdigit():
            continue
        try:
            fields = dict(line.split(":", 1) for line in (entry / "status").read_text().splitlines() if ":" in line)
            if int(fields["Uid"].split()[0]) == os.getuid():
                total += int(fields["Threads"])
        except (FileNotFoundError, ProcessLookupError):
            continue
        except (PermissionError, KeyError, ValueError):
            raise RuntimeError("cannot establish same-UID process budget") from None
    return total


def sandbox_kwargs(limits: ResourceLimits | None = None, *, allow_threads: bool = False) -> dict[str, Any]:
    """Clean env and process group plus rlimits; allow_threads is compatibility only.

    No ER_SANDBOX=off bypass in hardened/default mode. Explicit local_unsafe can
    turn off resource ceilings, but retains env stripping and group cleanup.
    """
    kwargs: dict[str, Any] = {"env": minimal_env(), "start_new_session": True, "close_fds": True}
    disabled = os.environ.get("ER_EXECUTION_MODE") == "local_unsafe" and os.environ.get("ER_SANDBOX", "1").lower() in {"0", "false", "off"}
    if os.name == "posix" and resource is not None and not disabled:
        selected = limits or DEFAULT_LIMITS
        if selected.processes is not None:
            import sys
            from dataclasses import replace
            active = getattr(sys.modules.get("app.runtime.executor"), "_WORKER_ACTIVE", False)
            # A namespace worker inherits the parent's hard ceiling. Its /proc
            # cannot count hidden host threads; do not lower that cap to 64.
            selected = replace(selected, processes=None if active else _uid_thread_count() + selected.processes)
        kwargs["preexec_fn"] = lambda: apply_resource_limits(selected)
    return kwargs


async def terminate_process_group(proc) -> None:
    from app.runtime.executor import terminate_process_group as terminate
    await terminate(proc)


def terminate_process_group_sync(proc, *, wait_timeout: float = 2.0) -> None:
    """Synchronously tear down a subprocess and every descendant in its group."""
    try:
        os.killpg(proc.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass
    try:
        proc.wait(timeout=wait_timeout)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait(timeout=wait_timeout)

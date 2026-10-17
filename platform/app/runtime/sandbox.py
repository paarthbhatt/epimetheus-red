"""POSIX resource limits for subprocesses launched by security adapters.

This is a containment layer, not a container boundary. It limits the child
process's address space, CPU, output file size, open descriptors, and process
creation. Production deployments still need an OS/container sandbox.
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Any

try:  # pragma: no cover - resource is POSIX-only
    import resource
except ImportError:  # pragma: no cover
    resource = None  # type: ignore[assignment]


@dataclass(frozen=True)
class ResourceLimits:
    address_space: int = 512 * 1024 * 1024
    cpu_seconds: int = 60
    file_size: int = 10 * 1024 * 1024
    open_files: int = 64
    processes: int = 1


DEFAULT_LIMITS = ResourceLimits()


def apply_resource_limits(limits: ResourceLimits = DEFAULT_LIMITS) -> None:
    """Apply limits in a child-process pre-exec hook.

    A best-effort application is intentional: kernels may omit a particular
    RLIMIT or reject a lower hard limit in restricted runtimes. The limits that
    the host permits are still enforced before the child executes its command.
    """
    if resource is None:
        return
    requested = (
        ("RLIMIT_AS", limits.address_space),
        ("RLIMIT_CPU", limits.cpu_seconds),
        ("RLIMIT_FSIZE", limits.file_size),
        ("RLIMIT_NOFILE", limits.open_files),
        ("RLIMIT_NPROC", limits.processes),
    )
    for name, value in requested:
        kind = getattr(resource, name, None)
        if kind is None:
            continue
        try:
            resource.setrlimit(kind, (value, value))
        except (OSError, ValueError):
            # Keep launching safely where possible if a host policy disallows
            # one specific limit; never turn the hook into an application bug.
            continue


def sandbox_kwargs(limits: ResourceLimits = DEFAULT_LIMITS) -> dict[str, Any]:
    """Return subprocess kwargs for the current platform."""
    if os.name != "posix" or resource is None:
        return {}
    return {"preexec_fn": lambda: apply_resource_limits(limits)}

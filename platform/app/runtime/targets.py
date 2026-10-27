"""Fail-closed repository scope checks and race-resistant source reads.

Hardened execution requires ER_TARGET_ROOT (os.pathsep-separated directories).
ER_EXECUTION_MODE=local_unsafe is an explicit single-operator escape hatch,
not a hosted isolation guarantee. System and credential paths stay refused.
"""
from __future__ import annotations

import os
from pathlib import Path

_BLOCKED_ROOTS = (
    "/bin", "/boot", "/dev", "/etc", "/lib", "/lib64", "/proc", "/root",
    "/sbin", "/sys", "/usr", "/var", "/run",
)
_CREDENTIAL_DIRS = {".ssh", ".aws", ".azure", ".config", ".gnupg", ".kube", ".hermes"}


class TargetRefused(ValueError):
    """The requested filesystem input is outside the permitted boundary."""


def _check_sensitive(path: Path) -> None:
    if path == Path("/") or path in {Path("/home"), Path.home().resolve()}:
        raise TargetRefused("refusing a system/home directory")
    if any(path == Path(root) or Path(root) in path.parents for root in _BLOCKED_ROOTS):
        raise TargetRefused("refusing a system path or descendant")
    if _CREDENTIAL_DIRS.intersection(path.parts):
        raise TargetRefused("refusing a credential directory or descendant")


def allowed_roots() -> list[Path]:
    raw = os.environ.get("ER_TARGET_ROOT", "")
    if not raw.strip():
        if os.environ.get("ER_EXECUTION_MODE") == "local_unsafe":
            return []
        raise TargetRefused("hardened filesystem inputs require ER_TARGET_ROOT")
    roots: list[Path] = []
    for part in raw.split(os.pathsep):
        if not part.strip():
            raise TargetRefused("invalid empty ER_TARGET_ROOT entry")
        try:
            root = Path(part).expanduser().resolve(strict=True)
        except (OSError, RuntimeError, ValueError):
            raise TargetRefused("ER_TARGET_ROOT contains an inaccessible root") from None
        if not root.is_dir():
            raise TargetRefused("ER_TARGET_ROOT entries must be directories")
        _check_sensitive(root)
        roots.append(root)
    return roots


def _resolve(path: str | os.PathLike[str], *, directory: bool) -> Path:
    if not isinstance(path, (str, os.PathLike)) or not str(path).strip():
        raise TargetRefused("target path must be a nonempty filesystem path")
    try:
        resolved = Path(path).expanduser().resolve(strict=True)
    except (OSError, RuntimeError, ValueError):
        raise TargetRefused("target path does not exist or is inaccessible") from None
    _check_sensitive(resolved)
    if not (resolved.is_dir() if directory else resolved.is_file()):
        raise TargetRefused("target path is not a directory" if directory else "input is not a regular file")
    roots = allowed_roots()
    if roots and not any(resolved == root or root in resolved.parents for root in roots):
        raise TargetRefused("target path is outside ER_TARGET_ROOT")
    return resolved


def resolve_target(repo_path: str | os.PathLike[str]) -> Path:
    """Resolve a repository directory inside the explicit operator allowlist."""
    return _resolve(repo_path, directory=True)


def resolve_input_file(path: str | os.PathLike[str]) -> Path:
    """Resolve a non-repository file input against the same boundary."""
    return _resolve(path, directory=False)


# These inputs are never copied into a target/engine workspace. Skipping them is
# declared in the execution receipt, not a claim that a full credential scan ran.
IGNORED_DIRS = _CREDENTIAL_DIRS | {
    ".git", ".venv", "venv", "__pycache__", ".pytest_cache", ".agents",
    ".multica", ".waves", ".prowl", "node_modules",
}
MAX_FILE_BYTES = 4 * 1024 * 1024
MAX_TARGET_BYTES = 128 * 1024 * 1024
MAX_TARGET_FILES = 10000


def credential_file(name: str) -> bool:
    lowered = name.lower()
    return (
        lowered.startswith(".env") or lowered in {".api_key", "credentials", "credentials.json"}
        or lowered.endswith((".pem", ".key", ".p12", ".pfx", ".db", ".sqlite", ".sqlite3"))
        or lowered.startswith(("id_rsa", "id_ed25519", "id_ecdsa"))
    )


def confine_target(target: dict) -> dict:
    """Check every filesystem alias, then remove aliases rather than restoring one.

    A refusal is terminal. Callers must not continue with the original config.
    Only explicit file/cwd fields are interpreted as paths; arbitrary trace data
    (such as a tool's proposed /etc path) remains inert JSON data.
    """
    if not isinstance(target, dict):
        raise TargetRefused("target configuration must be a dictionary")
    result = dict(target)
    aliases = []
    for name in ("repo_path", "path", "target"):
        if name in result and result[name] is not None:
            aliases.append(resolve_target(result[name]))
    if aliases:
        if any(path != aliases[0] for path in aliases[1:]):
            raise TargetRefused("conflicting repository aliases")
        result["repo_path"] = str(aliases[0])
    result.pop("path", None)
    result.pop("target", None)
    base = Path(result["repo_path"]) if result.get("repo_path") else None

    def checked(value, *, directory=False):
        if not isinstance(value, (str, os.PathLike)):
            raise TargetRefused("filesystem input must be a path")
        path = Path(value).expanduser()
        if not path.is_absolute() and base is not None:
            path = base / path
        if directory:
            return str(resolve_target(path))
        if credential_file(path.name):
            raise TargetRefused("credential files are not accepted as runtime inputs")
        return str(resolve_input_file(path))

    for name in ("trace_file", "output_file", "manifest_path", "config_path"):
        if name in result:
            result[name] = checked(result[name])
    if "cwd" in result and result["cwd"] is not None:
        result["cwd"] = checked(result["cwd"], directory=True)
    for name in ("mcp", "mcp_server", "server", "mcp_config", "atreides"):
        if isinstance(result.get(name), dict):
            nested = dict(result[name])
            if nested.get("cwd") is not None:
                nested["cwd"] = checked(nested["cwd"], directory=True)
            result[name] = nested
    return result


def _open_directory(path: Path) -> int:
    """Open each ancestor with O_NOFOLLOW: a post-check symlink swap fails closed."""
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC
    fd = os.open("/", flags)
    try:
        for part in path.absolute().parts[1:]:
            nxt = os.open(part, flags, dir_fd=fd)
            os.close(fd)
            fd = nxt
        return fd
    except OSError:
        os.close(fd)
        raise TargetRefused("source directory changed or contains a symlink") from None


def _read_regular(fd: int, name: str) -> bytes:
    import stat
    child = None
    try:
        child = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC, dir_fd=fd)
        info = os.fstat(child)
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
            raise TargetRefused("source input is a link or non-regular file")
        if info.st_size > MAX_FILE_BYTES:
            raise TargetRefused("source file exceeds snapshot byte budget")
        data = bytearray()
        while True:
            chunk = os.read(child, min(65536, MAX_FILE_BYTES + 1 - len(data)))
            if not chunk:
                return bytes(data)
            data.extend(chunk)
            if len(data) > MAX_FILE_BYTES:
                raise TargetRefused("source file exceeds snapshot byte budget")
    except OSError:
        raise TargetRefused("source input changed or contains a symlink") from None
    finally:
        if child is not None:
            os.close(child)


def _windows_read_bytes(root: Path, rel_parts: tuple[str, ...]) -> bytes:
    """Best-effort Windows fallback for the openat/O_NOFOLLOW read chain.

    Windows lacks O_NOFOLLOW/dir_fd, so the pinned-descriptor chain cannot be
    reproduced. This fails closed on any symlink/hardlink/non-regular file
    observed at call time (lstat-based); the TOCTOU window that O_NOFOLLOW
    closes on POSIX remains open on Windows, which is why hardened execution
    is only ever claimed on Linux.
    """
    import stat

    current = root
    for part in rel_parts[:-1]:
        current = current / part
        info = os.lstat(current)
        if stat.S_ISLNK(info.st_mode) or not stat.S_ISDIR(info.st_mode):
            raise TargetRefused("source directory changed or contains a symlink")
    leaf = root.joinpath(*rel_parts)
    info = os.lstat(leaf)
    if stat.S_ISLNK(info.st_mode) or not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
        raise TargetRefused("source input is a link or non-regular file")
    if info.st_size > MAX_FILE_BYTES:
        raise TargetRefused("source file exceeds snapshot byte budget")
    data = bytearray()
    with open(leaf, "rb") as handle:
        while True:
            chunk = handle.read(65536)
            if not chunk:
                return bytes(data)
            data.extend(chunk)
            if len(data) > MAX_FILE_BYTES:
                raise TargetRefused("source file exceeds snapshot byte budget")


def read_source_bytes(root: Path, path: Path) -> bytes:
    """Read a source leaf through pinned directory descriptors, never following links."""
    root = Path(root).absolute()
    path = Path(path).absolute()
    try:
        rel = path.relative_to(root)
    except ValueError:
        raise TargetRefused("source leaf is outside its repository") from None
    if not rel.parts or any(part in {"..", "."} for part in rel.parts):
        raise TargetRefused("invalid source leaf")
    if any(part in IGNORED_DIRS for part in rel.parts) or credential_file(rel.name):
        raise TargetRefused("credential/dependency inputs are excluded from source reads")
    if not hasattr(os, "O_NOFOLLOW") or not hasattr(os, "O_DIRECTORY"):
        return _windows_read_bytes(root, rel.parts)
    fd = _open_directory(root)
    try:
        for part in rel.parts[:-1]:
            nxt = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC, dir_fd=fd)
            os.close(fd)
            fd = nxt
        return _read_regular(fd, rel.name)
    except OSError:
        raise TargetRefused("source ancestor changed or contains a symlink") from None
    finally:
        os.close(fd)


def read_source_text(root: Path, path: Path, *, encoding="utf-8", errors="replace") -> str:
    return read_source_bytes(root, path).decode(encoding, errors)


def read_target_text(repo: str | os.PathLike[str], relative: str | os.PathLike[str], *, encoding="utf-8", errors="replace") -> str:
    """Read an allowlisted repository-relative UTF-8 source file (at most 4 MiB).

    API for verifier snippets/provenance: read_target_text(repo, "src/app.py").
    Raises TargetRefused for absolute paths, any '..' component, credentials,
    symlinks (including ancestors), hardlinks, special files or budget excess.
    No path normalization can turn an absolute/traversing source token valid.
    """
    if not isinstance(relative, (str, os.PathLike)) or not str(relative):
        raise TargetRefused("source name must be a nonempty relative path")
    rel = Path(relative)
    if rel.is_absolute() or ".." in rel.parts or not rel.parts:
        raise TargetRefused("source name must be relative and contain no traversal")
    root = resolve_target(repo)
    return read_source_text(root, root / rel, encoding=encoding, errors=errors)


def source_files(root: Path, *, suffixes=None, ignored_dirs=()) -> list[Path]:
    """Enumerate regular leaves through directory FDs and reject filesystem aliases."""
    import stat
    root = Path(root).absolute()
    found = []
    ignored = IGNORED_DIRS | set(ignored_dirs)
    count = 0

    def walk(fd: int, relative: Path, depth: int):
        nonlocal count
        if depth > 64:
            raise TargetRefused("source tree exceeds depth budget")
        with os.scandir(fd) as entries:
            names = sorted(entry.name for entry in entries)
        for name in names:
            if name in ignored or credential_file(name):
                continue
            info = os.stat(name, dir_fd=fd, follow_symlinks=False)
            rel = relative / name
            if stat.S_ISLNK(info.st_mode):
                raise TargetRefused("source tree contains a symlink")
            if stat.S_ISDIR(info.st_mode):
                child = os.open(name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC, dir_fd=fd)
                try:
                    walk(child, rel, depth + 1)
                finally:
                    os.close(child)
            elif not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
                raise TargetRefused("source tree contains a link or special file")
            else:
                count += 1
                if count > MAX_TARGET_FILES:
                    raise TargetRefused("source tree exceeds file budget")
                if suffixes is None or Path(name).suffix in suffixes:
                    found.append(root / rel)

    fd = _open_directory(root)
    try:
        walk(fd, Path(), 0)
    except OSError:
        raise TargetRefused("source tree changed during enumeration") from None
    finally:
        os.close(fd)
    return found


def snapshot_target(root: Path, destination: Path, *, trusted=False, suffixes=None) -> dict:
    """Make a private regular-file snapshot, excluding credentials and dependencies.

    trusted=True is reserved for the installed platform/engine code selected by
    the executor, never for a request-provided path. The subprocess gets a RO
    bind of this copy, not a bind of the live customer tree.
    """
    root = Path(root).absolute() if trusted else resolve_target(root)
    destination = Path(destination)
    destination.mkdir(parents=True, exist_ok=False)
    total = 0
    files = source_files(root, suffixes=suffixes)
    for path in files:
        data = read_source_bytes(root, path)
        total += len(data)
        if total > MAX_TARGET_BYTES:
            raise TargetRefused("snapshot exceeds aggregate byte budget")
        out = destination / path.relative_to(root)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(data)
        out.chmod(0o444)
    return {"files": len(files), "bytes": total, "excluded": "credentials, VCS and dependency directories"}

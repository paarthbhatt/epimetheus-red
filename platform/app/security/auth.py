"""Control-plane authentication for state-changing API routes.

Policy (see BATCAVE-126):
  * The five mutating routes depend on ``require_write_auth``.
  * Token source: ``EPIM_API_TOKEN`` from the process environment, falling
    back to a single line in ``~/.hermes/.env`` (parsed with the stdlib only —
    no new dependency). Never hardcoded, never committed.
  * Token UNSET  -> loopback (127.0.0.1 / ::1) allowed, non-loopback -> 401.
    Preserves the zero-config local-dev experience.
  * Token SET    -> every mutating request must carry a matching
    ``Authorization: Bearer <token>`` header regardless of origin. Compared in
    constant time (``hmac.compare_digest``).
  * GET routes and /health never depend on this and stay public.
"""
from __future__ import annotations

import hmac
import os
from pathlib import Path

from fastapi import Depends, HTTPException, Request

_TOKEN_ENV = "EPIM_API_TOKEN"
# "testclient" is the synthetic peer that Starlette's in-process TestClient
# reports; such calls never traverse a socket and the string cannot appear on
# a real peer address, so it is loopback-equivalent for the no-token dev path.
_LOOPBACK_HOSTS = frozenset({"127.0.0.1", "::1", "localhost", "testclient"})


def _read_env_file_token(path: Path) -> str | None:
    """Return EPIM_API_TOKEN from a ``KEY=VALUE`` dotenv file, or None.

    Minimal stdlib parser: ignores blank lines and ``#`` comments, strips a
    single pair of surrounding quotes, and honours an optional ``export``
    prefix. Deliberately avoids a python-dotenv dependency.
    """
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return None
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[len("export "):].lstrip()
        key, sep, value = line.partition("=")
        if not sep or key.strip() != _TOKEN_ENV:
            continue
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        return value or None
    return None


def get_api_token() -> str | None:
    """Resolve the configured write token, or None when unset.

    Process environment wins; ``~/.hermes/.env`` is a convenience fallback.
    Read on every call so tests can monkeypatch the environment and so the
    operator can rotate the token without a code change.
    """
    token = os.environ.get(_TOKEN_ENV)
    if token:
        return token
    return _read_env_file_token(Path.home() / ".hermes" / ".env")


def _is_loopback(request: Request) -> bool:
    client = request.client
    return bool(client and client.host in _LOOPBACK_HOSTS)


def _extract_bearer(request: Request) -> str | None:
    header = request.headers.get("authorization", "")
    scheme, _, credential = header.partition(" ")
    if scheme.lower() != "bearer" or not credential:
        return None
    return credential.strip()


async def require_write_auth(request: Request) -> None:
    """FastAPI dependency guarding state-changing routes.

    Raises 401 for unauthorized requests; returns None when allowed.
    """
    token = get_api_token()

    if not token:
        # Zero-config local dev: loopback only.
        if _is_loopback(request):
            return
        raise HTTPException(
            status_code=401,
            detail=(
                "Control-plane write access requires EPIM_API_TOKEN for "
                "non-loopback requests. Set the token or call from 127.0.0.1."
            ),
            headers={"WWW-Authenticate": "Bearer"},
        )

    presented = _extract_bearer(request)
    if presented is None or not hmac.compare_digest(presented, token):
        raise HTTPException(
            status_code=401,
            detail="Invalid or missing bearer token.",
            headers={"WWW-Authenticate": "Bearer"},
        )


# Convenience object for router/handler wiring.
WriteAuth = Depends(require_write_auth)

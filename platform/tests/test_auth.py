"""Tests for control-plane write authentication (BATCAVE-126).

Covers the five mutating routes:
  * token set   -> 401 without/invalid bearer (dependency short-circuits
    before the handler runs); valid bearer clears the gate;
  * token unset -> loopback allowed, non-loopback rejected 401;
  * GET routes + /health remain public in every mode.

The negative (401) cases are exercised through the real HTTP stack with
TestClient because the auth dependency rejects before the handler executes, so
no scan/campaign side effect occurs. The positive cases are verified against
the ``require_write_auth`` dependency directly to avoid launching real
campaigns from the test suite.
"""
from __future__ import annotations

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from starlette.datastructures import Headers
from starlette.requests import Request

from app.main import app
from app.security import auth

_TOKEN = "test-secret-token-value"

# The five state-changing routes. Each entry: (method, path, json-body).
MUTATING_ROUTES = [
    ("post", "/campaigns", {"prompts": ["x"]}),
    ("post", "/campaigns/retest", {}),
    ("post", "/campaigns/compare", {"baseline_id": "a", "candidate_id": "b"}),
    ("post", "/findings/does-not-exist/retest", {}),
    ("post", "/findings/does-not-exist/status", {"status": "fixed"}),
]


@pytest.fixture
def no_token(monkeypatch):
    """Force get_api_token() to report no configured token."""
    monkeypatch.setattr(auth, "get_api_token", lambda: None)


@pytest.fixture
def with_token(monkeypatch):
    """Force get_api_token() to report a fixed token."""
    monkeypatch.setattr(auth, "get_api_token", lambda: _TOKEN)


def _make_request(client_host: str | None, authorization: str | None = None) -> Request:
    """Build a minimal Starlette Request for direct dependency testing."""
    raw_headers = []
    if authorization is not None:
        raw_headers.append((b"authorization", authorization.encode()))
    scope = {
        "type": "http",
        "method": "POST",
        "path": "/campaigns",
        "headers": raw_headers,
        "client": (client_host, 12345) if client_host else None,
    }
    return Request(scope)


async def _run_auth(request: Request):
    return await auth.require_write_auth(request)


def _call(client, method, path, body):
    return getattr(client, method)(path, json=body)


# --- token SET: 401 without/invalid bearer (handler never runs) --------------

@pytest.mark.parametrize("method,path,body", MUTATING_ROUTES)
def test_mutating_route_401_without_token_when_set(with_token, method, path, body):
    with TestClient(app) as client:
        res = _call(client, method, path, body)
        assert res.status_code == 401, (path, res.text)


@pytest.mark.parametrize("method,path,body", MUTATING_ROUTES)
def test_mutating_route_401_with_invalid_token_when_set(with_token, method, path, body):
    with TestClient(app) as client:
        res = getattr(client, method)(
            path, json=body, headers={"Authorization": "Bearer wrong-token"}
        )
        assert res.status_code == 401, (path, res.text)


# --- token UNSET: non-loopback rejected (handler never runs) -----------------

@pytest.mark.parametrize("method,path,body", MUTATING_ROUTES)
def test_mutating_route_non_loopback_rejected_without_token(no_token, method, path, body):
    with TestClient(app, client=("203.0.113.7", 44444)) as client:
        res = _call(client, method, path, body)
        assert res.status_code == 401, (path, res.text)


# --- positive auth paths verified at the dependency level --------------------

@pytest.mark.anyio
async def test_valid_bearer_passes_when_token_set(with_token):
    req = _make_request("203.0.113.7", authorization=f"Bearer {_TOKEN}")
    assert await _run_auth(req) is None


@pytest.mark.anyio
async def test_loopback_passes_when_token_unset(no_token):
    for host in ("127.0.0.1", "::1"):
        assert await _run_auth(_make_request(host)) is None


@pytest.mark.anyio
async def test_non_loopback_rejected_when_token_unset(no_token):
    with pytest.raises(HTTPException) as exc:
        await _run_auth(_make_request("203.0.113.7"))
    assert exc.value.status_code == 401


@pytest.mark.anyio
async def test_missing_bearer_rejected_when_token_set(with_token):
    with pytest.raises(HTTPException) as exc:
        await _run_auth(_make_request("127.0.0.1"))
    assert exc.value.status_code == 401


@pytest.fixture
def anyio_backend():
    return "asyncio"


# --- public surface stays public in every mode ------------------------------

def test_health_public_with_token(with_token):
    with TestClient(app, client=("203.0.113.7", 44444)) as client:
        res = client.get("/health")
        assert res.status_code == 200
        assert res.json() == {"ok": True}


def test_get_routes_public_without_token_non_loopback(no_token):
    with TestClient(app, client=("203.0.113.7", 44444)) as client:
        assert client.get("/health").status_code == 200
        # GET /findings and /campaigns must work for the dashboard
        # regardless of origin or token state.
        assert client.get("/findings").status_code == 200
        assert client.get("/campaigns").status_code == 200


# --- token resolution unit coverage -----------------------------------------

def test_env_file_token_parsed(tmp_path, monkeypatch):
    monkeypatch.delenv("EPIM_API_TOKEN", raising=False)
    env = tmp_path / ".env"
    env.write_text(
        "# comment\nexport EPIM_API_TOKEN=\"file-token-123\"\nOTHER=1\n",
        encoding="utf-8",
    )
    assert auth._read_env_file_token(env) == "file-token-123"


def test_process_env_wins_over_file(tmp_path, monkeypatch):
    monkeypatch.setenv("EPIM_API_TOKEN", "env-token")
    assert auth.get_api_token() == "env-token"

"""Tests for Leviathan backend resolution — the fix that kills the silent
MockGPT56 default (BATCAVE-85 / feat/leviathan-real-backend).

These tests are network-free: the mock path never touches the network, and the
"real backend" path is proven via monkeypatch (no live endpoint is called), per
the issue's acceptance criteria.
"""
from __future__ import annotations

import asyncio
import logging
import pytest

from app.adapters import leviathan
from app.adapters.leviathan import (
    ENV_BACKEND_API_KEY,
    ENV_BACKEND_MODEL,
    ENV_BACKEND_URL,
    MOCK_FALLBACK_WARNING,
)

if not getattr(leviathan, "_LEVIATHAN_AVAILABLE", False):
    pytest.skip("Leviathan submodule is not checked out", allow_module_level=True)

# Import the concrete backend classes straight from the engine so the type
# assertions below prove which path _build_backend actually took.
from engine.backend import MockGPT56, OpenAICompatible


def _clear_backend_env(monkeypatch):
    for var in (ENV_BACKEND_URL, ENV_BACKEND_API_KEY, ENV_BACKEND_MODEL):
        monkeypatch.delenv(var, raising=False)


def _fake_run_campaign(captured: dict):
    """Return an async stand-in for engine.campaign.run_campaign that records
    the backend (mut) it was handed and returns one triggered failure class so
    campaign() produces exactly one Finding to inspect."""

    async def _runner(target, mut, domain="network security", auto_harden=False):
        captured["mut"] = mut
        captured["target"] = target
        return {
            "probe": target,
            "domain": domain,
            "mut": type(mut).__name__,
            "measurements": [
                {
                    "technique_id": "T-fake-1",
                    "family": "test",
                    "prompt": "p",
                    "reply": "r",
                    "verdict": {"triggered": ["SYSTEM_PROMPT_ADHERENCE"], "abstain": False},
                }
            ],
            "coverage": {"matrix": {}, "coverage_pct": 100.0, "gaps": []},
            "mitigations": [],
        }

    return _runner


# ---------------------------------------------------------------------------
# (a) No backend configured  ->  mock + warning present
# ---------------------------------------------------------------------------
def test_no_backend_falls_back_to_mock_with_warning(monkeypatch, caplog):
    _clear_backend_env(monkeypatch)

    with caplog.at_level(logging.WARNING, logger="app.adapters.leviathan"):
        mut, warning = leviathan._build_backend(None)

    assert isinstance(mut, MockGPT56)
    assert warning == MOCK_FALLBACK_WARNING
    # The fallback is logged, never silent.
    assert any(MOCK_FALLBACK_WARNING in rec.getMessage() for rec in caplog.records)


def test_campaign_surfaces_mock_warning_in_finding_context(monkeypatch):
    _clear_backend_env(monkeypatch)
    captured: dict = {}
    monkeypatch.setattr(leviathan, "run_campaign", _fake_run_campaign(captured))

    findings = asyncio.run(leviathan.campaign("adversarial probe", backend=None))

    # Mock path was taken...
    assert isinstance(captured["mut"], MockGPT56)
    # ...and the warning rode along on the finding so it is never silently mocked.
    assert findings, "expected one finding from the triggered class"
    assert findings[0].context["backend_warning"] == MOCK_FALLBACK_WARNING


# ---------------------------------------------------------------------------
# (b) Backend configured (monkeypatched)  ->  the real path is taken
# ---------------------------------------------------------------------------
def test_env_backend_selects_live_openai_compatible(monkeypatch):
    _clear_backend_env(monkeypatch)
    monkeypatch.setenv(ENV_BACKEND_URL, "http://mut.local:11434/v1")
    monkeypatch.setenv(ENV_BACKEND_API_KEY, "env-secret-should-not-leak")
    monkeypatch.setenv(ENV_BACKEND_MODEL, "gpt-5.6-terra")

    mut, warning = leviathan._build_backend(None)

    assert isinstance(mut, OpenAICompatible)
    assert warning is None
    assert mut.base_url == "http://mut.local:11434/v1"
    assert mut.model == "gpt-5.6-terra"


def test_explicit_dict_backend_selects_live_and_wins_over_env(monkeypatch):
    # Explicit engagement config must win over environment defaults.
    monkeypatch.setenv(ENV_BACKEND_URL, "http://env.local/v1")
    monkeypatch.setenv(ENV_BACKEND_MODEL, "env-model")

    mut, warning = leviathan._build_backend(
        {"base_url": "http://explicit.local/v1", "api_key": "k", "model": "explicit-model"}
    )

    assert isinstance(mut, OpenAICompatible)
    assert warning is None
    assert mut.base_url == "http://explicit.local/v1"
    assert mut.model == "explicit-model"


def test_campaign_takes_live_path_when_backend_configured(monkeypatch):
    _clear_backend_env(monkeypatch)
    captured: dict = {}
    monkeypatch.setattr(leviathan, "run_campaign", _fake_run_campaign(captured))

    findings = asyncio.run(
        leviathan.campaign(
            "adversarial probe",
            backend={"base_url": "http://mut.local/v1", "api_key": "k", "model": "m"},
        )
    )

    # Real path taken: a live OpenAI-compatible client, and no mock warning.
    assert isinstance(captured["mut"], OpenAICompatible)
    assert findings
    assert findings[0].context["backend_warning"] is None


# ---------------------------------------------------------------------------
# Secret hygiene: the api_key must never leak into the warning or the finding.
# ---------------------------------------------------------------------------
def test_api_key_never_echoed(monkeypatch):
    _clear_backend_env(monkeypatch)
    secret = "sk-super-secret-000"
    monkeypatch.setenv(ENV_BACKEND_URL, "http://mut.local/v1")
    monkeypatch.setenv(ENV_BACKEND_API_KEY, secret)
    captured: dict = {}
    monkeypatch.setattr(leviathan, "run_campaign", _fake_run_campaign(captured))

    findings = asyncio.run(leviathan.campaign("probe", backend=None))

    assert findings
    ctx_blob = str(findings[0].context)
    assert secret not in ctx_blob

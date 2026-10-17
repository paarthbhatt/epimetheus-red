"""Shared collection guards for optional engine/demo integration tests."""
from __future__ import annotations

import pytest


def pytest_runtest_setup(item: pytest.Item) -> None:
    """Skip protected optional-integration tests before their body executes.

    ``test_correlate.py`` imports ``pytest`` only inside its missing-checkout
    branch.  The fallback demo fixture means that branch is not entered on a
    clean clone, so check the optional engines here before the test body can
    attempt to use them.
    """
    if item.name == "test_demo_target_campaign_yields_cross_engine_chain":
        from app.adapters import agentyc, leviathan

        if not getattr(agentyc, "_AGENTYC_AVAILABLE", False):
            pytest.skip("Agentyc submodule is not checked out")
        if not getattr(leviathan, "_LEVIATHAN_AVAILABLE", False):
            pytest.skip("Leviathan submodule is not checked out")

    if item.name in {
        "test_retest_engagement_shows_resolved_and_posture_delta",
        "test_retest_engagement_unknown_id_raises",
    }:
        from tests.demo_paths import demo_hardened_path

        hardened = demo_hardened_path()
        if not hardened.is_dir():
            pytest.skip(f"optional demo-target-hardened checkout/fixture unavailable at {hardened}")

"""Environment guards for tests that need real external configuration.

These are *configuration* checks, not checkout checks: they answer "can this
machine actually run the thing", never "is the submodule present".
"""
from __future__ import annotations

import os


def guardiant_ai_configured() -> bool:
    """True when a real Guardiant AI provider is explicitly configured.

    The adapter only enables AI when ``GUARDIANT_ENABLE_AI == "1"`` *and* an
    explicit provider + API key are supplied; otherwise the CLI is a static
    scan and refuses to be presented as an AI assessment. Tests that assert
    Guardiant fires as a live engine need the provider, so they skip without
    one instead of failing on an environment difference.
    """
    if os.environ.get("GUARDIANT_ENABLE_AI") != "1":
        return False
    provider = (os.environ.get("GUARDIANT_AI_PROVIDER") or "").strip()
    api_key = (os.environ.get("GUARDIANT_AI_API_KEY") or "").strip()
    return bool(provider and api_key)

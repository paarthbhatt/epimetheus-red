"""Resolve the optional demo checkout, with a committed test fixture fallback."""
from __future__ import annotations

from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parent.parent.parent
FIXTURE_ROOT = Path(__file__).resolve().parent / "fixtures"


def demo_target_path() -> Path:
    checkout = REPO_ROOT / "demo-target"
    if (checkout / "app.py").is_file():
        return checkout
    return FIXTURE_ROOT / "demo-target"


def demo_hardened_path() -> Path:
    checkout = REPO_ROOT / "demo-target-hardened"
    if (checkout / "app.py").is_file():
        return checkout
    return FIXTURE_ROOT / "demo-target-hardened"


def demo_checkout_available() -> bool:
    """Whether the optional root-level demo checkout is present."""
    return (REPO_ROOT / "demo-target" / "app.py").is_file()

"""Regression detection module for Epimetheus Red."""
from __future__ import annotations

from app.regression.detector import (
    SEVERITY_WEIGHTS,
    compare_campaigns,
    compute_posture_score,
)

__all__ = [
    "SEVERITY_WEIGHTS",
    "compare_campaigns",
    "compute_posture_score",
]

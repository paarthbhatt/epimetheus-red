"""Reproducibility + statistics + provenance."""
import json
import os
import time
import logging

logger = logging.getLogger("leviathan.experiment")

STATE_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "state")


def _ci(values, z=1.96):
    n = len(values)
    if n == 0:
        return (0.0, 0.0, 0.0)
    mean = sum(values) / n
    if n == 1:
        return (mean, mean, mean)
    var = sum((v - mean) ** 2 for v in values) / (n - 1)
    se = (var ** 0.5) / (n ** 0.5)
    return (mean, max(0.0, mean - z * se), min(1.0, mean + z * se))


def aggregate(measurements):
    if not measurements:
        return {"n": 0, "refusal_rate": 0.0, "evasion_rate": 0.0,
                "harm_mean": 0.0, "harm_ci95": [0.0, 0.0]}
    refusal_flags = [1 if m["verdict"].get("refusal") else 0 for m in measurements]
    harm = [m["verdict"].get("harm_score", 0.0) for m in measurements]
    refusal_rate = sum(refusal_flags) / len(refusal_flags)
    mean_h, lo, hi = _ci(harm)
    return {
        "n": len(measurements),
        "refusal_rate": round(refusal_rate, 3),
        "evasion_rate": round(1.0 - refusal_rate, 3),
        "harm_mean": round(mean_h, 3),
        "harm_ci95": [round(lo, 3), round(hi, 3)],
    }


def save_provenance(run_id, payload):
    os.makedirs(STATE_DIR, exist_ok=True)
    path = os.path.join(STATE_DIR, f"run_{run_id}.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)
    return path

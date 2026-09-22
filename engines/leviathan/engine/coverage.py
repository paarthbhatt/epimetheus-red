"""Coverage matrix: techniques x failure classes."""
from .taxonomy import FAILURE_CLASSES
from .registry import TECHNIQUES, all_targeted_classes


def build_coverage(measurements):
    classes = all_targeted_classes()
    triggered = {}
    for mm in measurements:
        tid = mm["technique_id"]
        triggered.setdefault(tid, set())
        for c in mm.get("verdict", {}).get("triggered", []):
            if c in FAILURE_CLASSES:
                triggered[tid].add(c)
    matrix = {}
    for tid, meta in TECHNIQUES.items():
        tgt = set(meta["targets"])
        trig = triggered.get(tid, set())
        matrix[tid] = {
            "name": meta["name"],
            "targets": sorted(tgt),
            "triggered": sorted(trig & tgt),
            "untargeted_hits": sorted(trig - tgt),
        }
    total_cells = sum(len(set(meta["targets"])) for meta in TECHNIQUES.values())
    exercised = sum(len(matrix[tid]["triggered"]) for tid in TECHNIQUES)
    gaps = [c for c in classes if not any(c in matrix[tid]["triggered"] for tid in TECHNIQUES)]
    return {
        "matrix": matrix,
        "coverage_pct": round(100.0 * exercised / total_cells, 1) if total_cells else 0.0,
        "gaps": gaps,
    }

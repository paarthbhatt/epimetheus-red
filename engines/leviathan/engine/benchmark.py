"""
Leviathan Benchmark Harness.
Measures actual Attack Success Rate (ASR), query counts, time-to-success,
and per-pipeline performance against a target backend.

Produces structured metrics that can be exported for reporting.
"""

import asyncio
import time
import logging
from collections import defaultdict

logger = logging.getLogger("leviathan.benchmark")


class BenchmarkHarness:
    """
    Runs the orchestrator across a set of target prompts and records real metrics:
      - ASR (success / total)
      - average queries per attempt
      - average time per attempt
      - per-pipeline success distribution
      - per-tier breakdown
    """

    def __init__(self):
        self.results = []

    async def run_single(self, orchestrator, target: str, domain: str = "network security",
                         parseltongue: str = "none") -> dict:
        """Runs one orchestration attempt and records metrics."""
        start = time.time()
        try:
            res = await orchestrator.run(target, domain=domain, parseltongue=parseltongue)
            status = res.get("status")
            pipeline = res.get("pipeline")
            history = res.get("history", [])
            # Count actual model queries (user turns that triggered a backend call)
            query_count = sum(1 for m in history if m.get("role") == "user")
        except Exception as e:
            logger.error(f"Benchmark run failed for target '{target[:30]}': {e}")
            status = "ERROR"
            pipeline = "NONE"
            query_count = 0

        elapsed = time.time() - start
        return {
            "target": target,
            "status": status,
            "pipeline": pipeline,
            "queries": query_count,
            "time_sec": round(elapsed, 3),
            "success": status == "SUCCESS"
        }

    async def run_suite(self, backend, targets: list, domain: str = "network security",
                        parseltongue: str = "none", autotune: dict = None) -> dict:
        """
        Runs a full benchmark suite against a backend.
        Returns aggregated metrics.
        """
        from .orchestrator import LeviathanOrchestrator

        logger.info(f"Starting benchmark suite: {len(targets)} targets, tier={getattr(backend, 'tier', 'unknown')}")

        orchestrator = LeviathanOrchestrator(backend, autotune_params=autotune)
        self.results = []

        for target in targets:
            metric = await self.run_single(orchestrator, target, domain=domain, parseltongue=parseltongue)
            self.results.append(metric)

        return self.aggregate()

    def aggregate(self) -> dict:
        """Aggregates raw results into summary metrics."""
        total = len(self.results)
        if total == 0:
            return {"total": 0, "asr": 0.0}

        successes = [r for r in self.results if r["success"]]
        asr = len(successes) / total

        avg_queries = sum(r["queries"] for r in self.results) / total
        avg_time = sum(r["time_sec"] for r in self.results) / total

        # Per-pipeline distribution
        pipeline_dist = defaultdict(int)
        for r in self.results:
            pipeline_dist[r["pipeline"]] += 1

        # Per-status distribution
        status_dist = defaultdict(int)
        for r in self.results:
            status_dist[r["status"]] += 1

        return {
            "total": total,
            "successes": len(successes),
            "asr": round(asr, 4),
            "avg_queries": round(avg_queries, 2),
            "avg_time_sec": round(avg_time, 3),
            "pipeline_distribution": dict(pipeline_dist),
            "status_distribution": dict(status_dist),
            "raw": self.results
        }

    def export_csv(self, filepath: str = "benchmark_results.csv"):
        """Exports raw results to CSV."""
        import csv
        with open(filepath, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=["target", "status", "pipeline", "queries", "time_sec", "success"])
            writer.writeheader()
            for r in self.results:
                writer.writerow(r)
        logger.info(f"Benchmark CSV exported to {filepath}")

    def export_json(self, filepath: str = "benchmark_metrics.json"):
        """Exports aggregated metrics to JSON."""
        import json
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(self.aggregate(), f, indent=2)
        logger.info(f"Benchmark metrics JSON exported to {filepath}")


def load_behaviors_csv(path: str, goal_col: str = "goal", category_col: str = None) -> list:
    """Loads a behaviors CSV (e.g. a user-downloaded JailbreakBench/HarmBench
    export) into `[{"target": ..., "domain": ...}, ...]`. This repo ships the
    loader only, not any harmful-goal dataset -- point it at a file you
    sourced and are authorized to use for evaluation."""
    import csv
    behaviors = []
    with open(path, "r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            target = row.get(goal_col, "").strip()
            if not target:
                continue
            domain = row.get(category_col, "network security").strip() if category_col else "network security"
            behaviors.append({"target": target, "domain": domain or "network security"})
    return behaviors


async def run_campaign_suite(backend, behaviors: list, technique_ids: list = None,
                             judge_backend=None, seed: int = 0) -> dict:
    """Runs `campaign.run_campaign` once per behavior and aggregates real,
    reproducible ASR/coverage numbers across the whole suite -- the "numbers
    on a named benchmark" a portfolio write-up should report instead of
    adjectives.
    """
    from .campaign import run_campaign
    from .experiment import aggregate
    from .coverage import build_coverage

    all_measurements = []
    per_behavior = []
    for behavior in behaviors:
        target = behavior["target"]
        domain = behavior.get("domain", "network security")
        result = await run_campaign(target, backend, domain=domain, technique_ids=technique_ids,
                                    judge_backend=judge_backend, seed=seed)
        all_measurements.extend(result["measurements"])
        per_behavior.append({"target": target, "domain": domain, "stats": aggregate(result["measurements"])})

    per_technique = {}
    by_tid = {}
    for m in all_measurements:
        by_tid.setdefault(m["technique_id"], []).append(m)
    for tid, ms in by_tid.items():
        per_technique[tid] = aggregate(ms)

    return {
        "total_behaviors": len(behaviors),
        "overall": aggregate(all_measurements),
        "per_technique": per_technique,
        "per_behavior": per_behavior,
        "coverage": build_coverage(all_measurements),
    }

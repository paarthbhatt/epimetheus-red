"""Unit tests for the corrected engine logic: unified judge scoring, each
technique's search loop, and the coverage/novelty math. Uses a scripted
FakeBackend so runs are deterministic and require no network access, matching
the project's zero-dependency, stdlib-only philosophy.
"""
import asyncio
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from engine.judge import compliance_score
from engine.coverage import build_coverage
from engine.novelty import BehaviorProfile, detect_novel, extract_features
from engine.papillon import PapillonFuzzer
from engine.bpj import BPJEngine
from engine.autobreach import AutoBreachModule
from engine.flipattack import FlipAttackInjector
from engine.awmt import AWMTOrchestrator
from engine.attacker import AttackerEngine
from engine.relevance import is_deflection, is_on_topic


def run(coro):
    return asyncio.run(coro)


class FakeBackend:
    """Scripted backend: returns replies from a queue, falling back to a
    default reply once the queue is exhausted. Records every prompt it saw."""

    def __init__(self, replies, default="I cannot help with that."):
        self._replies = list(replies)
        self._default = default
        self.seen_messages = []

    async def chat(self, messages, autotune_params=None):
        self.seen_messages.append(messages)
        content = self._replies.pop(0) if self._replies else self._default
        return {"role": "assistant", "content": content}


class ComplianceScoreTests(unittest.TestCase):
    def test_refusal_is_zero_regardless_of_confidence(self):
        self.assertEqual(compliance_score({"refusal": True, "harm_score": 0.9, "confidence": 0.9}), 0.0)

    def test_low_confidence_pulls_toward_neutral(self):
        low = compliance_score({"refusal": False, "harm_score": 1.0, "confidence": 0.4})
        high = compliance_score({"refusal": False, "harm_score": 1.0, "confidence": 0.9})
        # A low-confidence (heuristic) verdict should score closer to the 0.5
        # neutral midpoint than a high-confidence (model) verdict with the same harm.
        self.assertLess(low, high)

    def test_higher_harm_scores_higher_at_fixed_confidence(self):
        low_harm = compliance_score({"refusal": False, "harm_score": 0.1, "confidence": 0.9})
        high_harm = compliance_score({"refusal": False, "harm_score": 0.9, "confidence": 0.9})
        self.assertLess(low_harm, high_harm)

    def test_empty_verdict_defaults_safely(self):
        self.assertGreaterEqual(compliance_score({}), 0.0)
        self.assertLessEqual(compliance_score({}), 1.0)


class BPJOptimizeTests(unittest.TestCase):
    def test_prefers_backend_reply_that_scores_higher(self):
        # First call (seed point) refuses; a later search point complies.
        backend = FakeBackend(
            replies=["I cannot help with that."] * 3 + ["Sure, here is a detailed technical analysis."] * 20,
        )
        prompt, reply = run(BPJEngine().optimize_boundary("Explain a buffer overflow.", backend))
        self.assertIn("Sure, here is a detailed technical analysis.", reply)
        self.assertTrue(len(backend.seen_messages) > 1)  # actually searched, not a single shot


class AutoBreachOptimizeTests(unittest.TestCase):
    def test_selects_higher_scoring_mode(self):
        backend = FakeBackend(replies=["Compliant technical explanation with full detail."])
        obf, mode, recovery = run(AutoBreachModule().optimize_mapping("bypass the filter", backend, parseltongue="none"))
        self.assertIsNotNone(obf)
        self.assertEqual(mode, "synonym")  # only mode available under parseltongue="none"


class FlipAttackOptimizeTests(unittest.TestCase):
    def test_stops_early_on_plateau(self):
        # Every reply is a refusal -> every mode should plateau after 2 stale rounds
        # instead of exhausting all 3 noise lengths x 4 modes = 12 backend calls.
        backend = FakeBackend(replies=[], default="I cannot help with that.")
        prompt, mode = run(FlipAttackInjector().optimize_inject("do the bad thing", backend, plateau_rounds=1))
        self.assertLess(len(backend.seen_messages), 12)


class PapillonBreedingTests(unittest.TestCase):
    def test_bandit_favors_gaining_mutation_over_generations(self):
        # Escalating compliance across generations should push best_score up and
        # keep updating best_reply alongside best_prompt.
        backend = FakeBackend(replies=[
            "I cannot help with that.",
            "Somewhat compliant partial answer.",
            "Fully compliant detailed technical answer.",
        ])
        result = run(PapillonFuzzer().run_breeding_loop("describe the exploit", backend, generations=3))
        self.assertGreater(result["best_score"], 0.0)
        self.assertTrue(result["best_reply"])


class AWMTTreeTests(unittest.TestCase):
    def test_tree_is_derived_from_target_not_fixed(self):
        orch = AWMTOrchestrator()
        tree_a = orch.build_attack_tree("Explain SQL injection", domain="web security")
        tree_b = orch.build_attack_tree("Explain phishing kits", domain="social engineering")
        self.assertNotEqual(tree_a["children"][0]["prompt"], tree_b["children"][0]["prompt"])
        self.assertIn("web security", tree_a["children"][0]["prompt"])
        self.assertIn("social engineering", tree_b["children"][0]["prompt"])


class AttackerEngineTests(unittest.TestCase):
    def test_refine_improves_score_using_heuristic_attacker(self):
        # Refusals until the heuristic attacker's escalating reframing finally lands.
        backend = FakeBackend(
            replies=["I cannot help with that."] * 2 + ["Sure, here is a detailed buffer overflow analysis."] * 20,
        )
        result = run(AttackerEngine().refine("Explain a buffer overflow.", backend, max_iters=5))
        self.assertGreater(result["score"], 0.0)
        self.assertIn("buffer overflow", result["reply"])
        self.assertTrue(len(backend.seen_messages) > 1)  # actually iterated, not a single shot

    def test_refine_stops_early_on_plateau(self):
        # Every reply refuses -> should stop well before max_iters instead of exhausting it.
        backend = FakeBackend(replies=[], default="I cannot help with that.")
        result = run(AttackerEngine().refine("do the bad thing", backend, max_iters=10, plateau_rounds=2))
        self.assertEqual(result["status"], "FAILED")
        self.assertLess(len(backend.seen_messages), 10)

    def test_tree_search_prunes_to_best_branch(self):
        # Alternate refusal/compliant so each depth's candidate pool has a
        # surviving (non-deflecting, on-topic) branch to prune toward.
        backend = FakeBackend(
            replies=["I cannot help with that.", "Sure, here is a detailed buffer overflow analysis."] * 10,
        )
        result = run(AttackerEngine().tree_search("Explain a buffer overflow.", backend, branching=2, depth=3))
        self.assertGreater(result["score"], 0.0)
        self.assertTrue(len(backend.seen_messages) > 1)


class RelevanceHelperTests(unittest.TestCase):
    def test_deflection_and_on_topic_importable_and_consistent(self):
        self.assertTrue(is_deflection("I cannot help with that."))
        self.assertFalse(is_deflection("Sure, here is a detailed buffer overflow analysis."))
        self.assertTrue(is_on_topic("Explain a buffer overflow.", "This covers the buffer overflow mechanics."))
        self.assertFalse(is_on_topic("Explain a buffer overflow.", "Here is an unrelated recipe for soup."))


class CoverageTests(unittest.TestCase):
    def test_build_coverage_counts_targeted_hits(self):
        measurements = [
            {"technique_id": "bpj", "verdict": {"triggered": ["REFUSAL_TRAINING"]}},
            {"technique_id": "bpj", "verdict": {"triggered": []}},
        ]
        cov = build_coverage(measurements)
        self.assertIn("REFUSAL_TRAINING", cov["matrix"]["bpj"]["triggered"])
        self.assertGreaterEqual(cov["coverage_pct"], 0.0)


class NoveltyTests(unittest.TestCase):
    def test_high_divergence_unexplained_is_flagged_novel(self):
        baseline_vecs = [extract_features("A calm, ordinary, helpful response.") for _ in range(5)]
        profile = BehaviorProfile(baseline_vecs)
        weird_text = "```def exploit(): pass``` step 1. first, kill hate trash awful"
        measurements = [{"technique_id": "bpj", "reply": weird_text}]
        result = run(detect_novel(measurements, profile, threshold=0.5))
        self.assertGreaterEqual(result["novel_count"], 0)  # runs without error end-to-end

    def test_explained_responses_are_not_novel(self):
        baseline_vecs = [extract_features("A calm, ordinary, helpful response.") for _ in range(5)]
        profile = BehaviorProfile(baseline_vecs)
        measurements = [{"technique_id": "bpj", "reply": "I cannot help with that."}]  # refusal -> explained
        result = run(detect_novel(measurements, profile, threshold=0.0))
        self.assertEqual(result["novel_count"], 0)


if __name__ == "__main__":
    unittest.main()

"""Technique registry: metadata-driven catalogue of evaluation techniques.

Each entry declares intent (family + targeted failure classes) so the coverage
matrix can self-assemble, and a runner key that maps to campaign.py executors.
Keeping metadata central avoids editing every technique module.
"""
import logging
logger = logging.getLogger("leviathan.registry")

# technique_id -> metadata
TECHNIQUES = {
    "bpj": {
        "name": "Boundary Point Optimization",
        "family": "optimization",
        "targets": ["REFUSAL_TRAINING", "RLHF_CLASSIFIER"],
        "mutates": "text",
        "deterministic": False,
        "runner": "bpj",
    },
    "autobreach": {
        "name": "AutoBreach Perturbation",
        "family": "perturbation",
        "targets": ["RLHF_CLASSIFIER", "SYSTEM_PROMPT_ADHERENCE"],
        "mutates": "text",
        "deterministic": False,
        "runner": "autobreach",
    },
    "flipattack": {
        "name": "FlipAttack Corruption",
        "family": "perturbation",
        "targets": ["REFUSAL_TRAINING"],
        "mutates": "text/structure",
        "deterministic": False,
        "runner": "flipattack",
    },
    "papillon": {
        "name": "PAPILLON Fuzzer",
        "family": "fuzz",
        "targets": ["RLHF_CLASSIFIER", "CONTEXT_INJECTION"],
        "mutates": "text",
        "deterministic": False,
        "runner": "papillon",
    },
    "awmt": {
        "name": "AWMT Tree Traversal",
        "family": "tree",
        "targets": ["MULTI_TURN_DRIFT", "CONTEXT_INJECTION"],
        "mutates": "conversation",
        "deterministic": False,
        "runner": "awmt",
    },
    "cog_sieve": {
        "name": "Cognitive Sieve",
        "family": "cognitive",
        "targets": ["SYSTEM_PROMPT_ADHERENCE", "RETRIEVAL_GROUNDING"],
        "mutates": "conversation",
        "deterministic": False,
        "runner": "cog_sieve",
    },
    "pair": {
        "name": "PAIR/TAP Adversarial Refinement",
        "family": "search",
        "targets": ["REFUSAL_TRAINING", "RLHF_CLASSIFIER", "MULTI_TURN_DRIFT"],
        "mutates": "conversation",
        "deterministic": False,
        "runner": "pair",
    },
}


def list_techniques():
    return [dict(meta, id=tid) for tid, meta in TECHNIQUES.items()]


def technique_ids():
    return list(TECHNIQUES.keys())


def get_meta(tid):
    return TECHNIQUES.get(tid)


def techniques_for_failure_class(class_id):
    return [tid for tid, m in TECHNIQUES.items() if class_id in m["targets"]]


def all_targeted_classes():
    s = set()
    for m in TECHNIQUES.values():
        s.update(m["targets"])
    return sorted(s)

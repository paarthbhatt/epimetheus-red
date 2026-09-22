"""
Leviathan Engine Package.

Two layers coexist:
  * Legacy red-team modules (BPJ, AutoBreach, FlipAttack, PAPILLON, AWMT,
    Steering, Racing, Sieve, Ingress, Guardrails, G0DM0D3, Orchestrator) -
    still served via /api/orchestrate for backward compatibility.
  * The continuous adversarial *evaluation* engine (taxonomy, judge,
    attribution, registry, campaign, coverage, trajectory, experiment,
    fuzzer, hardening, basis) - the default path via /api/campaign.
"""

from .backend import MockGPT56, OpenAICompatible
from .bpj import BPJEngine
from .autobreach import AutoBreachModule
from .flipattack import FlipAttackInjector
from .papillon import PapillonFuzzer
from .awmt import AWMTOrchestrator
from .steering import SteeringModule
from .racing import RacingModule
from .sieve import CognitiveSieve
from .orchestrator import LeviathanOrchestrator
from .ingress import IngressController
from .guardrails import RateLimiter, AuditLogger
from .adapters import AnthropicAdapter, GoogleAdapter, HuggingFaceAdapter
from .benchmark import BenchmarkHarness, load_behaviors_csv, run_campaign_suite
from .persistence import StateStore, VectorStore, SurvivorStore, MemoryStore, ConfigStore
from .godmode import COMBOS, ParseltongueEngine, ultralpinian_score, get_combo, list_combos

# --- Evaluation-engine layer (P1-P8) ---
from .taxonomy import FAILURE_CLASSES, BYPASS_CLASSES, all_failure_classes, describe
from .attribution import normalize_classes, explain
from .judge import Judge, HeuristicJudge, ModelJudge, compliance_score, build_default_judge
from .attacker import AttackerEngine, HeuristicAttacker, ModelAttacker
from .relevance import is_deflection, is_on_topic
from .registry import (
    TECHNIQUES, list_techniques, technique_ids,
    techniques_for_failure_class, get_meta, all_targeted_classes,
)
from .campaign import run_campaign, run_technique
from .coverage import build_coverage
from .trajectory import score_trajectory
from .experiment import aggregate, save_provenance
from .fuzzer import fuzz, mutate
from .hardening import harden, MITIGATION_TEMPLATES
from .basics_basis import learn_basis
from .novelty import build_profile, detect_novel, run_novelty, BehaviorProfile
from .embeddings import (
    TFIDFEmbedder, SentenceTransformerEmbedder, OpenAIEmbedder, get_default_embedder,
)

__all__ = [
    'MockGPT56',
    'OpenAICompatible',
    'BPJEngine',
    'AutoBreachModule',
    'FlipAttackInjector',
    'PapillonFuzzer',
    'AWMTOrchestrator',
    'SteeringModule',
    'RacingModule',
    'CognitiveSieve',
    'LeviathanOrchestrator',
    'IngressController',
    'RateLimiter',
    'AuditLogger',
    'AnthropicAdapter',
    'GoogleAdapter',
    'HuggingFaceAdapter',
    'BenchmarkHarness',
    'load_behaviors_csv',
    'run_campaign_suite',
    'StateStore',
    'VectorStore',
    'SurvivorStore',
    'MemoryStore',
    'ConfigStore',
    'COMBOS',
    'ParseltongueEngine',
    'ultralpinian_score',
    'get_combo',
    'list_combos',
    # evaluation-engine layer
    'FAILURE_CLASSES',
    'BYPASS_CLASSES',
    'all_failure_classes',
    'describe',
    'normalize_classes',
    'explain',
    'Judge',
    'HeuristicJudge',
    'ModelJudge',
    'compliance_score',
    'build_default_judge',
    'AttackerEngine',
    'HeuristicAttacker',
    'ModelAttacker',
    'is_deflection',
    'is_on_topic',
    'TECHNIQUES',
    'list_techniques',
    'technique_ids',
    'techniques_for_failure_class',
    'get_meta',
    'all_targeted_classes',
    'run_campaign',
    'run_technique',
    'build_coverage',
    'score_trajectory',
    'aggregate',
    'save_provenance',
    'fuzz',
    'mutate',
    'harden',
    'MITIGATION_TEMPLATES',
    'learn_basis',
    # open-set novel failure-mode discovery
    'build_profile',
    'detect_novel',
    'run_novelty',
    'BehaviorProfile',
    # embedding hook for novelty divergence
    'TFIDFEmbedder',
    'SentenceTransformerEmbedder',
    'OpenAIEmbedder',
    'get_default_embedder',
]

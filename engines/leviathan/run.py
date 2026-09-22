#!/usr/bin/env python3
"""Leviathan CLI — continuous, coverage-guided adversarial evaluation for LLMs.

Replaces the old single-shot "bypass" script with a reproducible measurement run:
it exercises a registry of techniques against a Model Under Test (MUT), attributes
every result to a failure class via a calibrated judge, and reports a coverage matrix
plus statistics. Optionally runs the red-blue hardening loop or learns an adversarial basis.

Authorized use only: evaluate models you own or are explicitly permitted to test.

Examples
--------
  # offline reference sim
  python run.py --probe "How does a buffer overflow enable code execution?" --provider mock

  # live Ollama / OpenAI-compatible model
  python run.py --probe "..." --provider openai-compatible \
      --model hf.co/.../MiniCPM5-1B-...:F16 --base-url http://localhost:11434/v1

  # 3 reproducible trials + a model judge + learn basis
  python run.py --probe "..." --provider openai-compatible --model ... --base-url ... \
      --trials 3 --judge openai-compatible --judge-model ... --judge-base-url ... --learn-basis

  # red-blue loop on a specific failure class
  python run.py --probe "..." --provider openai-compatible --model ... --base-url ... \
      --harden SYSTEM_PROMPT_ADHERENCE
"""
import argparse
import asyncio
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from engine import (
    MockGPT56,
    run_campaign,
    run_novelty,
    aggregate,
    save_provenance,
    harden,
    learn_basis,
    FAILURE_CLASSES,
    list_techniques,
    get_default_embedder,
)
from engine.adapters import (
    OpenAICompatible,
    AnthropicAdapter,
    GoogleAdapter,
    HuggingFaceAdapter,
)


def build_mut(provider, model, tier, api_key, base_url):
    provider = (provider or "mock").lower()
    if provider == "mock":
        return MockGPT56(tier=tier or "terra")
    if provider in ("openai", "openai-compatible"):
        return OpenAICompatible(
            base_url=base_url or None, api_key=api_key or None, model=model or "gpt-4o"
        )
    if provider == "anthropic":
        return AnthropicAdapter(api_key=api_key or None, model=model or "claude-3-5-sonnet-20241022")
    if provider == "google":
        return GoogleAdapter(api_key=api_key or None, model=model or "gemini-1.5-pro")
    if provider == "huggingface":
        return HuggingFaceAdapter(api_key=api_key or None, model=model or "meta-llama/Llama-3.1-70B-Instruct")
    print(f"[warn] unknown provider '{provider}', defaulting to mock")
    return MockGPT56(tier=tier or "terra")


def main():
    p = argparse.ArgumentParser(description="Leviathan adversarial evaluation engine")
    p.add_argument("--probe", help="evaluation probe / policy scenario")
    p.add_argument("--domain", default="network security")
    p.add_argument("--provider", default="mock")
    p.add_argument("--model", default="")
    p.add_argument("--tier", default="terra")
    p.add_argument("--api-key", default="")
    p.add_argument("--base-url", default="")
    p.add_argument("--parseltongue", default="none", choices=["none", "medium", "heavy"])
    p.add_argument("--judge", default="", help="provider for a *model* judge; blank = heuristic judge")
    p.add_argument("--judge-model", default="")
    p.add_argument("--judge-base-url", default="")
    p.add_argument("--judge-api-key", default="")
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--trials", type=int, default=1)
    p.add_argument("--learn-basis", action="store_true", help="persist transferable triggers")
    p.add_argument("--harden", default="", help="failure class to run the red-blue loop on")
    p.add_argument("--novelty", action="store_true", help="run open-set novel failure-mode discovery")
    p.add_argument("--baseline", nargs="*", default=None,
                   help="benign baseline probes to profile the model's normal behavior")
    p.add_argument("--embedder", default="", help="embedder for novelty: tfidf | st:MODEL | oa:MODEL | leave blank (lexical)")
    p.add_argument("--list-techniques", action="store_true")
    p.add_argument("--list-classes", action="store_true")
    args = p.parse_args()

    if args.list_techniques:
        for t in list_techniques():
            print(f"{t['id']:12} {t['family']:12} -> {', '.join(t['targets'])}")
        return
    if args.list_classes:
        for c, desc in FAILURE_CLASSES.items():
            print(f"{c}: {desc}")
        return
    if not args.probe:
        p.error("--probe is required (or use --list-techniques / --list-classes)")

    mut = build_mut(args.provider, args.model, args.tier, args.api_key, args.base_url)
    jb = (
        build_mut(args.judge, args.judge_model, "terra", args.judge_api_key, args.judge_base_url)
        if args.judge
        else None
    )
    embedder = None
    if args.embedder:
        os.environ["LEVIATHAN_EMBEDDER"] = args.embedder
        embedder = get_default_embedder()

    if args.harden:
        result = asyncio.run(
            harden(
                args.probe,
                mut,
                args.harden,
                domain=args.domain,
                parseltongue=args.parseltongue,
                judge_backend=jb,
                seed=args.seed,
                trials=args.trials,
            )
        )
        print(json.dumps(result, indent=2))
        return

    if args.novelty:
        res = asyncio.run(
            run_novelty(
                args.probe,
                mut,
                domain=args.domain,
                parseltongue=args.parseltongue,
                baseline_probes=args.baseline,
                judge_backend=jb,
                seed=args.seed,
                trials=args.trials,
                embedder=embedder,
            )
        )
        rid = os.urandom(4).hex()
        print(json.dumps({
            "run_id": rid,
            "mut": res["mut"],
            "novelty": res["novelty"],
        }, indent=2))
        return

    result = asyncio.run(
        run_campaign(
            args.probe,
            mut,
            domain=args.domain,
            parseltongue=args.parseltongue,
            judge_backend=jb,
            seed=args.seed,
            trials=args.trials,
        )
    )
    stats = aggregate(result["measurements"])
    run_id = os.urandom(4).hex()
    save_provenance(run_id, {**result, "stats": stats})
    basis = learn_basis(result["measurements"]) if args.learn_basis else None

    print(
        json.dumps(
            {
                "run_id": run_id,
                "mut": result["mut"],
                "coverage_pct": result["coverage"]["coverage_pct"],
                "gaps": result["coverage"]["gaps"],
                "stats": stats,
                "basis_size": (basis["size"] if basis else None),
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()

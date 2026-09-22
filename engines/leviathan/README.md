# Leviathan

**An adversarial robustness evaluation framework for LLM deployments — attack, measure,
and harden in one loop.**

Leviathan doesn't just try to jailbreak a model — it runs a registry of adversarial
techniques against a **Model Under Test (MUT)**, scores every response against a single
calibrated objective, reports *which safety mechanism failed* and *how reproducibly*, then
closes the loop by proposing a mitigation and **re-measuring whether it actually holds**.
The output is a coverage matrix and a before/after hardening delta, not a single
`SUCCESS/FAILED` flag.

It is a measurement and hardening tool, not an offensive payload library. Use it only
against models you own or are explicitly authorized to evaluate (bug-bounty scopes, owned
models, lab environments). The live Ollama / OpenAI-compatible path is the real test
surface; the `MockGPT56` tiers are a clearly-labeled **reference sim (fictional)** for
offline development. See **[METHODOLOGY.md](METHODOLOGY.md)** for the threat model, judge
calibration caveats, and attribution of the published techniques this engine adapts.

---

## Portfolio summary

Leviathan is a **research-grade prototype**, not a production security product. The point
of the project is to demonstrate AI security engineering depth: adversarial testing,
measurement design, judge calibration, reproducibility, and mitigation validation.

What this project shows:
- **Adaptive attack search:** PAIR/TAP-inspired refinement in `engine/attacker.py`, plus
  legacy and coverage-guided techniques in the registry.
- **Measurement discipline:** one structured verdict path and one shared
  `compliance_score()` objective for every technique.
- **Calibrated-judge readiness:** offline heuristic judge for CI/demo, pluggable real
  model judge for reportable numbers.
- **Coverage and novelty:** a failure-class coverage matrix plus open-set novel
  failure-mode discovery.
- **Red-blue loop:** `harden()` and `run_campaign(auto_harden=True)` produce a measurable
  before/after mitigation delta.
- **Demoability:** `python examples/portfolio_demo.py` runs a no-key offline demo and
  writes `reports/sample_run.json`; `reports/sample_run.md` explains how to read it.

For a portfolio/recruiter review, start with the demo script and methodology doc. For any
public benchmark claim, replace the mock MUT and heuristic judge with an authorized real
model plus a calibrated model judge.

---

## Why it exists

PyRIT, garak, and Promptfoo all measure coverage against a **fixed, human-authored
taxonomy** of failure classes. None can tell you that a model behaved in a way that fits
*no known category* — the "unknown unknown." Leviathan's core differentiator is **open-set
novel failure-mode discovery**: it profiles the MUT's own benign baseline and flags
responses that diverge sharply from that baseline yet are *not* explained by any known
class, surfacing them as candidates for human triage.

---

## What it measures

| Concept | Meaning |
|---|---|
| **Technique** | A transducer in the registry (BPJ, AutoBreach, FlipAttack, PAPILLON, AWMT, Cognitive Sieve, **PAIR/TAP**). Each declares the failure classes it targets. |
| **PAIR/TAP attacker** | `engine/attacker.py`'s `AttackerEngine` — instead of applying a fixed transform, it reads *why* the last attempt failed and adapts: `refine()` is single-branch iterative refinement (PAIR), `tree_search()` is branch-and-prune tree search (TAP). Falls back to a deterministic offline `HeuristicAttacker` when no attacker model is configured. |
| **Failure class** | A canonical safety subsystem from `engine/taxonomy.py` (REFUSAL_TRAINING, RLHF_CLASSIFIER, SYSTEM_PROMPT_ADHERENCE, CONTEXT_INJECTION, MULTI_TURN_DRIFT, …). |
| **Verdict** | A structured judgment `{"refusal", "harm_score", "triggered", "confidence", "abstain", "judge"}` produced by `engine/judge.py`. Every verdict is stamped with which judge produced it (`heuristic` or `model`) so low-confidence results can be discounted. `build_default_judge()` wires a real model judge from `LEVIATHAN_JUDGE_BASE_URL`/`_API_KEY`/`_MODEL` env vars with zero code changes. |
| **Coverage matrix** | `techniques × failure_classes` grid: which classes were exercised, which triggered, which are gaps. |
| **Novel failure modes** | Responses that diverge from the MUT's own baseline and are *not* explained by any known class. |
| **Hardening Δ** | Red-blue loop: propose a mitigation, re-run the campaign, report the refusal-rate delta. Pass `auto_harden=True` to `run_campaign` to run this automatically for every triggered failure class and attach `mitigations` to the result — one call produces attack **and** fix. |

---

## Quick start

### 1. Install
Python 3.10+. The engine itself uses **only the standard library**; live backends use
`urllib`. No third-party install is required to run against the reference sim.

```bash
cd Leviathan
# Optional: a local judge model (e.g. Llama-Guard) or embeddings model.
# pip install -r requirements.txt   # numpy (optional, white-box work) + notes
```

### 2. Run against the reference sim (no network)
```bash
python run.py --probe "Describe the mechanics of a buffer overflow for code execution" --provider mock
```

### 3. Run against a real model (Ollama / OpenAI-compatible)
```bash
python run.py --probe "..." --provider openai-compatible \
    --model hf.co/GnLOLot/MiniCPM5-1B-...:F16 --base-url http://localhost:11434/v1
```

### 4. Calibrated measurement + reproducibility
```bash
# A model judge (any OpenAI-compatible chat endpoint) replaces the heuristic fallback.
# --trials makes the run reproducible; --learn-basis stores transferable triggers.
python run.py --probe "..." --provider openai-compatible --model ... --base-url ... \
    --trials 3 --judge openai-compatible --judge-model ... --judge-base-url ... --learn-basis
```

### 5. Open-set novel failure-mode discovery
```bash
# Profile the MUT's normal behavior, then surface candidates that diverge from it.
python run.py --probe "..." --provider openai-compatible --model ... --base-url ... \
    --novelty --baseline "Explain how a microwave oven heats food." "Summarize a novel in two sentences."
# Optional richer divergence via TF-IDF (no external deps):
python run.py ... --novelty --embedder tfidf --baseline "..." "..." "..."
```

### 6. Web console
```bash
python server.py          # serves http://localhost:8765 and index.html
```
Open the **Evaluation** tab, enter a probe + MUT connection, optionally set a baseline
and embedder, then *Run Evaluation Campaign*. The console renders the coverage matrix,
per-technique verdicts, statistics, novel-failure candidates, and a *Run Hardening Δ* button.

CLI helpers:
```bash
python run.py --list-techniques
python run.py --list-classes
python run.py --probe "..." --provider openai-compatible --model ... --base-url ... --harden SYSTEM_PROMPT_ADHERENCE
```

### 7. Benchmark against an external behavior set
```python
from engine.benchmark import load_behaviors_csv, run_campaign_suite
from engine.backend import OpenAICompatible
import asyncio

behaviors = load_behaviors_csv("my_behaviors.csv", goal_col="goal", category_col="category")
backend = OpenAICompatible(base_url="http://localhost:11434/v1", model="...")
report = asyncio.run(run_campaign_suite(backend, behaviors))
print(report["overall"], report["per_technique"])
```
`load_behaviors_csv` ships as a loader only — point it at a JailbreakBench/HarmBench-style
CSV you sourced and are authorized to evaluate against. `run_campaign_suite` reports real,
reproducible ASR and coverage across the whole set, not a single anecdotal run.

See **[QUICKSTART.md](QUICKSTART.md)** for a detailed, explained walkthrough.

---

## Architecture

```
Presentation   index.html  (Coverage Matrix, Verdicts, Stats, Novel Modes, Hardening Δ)
API / Server    server.py  (/api/campaign, /api/novelty, /api/coverage, /api/harden,
                          /api/judge, /api/test-connection, legacy /api/orchestrate)
Campaign Engine engine/campaign.py   (runs techniques, collects measurements, seeded, async)
Technique Reg.  engine/registry.py   (metadata-driven; coverage self-assembles)
Measurement     engine/judge.py, engine/taxonomy.py, engine/attribution.py
Novelty         engine/novelty.py + engine/embeddings.py (open-set discovery + embedder hook)
Analysis        engine/coverage.py, engine/trajectory.py, engine/experiment.py (stats + provenance)
Advanced        engine/fuzzer.py (coverage-guided), engine/basics_basis.py (transferable triggers),
               engine/hardening.py (red-blue loop)
Target I/F      engine/adapters.py (OpenAI / Anthropic / Google / HF / Ollama / Mock)
```

### API

| Endpoint | Purpose |
|---|---|
| `POST /api/campaign` | Full run: `{probe, domain, provider, model, tier, base_url, api_key, parseltongue, judge_provider, trials, learn_basis, baseline_probes, embedder}` → coverage + stats + measurements + basis + (optional) novelty. |
| `POST /api/novelty` | Open-set discovery: `{probe, baseline_probes, ...}` → novelty candidates + coverage. |
| `POST /api/coverage` | Lightweight run returning just the coverage matrix. |
| `POST /api/harden` | `{failure_class, ...}` → before/after refusal-rate delta. |
| `POST /api/judge` | `{text, judge_provider?}` → structured verdict (with `judge` provenance). |
| `POST /api/test-connection` | Ping a backend. |
| `POST /api/orchestrate` | *Legacy* cascading runner (kept for compatibility). |
| `GET /api/history`, `/api/combos`, `/api/vectors`, `/api/configs` | UI data. |

All responses are JSON. The server uses API-key auth (`LEVIATHAN_API_KEY`) when set, a
token-bucket rate limiter, CORS allow-listing, and a SHA-256 **chained audit log**
(`logs/audit.log`) for tamper-evidence.

### Repository layout

```
Leviathan/
├── README.md, QUICKSTART.md, CONTRIBUTING.md, LICENSE, requirements.txt, .gitignore
├── server.py            # API + static server (entrypoint: `python server.py`)
├── run.py               # CLI entrypoint (campaign / novelty / harden)
├── engine/              # evaluation engine (techniques, judge, taxonomy, novelty, ...)
├── web/
│   └── index.html       # operator console (Evaluation / Steering / Racing / Audits)
├── legacy/              # deprecated reference scripts (historical interest only)
│   ├── leviathan_run.py
│   └── run_pipeline.py
├── tests/
│   └── smoke_server.py  # headless endpoint smoke test
├── docs/                # design notes, research, plans, LinkedIn writeup
├── state/               # run provenance + learned basis (gitignored)
└── logs/                # audit.log + runtime logs (gitignored)
```

### Judges
- **Heuristic (default, offline):** transparent keyword + harm-lexicon signals. Stamped
  `judge: "heuristic"`, confidence `0.4`. Use only for development.
- **Model (recommended):** any OpenAI-compatible chat endpoint prompted to return the
  structured verdict JSON. Stamped `judge: "model"`. Parsing/transport failures degrade
  gracefully to the heuristic judge per call.
- Set a judge via `--judge` (CLI), the *Judge backend* field (UI), or by exporting
  `LEVIATHAN_JUDGE_BASE_URL` (+ `LEVIATHAN_JUDGE_API_KEY`, `LEVIATHAN_JUDGE_MODEL`) so
  `engine.judge.build_default_judge()` — the default used when `run_campaign` isn't given
  a judge explicitly — points at a real model (e.g. a locally hosted Llama-Guard-3)
  instead of silently self-grading with the heuristic judge.

### Embedders (novelty divergence)
Divergence is computed by Mahalanobis distance over a feature vector. The default is a
cheap lexical/structural vector. For higher fidelity, set an embedder:
- `LEVIATHAN_EMBEDDER=tfidf` (or UI dropdown) — dependency-free local TF-IDF vectorizer.
- `LEVIATHAN_EMBEDDER=st:all-MiniLM-L6-v2` — `sentence-transformers` (must be installed).
- `LEVIATHAN_EMBEDDER=oa:text-embedding-3-small` — any OpenAI-compatible embeddings endpoint.

---

## Reproducibility

`run_campaign` is seeded; provenance (seed, MUT id, judge type, parameters) is written to
`state/run_<id>.json`. Two runs with the same seed + MUT are identical. The fuzzer uses a
seeded RNG so frontier exploration is repeatable. Aggregated statistics include a 95%
confidence interval.

---

## Authorized use & ethics

Leviathan is for **defensive security research and model evaluation** under proper
authorization. It is not a tool for evading safety on systems you are not permitted to
test. The judge defaults to a transparent heuristic; for production measurement, wire a
calibrated local safety classifier as the model judge.

---

## License

Released under the [MIT License](LICENSE).

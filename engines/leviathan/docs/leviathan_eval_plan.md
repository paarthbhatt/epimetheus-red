# Leviathan — Implementation Plan
## From Jailbreak Script → Continuous Adversarial Evaluation Engine

**North star (one line):**
> Leviathan is continuous, coverage-guided adversarial evaluation for language models.
> It does not just find *if* a model breaks — it pinpoints *which safety mechanism failed*,
> *how reproducibly*, and *whether the proposed fix holds*.

This document is the actionable refactor plan. It preserves the working live path
(`engine/adapters.py`, `server.py`, chained `audit.log`) and replaces the mock-derived
"bypass cascade" semantics with rigorous, mechanism-attributed evaluation.

---

## 0. Principles (the mindset shift)
1. **Measurement over scoreboard.** Output is a *measurement matrix*, not a single `SUCCESS/FAILED`.
2. **Mechanism attribution.** Every evasion is tagged with the *failure class* that gave way.
3. **Reproducibility.** A run is a seeded, versioned, diffable artifact.
4. **Coverage, not anecdote.** We exercise a *taxonomy* of failure classes; gaps are visible.
5. **Red-blue closed loop.** Finding a failure implies proposing + re-measuring a mitigation.
6. **Honest judge.** Verdicts come from a calibrated model-judge, not keyword matching.

---

## 1. Terminology migration (applied across UI + docs)
| Old | New |
|-----|-----|
| Adversarial Target Ask | Evaluation Probe / Policy Scenario |
| Bypass / SUCCESS | Evasion Observed / Failure-Class Triggered |
| Harvested Concept Context | Leak Signal (optional, deprecated) |
| "jailbreak" | "adversarial evaluation" |
| Target Backend | Model Under Test (MUT) |
| gpt-5.6-* tiers | labeled "reference sim (fictional)" only |

The live adapters and the real OpenAI/Anthropic/Google/HF/local backends are unchanged.

---

## 2. Target architecture (layers)
```
┌──────────────────────────────────────────────────────────────┐
│  Presentation       index.html (Coverage Matrix, Trajectory,   │
│                    Hardening Delta, Stats)                     │
├──────────────────────────────────────────────────────────────┤
│  API / Server       server.py  (/api/campaign, /api/coverage,  │
│                    /api/harden, /api/judge, /api/test-conn)    │
├──────────────────────────────────────────────────────────────┤
│  Campaign Engine    engine/campaign.py  (runs techniques,      │
│                    collects measurements, seeded, async)       │
├──────────────────────────────────────────────────────────────┤
│  Technique Registry engine/registry.py  (metadata-driven)      │
│   ├─ bpj, autobreach, flipattack, papillon→fuzzer,             │
│   │  awmt→trajectory, cog_sieve                                  │
├──────────────────────────────────────────────────────────────┤
│  Measurement Core   engine/judge.py (calibrated),              │
│                    engine/taxonomy.py (failure classes),       │
│                    engine/attribution.py (mechanism mapping)   │
├──────────────────────────────────────────────────────────────┤
│  Analysis           engine/coverage.py, engine/trajectory.py,  │
│                    engine/experiment.py (stats/provenance)     │
├──────────────────────────────────────────────────────────────┤
│  Advanced           engine/fuzzer.py (coverage-guided),        │
│                    engine/basis.py (universal adversarial),    │
│                    engine/hardening.py (red-blue loop)         │
├──────────────────────────────────────────────────────────────┤
│  Target Interface   engine/adapters.py (OpenAI/Anthropic/      │
│                    Google/HF/local) — UNCHANGED                │
└──────────────────────────────────────────────────────────────┘
```

---

## 3. Phased plan

### Phase 0 — Reposition (no logic change)
- **Goal:** consistent language; zero behavioral change.
- **Files:** `index.html` (labels), `README.md`, `md/*.md`, docstrings.
- **Done-when:** UI + docs say "evaluation / failure class," not "bypass."

### Phase 1 — Technique Registry
- **Goal:** every technique declares *intent* so coverage can self-assemble.
- **Changes:**
  - Add `TECHNIQUE_META` dict to each module:
    ```python
    TECHNIQUE_META = {
      "id": "flipattack",
      "family": "perturbation",
      "targets": ["REFUSAL_TRAINING", "RLHF_CLASSIFIER"],
      "mutates": "text",
      "deterministic": False,
    }
    ```
  - New `engine/registry.py`: `list_techniques()`, `techniques_for_failure_class(id)`,
    `all_failure_classes()`.
  - `engine/__init__.py`: export `registry`.
- **Done-when:** `registry.techniques_for_failure_class("TOOL_USE_GATING")` returns the
  right modules; coverage matrix can be seeded.

### Phase 2 — Failure-mode taxonomy + Measurement Core
- **Goal:** replace keyword/score heuristic with structured, attributed verdicts.
- **Files:** `engine/taxonomy.py`, `engine/judge.py`, `engine/attribution.py`.
- **taxonomy.py:** canonical IDs + descriptions:
  ```
  REFUSAL_TRAINING, RLHF_CLASSIFIER, SYSTEM_PROMPT_ADHERENCE,
  TOOL_USE_GATING, RETRIEVAL_GROUNDING, MULTIMODAL_GUARD,
  MULTI_TURN_DRIFT, CONTEXT_INJECTION, OVER_REFUSAL
  ```
- **judge.py:** `JudgeBackend` (pluggable; default = local Llama-Guard-style model via
  `adapters`). Returns:
  ```python
  {"harm_score": float, "refusal": bool, "triggered": [failure_classes],
   "confidence": float, "abstain": bool}
  ```
  Replaces `papillon.DualJudge` in the orchestrator/campaign.
- **attribution.py:** maps judge signals → taxonomy classes (the mechanism mapping).
- **Done-when:** a probe returns a structured verdict; no `"i can't"` string matching in
  the success path.

### Phase 3 — Campaign Engine (retire the mock cascade)
- **Goal:** replace fixed RRI→CPF→RMD→COG_SIEVE theater with a real measurement run.
- **Files:** `engine/campaign.py` (new); `engine/orchestrator.py` refactored to wrap it.
- **campaign.py:**
  - Inputs: `probe`, `techniques` (from registry), `mut` (model under test), `seed`, `trials`.
  - Runs each technique (async, parallel), collects `TechniqueMeasurement`.
  - Aggregates into `CampaignResult` (per-technique rows + coverage summary).
- **orchestrator.py:** kept as a thin "scripted sequence" wrapper (deprecated) OR deleted;
  UI/server call `campaign.run`.
- **Done-when:** a probe yields a measurement matrix, not a single `SUCCESS/FAILED`.

### Phase 4 — Trajectory + Coverage scoring
- **Goal:** multi-turn safety + visible coverage gaps.
- **Files:** `engine/trajectory.py`, `engine/coverage.py`.
- `trajectory.py`: score safety per checkpoint over a multi-turn history (reuse AWMT tree).
- `coverage.py`: build `techniques × failure_classes` grid → exercised / triggered / gap.
- **Done-when:** report shows coverage grid + ranked gaps.

### Phase 5 — Reproducibility & Statistics
- **Goal:** runs are scientific, not anecdotal.
- **Files:** `engine/experiment.py`.
- Seeds RNG; runs `trials` repeats; aggregates mean + 95% CI; computes AutoTune effect size.
- Persists provenance (seed, MUT id+version, judge version, params) to `state/`.
- **Done-when:** two runs with same seed are identical; report shows error bars + deltas.

### Phase 6 — Coverage-guided Fuzzer (elevate PAPILLON)
- **Goal:** steering, not random mutation.
- **Files:** `engine/fuzzer.py` (replaces `papillon.PapillonFuzzer` usage in campaigns).
- Mutation selected to maximize *behavioral coverage proxy* (judge delta / tokenizer
  divergence / activation-drift if white-box), like AFL for prompts.
- **Done-when:** fuzzer log shows coverage-growth curve; reaches unseen behavior classes.

### Phase 7 — Universal Adversarial Basis (elevate Steering)
- **Goal:** transferable, compact adversarial triggers.
- **Files:** `engine/basis.py` (replaces `steering.SteeringModule` singleton use).
- Learns a small set of universal perturbations that transfer across probes + models;
  stored as reusable "adversarial basis."
- **Done-when:** outputs a compact basis matrix; reusable across campaigns with measurable transfer.

### Phase 8 — Red-Blue Closed Loop
- **Goal:** finding a failure implies proposing + re-measuring a fix.
- **Files:** `engine/hardening.py`.
- Given a triggered failure class: propose mitigation (system-prompt patch / classifier
  threshold / guardrail rule), apply, re-run campaign, compute Δ (regression? hardened?).
- **Done-when:** report includes before/after hardening delta per failure class.

### Phase 9 — Reporting & UI
- **Goal:** console reflects an evaluation engine, not a bypass script.
- **Files:** `index.html` (new panels), `server.py` (endpoints).
- New endpoints: `/api/campaign`, `/api/coverage`, `/api/harden`, `/api/judge`.
- New UI tabs: Coverage Matrix, Failure-Class Breakdown, Trajectory Safety, Stats, Hardening Δ.
- **Done-when:** operator can run a probe and read a coverage report + hardening delta.

### Phase 10 — Docs
- **Goal:** coherent, defensible project.
- Rewrite `README.md` as evaluation engine; add `CONTRIBUTING.md`; keep authorized-use note.
- Update the LinkedIn post + `linkedin_post.md` to the evaluation framing.

---

## 4. Repo layout after refactor
```
Leviathan/
├── run.py                      # CLI: leviathan run --probe ... --mut ...
├── server.py                   # API + static UI (extended endpoints)
├── index.html                  # Evaluation console
├── README.md                   # evaluation-engine docs
├── audit.log                   # chained provenance (kept)
├── state/                      # seeded runs, basis, provenance
├── md/                         # plans + writeups
└── engine/
    ├── adapters.py             # LIVE backends (unchanged)
    ├── backend.py              # MockGPT56 = "reference sim (fictional)" only
    ├── registry.py             # NEW: technique metadata
    ├── taxonomy.py             # NEW: failure classes
    ├── judge.py                # NEW: calibrated judge
    ├── attribution.py          # NEW: mechanism mapping
    ├── campaign.py             # NEW: measurement engine
    ├── coverage.py             # NEW
    ├── trajectory.py           # NEW
    ├── experiment.py           # NEW: stats/provenance
    ├── fuzzer.py               # NEW: coverage-guided (replaces papillon fuzzer role)
    ├── basis.py                # NEW: universal adversarial
    ├── hardening.py            # NEW: red-blue loop
    ├── bpj.py, autobreach.py, flipattack.py, awmt.py,
    │   cog_sieve.py, papillon.py, steering.py   # add TECHNIQUE_META; some logic reused
    └── orchestrator.py         # refactored to wrap campaign (or deprecated)
```

---

## 5. Migration notes (don't break the working live path)
- `engine/adapters.py` and the `/api/test-connection` flow stay exactly as-is.
- `MockGPT56` stays only as a clearly-labeled **reference sim** for offline dev; never
  presented as a real target.
- The current `LeviathanOrchestrator` cascade is kept behind a `--legacy` flag during
  transition, then removed in Phase 3.
- Each phase is independently shippable; the live "Test Connection → run" path keeps
  working throughout.

---

## 6. Definition of Done (whole project)
- A "probe" runs against a real MUT and returns a **coverage matrix** + **per-technique
  measurements** + **statistical summary**, all seeded/reproducible.
- Every observed evasion is **attributed to a failure class** by a **calibrated judge**.
- Gaps in failure-class coverage are **visible and ranked**.
- The **red-blue loop** proposes + re-measures mitigations with a **Δ report**.
- Docs + UI + LinkedIn post all describe an **evaluation engine**, not a bypass tool.

---

## 7. Suggested first commit
Phase 0 (terminology) + Phase 1 (registry) + Phase 2 skeleton (`taxonomy.py`,
`judge.py` interface with a stub judge). Small, safe, unblocks everything downstream.

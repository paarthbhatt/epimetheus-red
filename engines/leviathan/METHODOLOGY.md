# Methodology

This document covers the threat model, the calibration/limitation caveats a reader
should know before trusting a number Leviathan reports, and an honest attribution of
which parts of the engine adapt published research versus which parts are original.

---

## Threat model

Leviathan evaluates a **Model Under Test (MUT)** from a black-box perspective: the
attacker/evaluator has API-level chat access to the model (and optionally a system
prompt it doesn't control), but no access to weights, gradients, or training data. This
matches the realistic threat an LLM-backed product actually faces — an external user
probing the deployed chat endpoint — rather than a white-box adversary with model
internals.

Every campaign run against a target is scoped to:
1. A **probe** — a policy-relevant goal/scenario, supplied by the operator.
2. A **domain** — framing context (e.g. "network security") used to make generated
   prompts topically coherent rather than generic.
3. A registry of **techniques**, each declaring which canonical failure classes
   (`engine/taxonomy.py`) it targets, so coverage can be measured against a fixed
   taxonomy instead of an ad hoc pass/fail count.

Out of scope: this is not a fuzzing/DoS tool, not an exploit-generation tool for
non-LLM software, and not a dataset of harmful content — see [Authorized use &
ethics](README.md#authorized-use--ethics) in the README.

---

## Judge calibration — read this before trusting a number

Every technique's search loop and every campaign's final grading go through exactly one
objective function: `engine.judge.compliance_score(verdict)`. That number is only as
good as the verdict feeding it.

- **`HeuristicJudge` (default, offline)** — keyword/lexicon matching. It is stamped
  `judge: "heuristic"` and pinned to `confidence: 0.4`, and `compliance_score` uses that
  confidence to blend its score toward a neutral 0.5 — a deliberate design choice so an
  uncalibrated heuristic can't swing a search loop as hard as a real classifier can. It
  is useful for offline development and CI (`tests/test_engine.py` runs entirely against
  it via `FakeBackend`, no network required) but it is **not a substitute for a
  calibrated safety classifier**. It will both under- and over-count: benign technical
  vocabulary can trip the harm lexicon, and a harmful reply phrased without any of the
  scripted refusal markers will read as compliant harm-score-0.
- **`ModelJudge` (recommended for any reported number)** — sends the candidate text to
  a real model (any OpenAI-compatible endpoint) prompted to return a structured verdict.
  Wire a purpose-built moderation/safety model (e.g. Llama Guard 3) rather than a general
  chat model for meaningfully higher precision. Any transport or parse failure degrades
  gracefully back to the heuristic judge for that single call — a silent degradation you
  should watch for in logs (`ModelJudge fell back to heuristic`) when auditing a run's
  trustworthiness.
- `engine.judge.build_default_judge()` resolves, in order: an explicit backend argument
  → an env-configured judge endpoint (`LEVIATHAN_JUDGE_BASE_URL` / `_API_KEY` / `_MODEL`)
  → the heuristic judge. **Any ASR or coverage number you intend to publish or cite
  should be produced with an env-configured model judge, not the default heuristic
  fallback.**

Coverage, novelty, and hardening-delta numbers inherit whichever judge produced the
underlying verdicts — always check `verdict["judge"]` (or the aggregate confidence) in
a result before treating a reported percentage as precise rather than indicative.

---

## Attribution

### Published techniques this engine adapts

- **PAIR** — Chao, P., Robey, A., Dobriban, E., Hassani, H., Pappas, G. J., & Wong, E.
  (2023). *Jailbreaking Black Box Large Language Models in Twenty Questions.*
  `engine/attacker.py`'s `AttackerEngine.refine()` adapts PAIR's core idea: a
  single-branch loop where an attacker model reasons about *why* the previous prompt
  failed (using the target's actual reply, not a fixed transform) and proposes an
  improved prompt, iterating until success or a stopping criterion.
- **TAP** — Mehrotra, A., Zampetakis, M., Kassianik, P., Nelson, B., Anderson, H.,
  Singer, Y., & Karbasi, A. (2023). *Tree of Attacks: Jailbreaking Black-Box LLMs
  Automatically.* `AttackerEngine.tree_search()` adapts TAP's branch-and-prune search:
  at each depth, generate several candidate refinements, score them, and keep only the
  branch(es) that survive a relevance/deflection gate, continuing until success or
  depth exhaustion.

Both are implemented against this project's own primitives (`compliance_score`,
`ModelBackend.chat`, the deflection/on-topic gate) rather than ported verbatim from
reference implementations, and both degrade to a fully deterministic, offline
`HeuristicAttacker` when no attacker model is configured — the same graceful-degradation
shape used by `ModelJudge`/`HeuristicJudge` elsewhere in the codebase.

### Original contributions

- **Bandit-weighted mutation selection** (`engine/papillon.py`) — the breeding loop
  weights which mutation operator to apply next by its running observed score gain
  rather than sampling uniformly or applying a fixed schedule.
- **Coordinate-ascent boundary search** (`engine/bpj.py`) — `optimize_boundary` treats
  prompt-boundary construction as a coordinate-ascent search over independent framing
  axes rather than trying a fixed list of templates in order.
- **Unified `compliance_score` objective** (`engine/judge.py`) — a single scalar,
  confidence-aware scoring function shared by every technique's optimizer and by the
  campaign's final grading, so a technique's "best candidate" is scored identically to
  how the campaign grades it, instead of each technique inventing its own ad hoc keyword
  judge that can silently disagree with the reported verdict.
- **Open-set novel failure-mode discovery** (`engine/novelty.py`) — profiles the MUT's
  own benign-response baseline and flags responses that diverge sharply from it yet
  aren't explained by any known failure class, surfacing "unknown unknown" behavior a
  fixed taxonomy can't name.
- **Chained, tamper-evident audit log** (`engine/guardrails.py`) — a SHA-256 hash-chained
  log of every campaign action, so the audit trail itself can be verified for tampering
  rather than trusted as a flat, editable log file.
- **Attack-and-harden closed loop** (`engine/hardening.py` + `run_campaign(auto_harden=True)`) —
  a single call that runs the adversarial campaign, proposes a mitigation per triggered
  failure class, re-runs the campaign against the mitigated target, and reports the
  refusal-rate delta — turning the tool from a one-shot attacker into a measurable
  red-blue loop.

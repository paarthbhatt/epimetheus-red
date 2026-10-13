# Epimetheus Red — Verification Methodology

This document is our honesty contract. It states exactly how a finding becomes
"confirmed", what evidence we keep, what we have actually measured, and what
we refuse to claim. Every number cited here is reproducible from a committed
artifact; nothing is marketing.

## 1. The verification pipeline

Every engine finding passes through the same pipeline before it is customer-visible
(`platform/app/verify/verifier.py`, `platform/app/verify/llm_verifier.py`):

1. **Engine scan.** Guardiant, Atreides, Entropy, Leviathan, or Agentyc emits a
   raw finding with file:line or live-target evidence.
2. **Code-context prompt.** The finding is rendered into a verification prompt
   that includes the surrounding source code (not just the finding title), so
   the LLM reads the actual sink/source context before judging.
3. **LLM verdict.** A verifier backend (`hcnsec` by default) returns strict JSON:
   `{verdict, confidence, reason, adjusted_severity}` where `verdict` is
   `true_positive | false_positive | unclear`.
4. **Threshold annotation.** The verdict is annotated — never used to delete:

   | Verdict | Confidence | Status |
   |---|---|---|
   | `true_positive` | ≥ 0.90 | `confirmed` |
   | `false_positive` | ≥ 0.90 | `suspected_fp` — auto-triage bucket, **never shipped in client reports** |
   | anything else | < 0.90, or `unclear`, or verifier error | `needs_review` — a human looks at it |

**Why 0.90, and not a round guess.** The thresholds in `verifier.py` are
calibrated against the external-validation corpus (248 LLM-verified verdicts:
212-burst + 36-postfix, all on clean OSS repos, all confirmed false positives):

- 227 of 248 corpus false positives sit at confidence ≥ 0.90 (91.5%).
- The 21 below 0.90 are exactly the hedged calls ("does not establish attacker
  control…") — genuinely less-certain judgments that belong in front of a human.
- Setting the bar lower would re-promote false positives into customer-visible
  "confirmed" findings — the exact failure mode the precision plan fixes.
- The cost of a missed true positive is only a `needs_review` row, never a
  lost finding. Nothing is dropped or hidden; every finding keeps its original
  severity and status.

A guard-rail assertion in `verifier.py` enforces that the suspected-FP threshold
is never below the confirmed threshold: auto-triaging away a finding requires at
least as much confidence as auto-promoting one.

What the pipeline deliberately does **not** do:

- It does not delete findings. `suspected_fp` is a status, not a trash bin —
  the full record stays in the operator console and the evidence graph.
- It does not let the LLM invent findings. The verifier only judges findings an
  engine already produced; it can adjust severity, never create a finding.
- It does not average confidences or blend scores. One finding, one verdict,
  one reason string, stored verbatim.
- It does not claim the LLM is the ground truth. The thresholds are calibrated
  against hand-verified corpus outcomes, and the low-confidence band goes to
  humans precisely because we do not trust any single judge.

## 2. Evidence integrity

- Every piece of evidence is a hash-chained `Evidence` record
  (`hashlib`-based sha256 digests; Atreides receipts and Agentyc replay records
  arrive pre-chained and the platform verifies them). The `hash` and `verified`
  fields let any reader prove the chain was not tampered with after the fact.
- LLM verdicts are stored as evidence with `kind='llm_verification'`,
  hash-chained to the canonical verdict JSON — the prompt, the model, the raw
  verdict, and the annotation are all reconstructable.
- Each finding carries honest **provenance** (`evidence_kind`):
  - `target_verified` — the target was actually contacted and its response
    graded. This is a real observation against the target.
  - `static_analysis` — a code-pattern conclusion from reading source only; no
    live confirmation.
  - `policy_evaluation` — a firewall/policy posture metric computed **without**
    contacting the target. Explicitly *not* a target vulnerability.
- Reports never blur these categories. A policy simulation is never presented
  as an exploited finding.

Worked example from the corpus: the 41 Atreides `unauth_tools` findings on the
official MCP reference servers are 100% `target_verified` live `tools/list`
observations with hash-chained evidence, while the 212 Guardiant findings the
verifier rejected on the same targets carry `static_analysis` provenance and
never reach a client report. The reader can tell which is which in one field.

## 3. Accuracy philosophy

We publish measured precision and recall, with the caveats attached, and we
never say "100%". Three artifacts anchor every claim we make:

1. **`external-validation/results/verified-corpus.json`** — precision
   calibration. On clean OSS repos (autogen, langgraph) plus official MCP
   reference servers, 212 of 213 corpus findings were verified **false
   positives** at 0.954 mean LLM confidence (the 213th was hand-verified FP).
   Raw detector precision on clean repos is near zero for pattern classes like
   path-traversal and secrets; that is precisely why the verifier layer exists
   and why only 4 exec/pickle-style findings in autogen survived code reading.
2. **`external-validation/results/eval/_matrix.json`** — recall sweep against
   7 known-truth targets (7 targets, 33 cited seeded bugs in
   `external-validation/eval-suite/manifest.json`; 31 scored): **10 of 31
   seeded bugs found (~32%)**. Caveat, stated plainly: every target in that
   run recorded `guardiant_mode: fallback_after_cli_error` — Guardiant ran in
   *static fallback*, not AI mode. The AI-mode fix landed after this sweep;
   this recall figure is the static-fallback floor, not the current ceiling.
3. **`platform/tests/test_taint_py.py`** — the taint engine that replaced the
   FP classes: **4/4 planted taint flows caught, 6/6 safe lookalike fixtures
   clean (zero findings), and 98.5% suppression of the 198-locations
   corpus-negative pool** (≤3 misfires tolerated, ~1.5%). These gates run in CI.

What this buys us, stated honestly: a pipeline whose FP suppression is
measured against a real corpus, whose recall we have measured once (and only
once, under degraded mode — we will re-run before quoting a new number), and
whose residual uncertainty goes to humans rather than being hidden.

## 4. What the client gets

- **Operator console** — the full campaign view: every finding, engineer-native
  payloads, verdicts with confidence, and the needs-review queue.
- **Client report** — confirmed findings only, filtered of `suspected_fp`,
  with reproduction steps, evidence provenance per finding, and fix guidance
  (diff-level `hardening_delta` where available).
- **Public-safe trust center** — a shareable view that exposes methodology,
  measured accuracy artifacts, and campaign status without leaking source or
  exploit detail.
- **Evidence graph** — the security graph: nodes (tools, prompts, endpoints,
  code locations) and findings wired to hash-chained evidence, so every claim
  in the report can be clicked down to its raw record.

## 5. Lifecycle stages — current state, one honest line each

| Stage | Current state |
|---|---|
| **Discover** | Repo/MCP/endpoint surface discovery runs automatically (manifest scan, tools/list observation); coverage is breadth-first and will miss custom transports. |
| **Attack** | Five engines probe the surface; probe coverage is adversarial but bounded — we test what the manifest and live surface expose, not every business logic path. |
| **Verify** | LLM verdict layer with corpus-calibrated thresholds (Section 1); strong at FP suppression, recall still measured only at ~32% under static fallback. |
| **Reproduce** | Live reproduction produces hash-chained receipts (`target_verified`); static findings without reproduction are labeled as such, never promoted. |
| **Fix** | `hardening_delta` fix guidance is generated per finding; it is guidance reviewed by your engineers, not auto-merged patches. |
| **Retest** | Re-running the lifecycle against a patched repo/endpoint confirms remediation via evidence diff; retest coverage equals discovery coverage, nothing more. |
| **Prove** | The evidence graph + hash chain is the proof artifact: any claim can be independently re-verified from the stored records. |
| **Watch** | Scheduled re-scans flag drift between campaigns; watch detects changes in the discovered surface, not novel 0-days. |

If a future change makes any statement above untrue, this document changes
before the product does.

## 6. Known limitations we are not hiding

- Recall is far less characterized than precision. We have
  one recall sweep, on public vulnerable-by-design apps, under static fallback.
  Enterprise business-logic bugs are a different problem than command injection.
- The verifier shares blind spots with the model behind it. A verdict of
  `confirmed` means "engine + code-context + this model all agree," not
  "proven exploitable." Where exploitability matters, we ask for reproduction.
- LLM backends change. A model upgrade invalidates the 0.90 calibration until
  re-measured against the corpus; we re-run the corpus before switching
  verifier models and say so in the campaign notes if the band moves.
- Our corpus is Python-heavy (autogen, langgraph). Taint-gate coverage for
  other languages is thinner and improving; a finding's report card states
  which gates actually covered it.

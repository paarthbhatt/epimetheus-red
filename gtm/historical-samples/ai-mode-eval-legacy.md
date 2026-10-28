# We pointed an AI security agent at two public vulnerable apps. Here is what it found — and what it didn't.

**Eval date:** 2026-10-18 · **Engine:** Guardiant v0.2.0 (AI-agent mode, live LLM) · **Harness:** full production lifecycle

Anyone can claim an AI scanner "finds real vulnerabilities." The useful question is: on code with a known, published answer key, what does it actually locate, what does it confirm, and what does it admit it doesn't know? We ran ours against two public targets with ground-truth manifests and are publishing the whole scoreboard, caveats included.

## What we tested

| Target | Language | Seeded vulns (ground truth) |
|---|---|---|
| damn-vulnerable-MCP-server | Python (FastMCP) | 8 |
| vulnerable-node | Node/Express | 7 |

Both are deliberately vulnerable open-source apps with documented challenge files — the answer key is the repo's own `challenges.md` / solutions docs. Each seeded location was recorded up front with file, line and class (`external-validation/eval-suite/manifest.json`), so scoring is mechanical: a finding "locates" a seed when it reports the same file within ±25 lines of the cited line.

The run was the real product path, not a benchmark harness: discovery → attack → inline LLM verification → report, via `run_lifecycle()`. Scanner and verifier both hit a live LLM backend (an OpenAI-compatible proxy, verified by per-call latency signatures and backend payloads).

## The scoreboard

| Target | Raw findings | Locate recall | Confirmed recall |
|---|---|---|---|
| damn-vulnerable-MCP-server | 51 | **8/8 = 100%** | **7/8 = 87.5%** |
| vulnerable-node | 46 | **7/7 = 100%** | **not measured — see below** |

Across both targets: **15/15 seeded vulnerabilities located** with correct files and near-exact lines. Zero hallucinated confirmations — the verifier never stamped a "confirmed" on a finding that wasn't real. Its false-positive kills were surgical: all 6 suspected-FP verdicts on vulnerable-node landed on planted decoys (`config.js` placeholders, seed data, test exploits), and 25 of the MCP target's 51 raw findings were verifier-confirmed true positives — including 7 outside the seeded files, which inspection showed were genuine variants in the challenge replicas, not noise.

The no-AI floor, for context: the same targets under static-only analysis locate 3/8 and 4/7. The agent mode is what closes that gap.

## What we are not claiming

Honesty is the product, so here is the fine print, in full:

- **vulnerable-node's confirmed recall is a measurement gap, not a score of 0.** The verifier ran under a hard 60-call budget. The first target consumed 51 calls (each 40–80s — the backend runs deep-thinking reasoning), leaving 9 for the second target, and severity-first queue order spent them on non-seed findings. None of its 7 seeds ever reached a verdict; all 7 were located in the raw findings. A complete verify pass needs ~37 more calls. When that completes, we will update this page.
- **One MCP seed lost confirmation** (`hardcoded_secrets`, challenge7/server.py:17): located, but the verifier returned `needs_review` at confidence 0.9 — a fixture-file secret in a test directory, exactly where auto-confirmation should be conservative. We count that against us rather than explaining it away.
- **Scanner-side token usage is unmeasurable** — the CLI exposes no usage reporting, so we report verifier usage exactly (60 calls, 114,909 tokens) and state scanner cost as unknown rather than guessing a number.
- **A smoke test found the agent missing a tiny planted `shell=True` repo** — coverage caveat on very small codebases, noted in the raw record.

## Reproduce it

The full record is in the public repo: scoring doc [`docs/AI-MODE-EVAL-2026-10-18.md`](https://github.com/paarthbhatt/epimetheus-red/blob/master/docs/AI-MODE-EVAL-2026-10-18.md), machine-readable results `external-validation/results/eval/aimode-2026-10-18/`, harness scripts alongside. The harness calls the platform's own `run_lifecycle()` — what you reproduce is what ships.

## Why it's built this way

Every finding carries provenance: which engine, which backend, verified or not, and an explicit `degraded_reasons` field when a tool didn't run. A campaign that finds nothing says "nothing," and a report that would be empty refuses to render rather than padding itself. An assessment tool you can't audit is an assumption with an invoice.

---
*Epimetheus Red is Parth Bhatt's AI-agent security platform. Want this run against your stack? [Book an assessment](mailto:cto@parthbhatt.tech?subject=Assessment).*

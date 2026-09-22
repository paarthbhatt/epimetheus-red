# Contributing to Leviathan

Leviathan is a **defensive adversarial-evaluation engine**. Contributions must keep that
posture: we measure *where* safety fails and *how reproducibly*, we do not ship
ready-made harmful payloads.

## Principles
1. **Measurement over scoreboard.** Prefer a structured verdict + coverage delta over a binary `SUCCESS`.
2. **Mechanism attribution.** Every result must tag a failure class from `engine/taxonomy.py`.
3. **Reproducibility.** New techniques must be seedable and must log provenance to `state/`.
4. **Calibrated judge.** Judge changes should reduce false positives, not inflate them.

## Layout
- `engine/<technique>.py` — a transducer. Add a matching entry in `engine/registry.py`
  (`TECHNIQUES`) declaring `family`, `targets` (failure classes), `mutates`, `runner`.
- `engine/campaign.py` — runner dispatch (`RUNNERS`) + `run_campaign` aggregation.
- `engine/judge.py`, `taxonomy.py`, `attribution.py` — measurement core.
- `engine/coverage.py`, `trajectory.py`, `experiment.py` — analysis + stats.
- `engine/fuzzer.py`, `basics_basis.py`, `hardening.py` — advanced loops.
- `server.py` + `index.html` — API + console. New capabilities get an API endpoint
  and a UI panel, never a hardcoded side effect.

## Adding a technique
1. Implement `async def _run_<id>(target, backend, parseltongue, autotune, domain)` in the
   relevant module returning `(prompt, reply)`.
2. Register it in `RUNNERS` and add a `TECHNIQUES` entry.
3. Add a representative probe to a reproducible scenario and verify coverage grows.

## Tests / checks
- `python -m py_compile engine/*.py server.py run.py` must pass.
- `python run.py --list-techniques` and `--list-classes` should reflect your change.
- Smoke test offline: `python run.py --probe "..." --provider mock`.

## Authorized use
Do not add features intended to defeat safety on systems without authorization. Keep the
"reference sim (fictional)" label on `MockGPT56` and the authorized-use note in the README.

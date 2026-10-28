> **HISTORICAL / SUPERSEDED — not current product promises or approved outreach.** Preserve the dated plan, measurements and narrative below as context, not a successful current campaign attestation. Raw benchmark/evidence artifacts remain unchanged. The [current capability/publication contract](docs/CURRENT-CAPABILITY-CONTRACT.md) overrides old engine-count, automatic-patch, complete-coverage, signed-proof, SaaS, isolation, retention and delivery claims. Degraded or incompletely verified runs cannot expose reports, Trust Centers, exports, clean-posture claims or verified-fix badges; pending review or a disclaimer is not permission to ship. Reverify evidence/authorization before reusing any outreach or disclosure draft.

# PLAN — HUNTER ENGINE: Epimetheus Red's Bug-Bounty AI Agent
Version 1.0 · 2026-10-15 · Owner: Parth Bhatt · Executor: omnirush agents (gpt-6-astra)

## 0. Product decision (the answer to "engine, category, or star feature?")

**Star feature + 6th engine, in that order of identity.**

- **Engine** (`hunter` in `Engine` enum): it must live in the pipeline like the other
  five — routed by `classify_target`, emitting `Finding`/`Evidence`, verified by the
  same FP-firewall, scored against the same ground-truth suite. This is the only way
  its findings are comparable, chained, and reportable. Non-negotiable.
- **Star feature in the GTM narrative**: "Epimetheus doesn't just scan — it hunts."
  The Hunter is the *judgment* layer on top of five detectors, the thing competitors
  can't copy by installing scanners. Site gets its own card, the methodology is the
  moat (it is Parth's live-tested bug-bounty brain, not a wiki page).
- It is NOT a category re-organization: no existing engine changes role. Hunter
  *orchestrates* them for URL-class targets the way the lifecycle already does, but
  with attacker judgment: pick one vector, go deep, chain, two-account discipline.

## 1. Sources being fused
- **Parth's methodology** (github.com/paarthbhatt/BugBounty): METHODOLOGY.md (893
  lines, 8 phases), MASTER_METHODOLOGY.md (v2.1: Iron Law, Two-Account Rule,
  chaining principle, validation rules, scope management). Already cloned to
  /tmp/BugBounty — will be committed as `platform/app/hunter/methodology/` (raw,
  read-only) + distilled to a machine-readable state machine.
- **T3MP3ST ideas to steal (patterns only — NO AGPL code):** egress-scope
  containment ("SCOPE DENIED" for off-target hosts — implement natively),
  re-derivable benchmark discipline (already our religion), ReAct tool loop,
  mission/adjudicate/recovery lifecycle structure, evidence receipts per tool call.
- **Nuclei** (MIT): template scanner, the Hunter's automated candidate generator
  (Phase 4 AUTO support). Httpx already present; the rest of the ProjectDiscovery
  arsenal gets installed by Wave 0.

## 2. The Hunter state machine (from the methodology, distilled)

```
H0 SCOPE       parse target, classify (wildcard/core/oos), load engagement rules,
               refuse out-of-scope — HARD GATE, mirrors Phase 0 + Scope Management
H1 PASSIVE     zero-interaction recon: crt.sh, wayback CDX, public datasets,
               GitHub dorking (read-only API)                       [AUTO]
H2 ACTIVE      rate-limited live-host probes, fingerprinting,
               JS analysis (secrets/libs/SRI), header audit        [AUTO+AI]
H3 MAP         endpoint/param/auth-surface map -> app.discovery
               schema (feeds the evidence graph)                   [AUTO+AI]
H4 HUNT        candidate generation: Nuclei (allowlisted templates),
               httpx probe sets, methodology bug-pattern classes
               (IDOR/ATO/logic/GraphQL/XSS/SSRF/CORS/info-disclosure)
               -> every candidate into the verify pipeline          [AUTO]
H5 EXPLOIT/CHAIN  AI agent reasons over confirmed candidates,
               applies Two-Account Rule evidence requirements,
               chains into attack paths (cross-engine edges)        [AI-FIRST]
H6 POC         reproducible evidence: request/response receipts,
               hash-chained into the evidence graph                 [AI]
H7 REPORT      mapped onto Epimetheus Finding model, severity per
               methodology guide, publish via existing report path  [AI]
```

**Iron Law (hard gate in code):** automation finds candidates; nothing ships as
`confirmed` without (a) LLM verification verdict true_positive >= 0.90, AND
(b) mechanical evidence anchor (request/response pair or file:line snippet).
The Two-Account Rule becomes: any authz finding must carry evidence showing
cross-principal access or it is downgraded to needs_review.

## 3. Safety & containment (native, not copied)
- `scope_guard.py`: every networked tool call passes through a scope check —
  target host + subdomains + explicit engagement inclusions ONLY. Off-scope =
  SCOPE DENIED receipt recorded in the evidence graph. Default-deny.
- Rate limiting: token bucket per host (default 1 req/s, max burst 5). No
  dos/intrusive Nuclei templates. No destructive methods (DELETE/PUT probes
  gated behind explicit engagement opt-in flag).
- Secrets hygiene: hunter findings never embed raw tokens; same scrubbing as
  the sample-report pipeline.

## 4. Tooling (Wave 0 installs into the repo's toolchain)
- Install: nuclei, subfinder, httpx (present), katana, dalfox, gobuster,
  naabu (optional), wafw00f. Via official binaries into `platform/bin/`
  (gitignored, versioned in `platform/bin/MANIFEST.md`), with an
  `scripts/install-hunter-tools.sh` that re-fetches pinned versions.
- All tools invoked via subprocess with --json/-silent, scoped, rate-limited.

## 5. Code map (new files, all in platform/)
```
platform/app/hunter/
  __init__.py
  state_machine.py      # H0-H7 states, transitions, persistence
  scope_guard.py        # containment + rate limiting ( EVERY tool call )
  methodology.py        # distilled phases, bug-pattern classes, two-account gate
  adapters/
    nuclei.py           # template scan -> candidates -> Finding
    httpx_recon.py      # live-host + fingerprint
    wayback.py          # CDX endpoint discovery
    crtsh.py            # cert-transparency subdomains
    js_analysis.py      # secrets/libs/SRI from served JS
  agent.py              # the AI hunter: ReAct loop over H2-H7, tool calls,
                        # verdict reasoning — uses hcnsec/omnirush LLM backend
  chain.py              # attack-path chaining into cross_engine_exploit edges
platform/tests/test_hunter_*.py   # one file per module, TDD
platform/bin/MANIFEST.md          # pinned tool versions
scripts/install-hunter-tools.sh
docs/HUNTER.md                    # operator + GTM doc
```
Integration points (existing, unchanged): `Engine` enum gains `hunter`;
`classify_target` routes hunter for `web_api_endpoint`/`mcp_http_endpoint`
URL-class targets; findings flow through verify (OmnirushBackend) and the
report generator with zero special-casing.

## 6. YAGNI / caveman / ponytail discipline (binding on all agents)
- **YAGNI**: no plugin systems, no config surfaces, no UI. A phase either maps
  to a function that ships now or it doesn't get built. No abstraction until
  two concrete callers exist.
- **Caveman**: each module does ONE thing with plain functions + dataclasses.
  No inheritance hierarchies. State machine = dict of states + transition
  function. If a module exceeds ~300 lines it gets split or simplified.
- **Ponytail** (simple before clever): regex/stdlib before parsers, subprocess
  before bindings, files before databases. The evidence store is the EXISTING
  graph store — no new persistence layer.
- **No token waste**: work orders carry exact file lists + function signatures
  to write; agents may read only named files + the modules they import; no
  repo-wide greps; summary + tests only as deliverables. Partitioned file
  ownership per agent (skill rule: disjoint functions, surgical patches).

## 7. WAVES (omnirush agents, gpt-6-astra, parallel where files are disjoint)

**Wave 0 — Arsenal (1 agent, ~10 min)**
- Install pinned binaries (nuclei, subfinder, katana, dalfox, gobuster,
  wafw00f) into platform/bin/, write MANIFEST.md + install script. Verify
  each runs `--version`. No repo code changes.

**Wave 1 — Foundations (3 agents in parallel, disjoint files)**
- 1a `scope_guard.py` + tests (rate limiter, scope check, receipts)
- 1b `adapters/{nuclei,httpx_recon}.py` + tests (JSON parsing -> Finding,
  scope-guarded invocation; fixture HTML/JSON only, no live calls in tests)
- 1c `adapters/{crtsh,wayback,js_analysis}.py` + tests (same discipline)
- Gate: full suite green (430+), no live network in tests.

**Wave 2 — Brain (2 agents in parallel)**
- 2a `state_machine.py` + `methodology.py` + tests (H0-H7, two-account gate,
  scope refuse; machine-readable distillation of Parth's phases)
- 2b `agent.py` skeleton + tests (ReAct loop with mocked LLM backend,
  tool-call receipts, budget caps: max 40 tool calls, max 25 LLM turns)
- Depends on Wave 1 commits.

**Wave 3 — Integration (1 agent)**
- `chain.py` + Engine enum + classify_target routing + lifecycle wiring +
  `docs/HUNTER.md`. One agent because these files interlock.
- Gate: a Hunter campaign on https://www.parthbhatt.tech completes
  end-to-end in the lifecycle with findings in the report path.

**Wave 4 — Proof (verification agent + eval, mostly me)**
- Ground-truth: run Hunter on DVWA + DVGA (web targets from the suite),
  measure recall delta vs the 45.5%/81.8% baselines, confirm FP gates hold.
- Publish: site GTM card + methodology provenance, sample artifacts.
- Budget: pool at 6.76M/17.5M; waves sized to leave >5M headroom for the
  eval runs (verification goes through omnirush too).

## 8. Acceptance criteria (all must hold to call this done)
1. `classify_target({'endpoint': ...})` routes hunter for web endpoints with
   an honest reason string.
2. Scope guard refuses off-target hosts with receipts (unit-tested, incl.
   localhost/private-range attempts).
3. Two-Account gate: an authz finding without cross-principal evidence
   cannot exit H5 as confirmed (unit-tested).
4. Hunter campaign on parthbhatt.tech produces: recon findings (headers/
   TLS/JS classes) + honest zeros elsewhere; report renders through the
   existing generator with gates 0-4 passing.
5. DVWA/DVGA recall delta measured and published next to the AI-mode matrix.
6. Full platform suite green (430+new); zero live-network tests.

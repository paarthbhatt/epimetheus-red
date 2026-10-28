> **HISTORICAL / SUPERSEDED — not current product promises or approved outreach.** Preserve the dated plan, measurements and narrative below as context, not a successful current campaign attestation. Raw benchmark/evidence artifacts remain unchanged. The [current capability/publication contract](CURRENT-CAPABILITY-CONTRACT.md) overrides old engine-count, automatic-patch, complete-coverage, signed-proof, SaaS, isolation, retention and delivery claims. Degraded or incompletely verified runs cannot expose reports, Trust Centers, exports, clean-posture claims or verified-fix badges; pending review or a disclaimer is not permission to ship. Reverify evidence/authorization before reusing any outreach or disclosure draft.

# Stale / false claim audit — README, docs/, gtm/ marketing source

**Date**: 2026-10-18
**Method**: subagent evidence sweep + independent re-verification by the parent session. Every row's
"Evidence" is a command actually executed against the working tree or `origin/master`; parent-verified
rows are marked **[P]**. Repo state at audit: `master` @ `6ee0e2b`, 538 local tests green, CI green
(505/0F/0E/19S no-submodule).

Status key: **BROKEN** = link/asset fails today · **FALSE** = factually wrong about the repo ·
**STALE** = was true, now outdated · **NEEDS-COUNT** = number not verifiable this pass ·
**FIXED** = claimed-stale item checked and already clean.

---

## BROKEN — fixes immediately

| # | Location | Claim | Reality | Evidence | Fix |
|---|----------|-------|---------|----------|-----|
| B1 | `README.md:11`, `README.md:13` | Launch-film links `github.com/…/raw/master/brag-output/brag.mp4` (and poster `brag-output/brag.jpg`) | **404 on GitHub**: `git ls-files brag-output/brag.mp4 brag-output/brag.jpg` → empty; `brag-output/.gitignore` explicitly ignores `brag-output/brag.jpg` + `brag-output/brag.mp4`. The files exist only on local disk (42,474,750 bytes, Sep 28). **[P]** | `git ls-files brag-output/brag.mp4` → nothing; `cat brag-output/.gitignore` lists both paths | Either track a web-sized copy (≤10MB; current 42MB exceeds GitHub's 100MB soft policy margin) in a non-ignored path, or move the film to the Vercel site/YouTube and repoint both links |

## FALSE — claims wrong about the repo's nature

| # | Location | Claim | Reality | Evidence | Fix |
|---|----------|-------|---------|----------|-----|
| F1 | `README.md:7` | "one self-contained product repository. It **vendors** five specialized security engines" | Engines are **git submodules** (`.gitmodules`: Atreides, entropy-firewall, Agentyc, Guardiant, leviathan), and **three of five are private** (curl → 404 unauthenticated: Atreides, leviathan, entropy; this is exactly what broke the first CI run, run 39068287921). A fresh clone gets an empty `engines/` until `git submodule update`. **[P]** | `cat .gitmodules`; `curl -o /dev/null -w '%{http_code}' https://github.com/paarthbhatt/Atreides` → `404` | Rewrite: "pulls five engine submodules (two public, three private — CI uses a no-submodule suite; full suite needs an `ENGINES_PAT` or public repos)". Delete "self-contained". |
| F2 | `docs/ENGINE-SOURCES.md:1`, `:7`, `:21` | "**Vendored** engine sources" / "Vendored path" | Not vendored — submodule checkouts at pinned SHAs (drift is pinned-and-locked, not in-tree copies) | Same `.gitmodules`; file lives at `docs/ENGINE-SOURCES.md` | "Engine submodules" throughout |
| F3 | `README.md:5` | "attacks it in an **isolated sandbox**" | `platform/app/sandbox.py` self-describes: **containment layer, not a container boundary**; RLIMIT/fd/no-thread caps only — no Docker/nsjail/cgroup/egress allowlist (audit §5). CPU/mem/file caps exist (`sandbox_kwargs`, `allow_threads`), isolation does not | `platform/app/sandbox.py` module docstring **[P]** | "attacks it under OS resource containment (production deployments still need a container sandbox — roadmap)". Honest version of the same sentence. |

## STALE — numbers/descriptions outdated by this session's work

| # | Location | Claim | Reality | Evidence | Fix |
|---|----------|-------|---------|----------|-----|
| S1 | `README.md:72` | "Verified campaign: Guardiant + Entropy + Leviathan, **zero skipped engines**" | Six engines are wired (adds Atreides, Agentyc, Hunter); "zero skipped" is a per-run property now reported as `skipped_engines`, not a standing product fact — QA/demos legitimately show skips with reasons | `git log 9e136e8…6170646`; `skipped_engines` field in campaign runner **[P]** | "Verified campaign across all six engines; every skipped engine reported with its reason" |
| S2 | `gtm/COMPETITOR-TEARDOWN.md:40` | proof band: "**69 tests**, 47-pattern catalog, ~2.5–3 wired engines, Atreides/Agentyc **Phase 2**" | 538 local / 505 CI tests; **6** engines wired end-to-end (W5/W5d/W5e: playbooks, H1, MCP); Atreides/Agentyc are not Phase-2 anymore — both run in campaigns | suite runs; `by_engine` includes `atreides`, `agentyc` in campaign output **[P]** | Regenerate proof band from current suite + engines list |
| S3 | `gtm/DISCREPANCY-TABLE.md:14` | preserves the same reconciled-to numbers ("~2.5–3 wired…69 tests") | Same drift as S2; the table's own reconciliation is now stale | same as S2 **[P]** | Update the "Reconciled to" cell or mark the row historical (dated) |
| S4 | `gtm/07-ops-capital-roadmap.md:519`, `docs/PHASE-1-PLAN.md:11` | "**47-pattern** attack catalog / taxonomy" | **NEEDS-COUNT**: Phase 0 built the 47-pattern catalog historically, but no catalog file was located this pass to recount (hunter has `mcp_registry.json` only; discovery manifest reports `bug_classes: 33` — different artifact). Neither confirmed nor refuted | child sweep greps; no `catalog*.json` under `platform/app/hunter/` **[P]** | Locate the catalog source, count entries, then either keep 47 or update both docs to the true number. Do not change the number blind. |

## FIXED / NOT A CLAIM — checked, already clean (recorded to avoid re-flagging)

| # | Item | Result |
|---|------|--------|
| X1 | Site "Atreides/Agentyc 🔜 next integration" (flagged in Buffy §3) | **FIXED** — `grep -ri 'phase 2\|coming soon\|🔜' gtm/site-app/src/` → empty; W6 shipped all six engines across Engines/Lifecycle/Graph/Cta/EngineRing/Shards **[P]** |
| X2 | `docs/VISION.md:330` "529 successful" | **NOT A CLAIM** — context (`sed -n '327,333p'`) is an illustrative vision-doc dashboard mock ("12,431 attacks / 11,902 blocked / 529 successful / [▶ Start Campaign]"), not a test or product count **[P]** |
| X3 | "`run-local.sh` defaults `GUARDIANT_ENABLE_AI=1`" (Buffy §5 claim) | **Buffy's claim is stale** — current `scripts/run-local.sh` defaults to `0` (honest static mode); `.env.example` documents AI opt-in **[P]** |
| X4 | README Node version vs `setup.sh` gate | **FIXED** — both now accept Node 20+ (`setup.sh:13 NODE_MAJOR < 20` fails; README matches), commit `c9ee9c7` **[P]** |
| X5 | `.env.example` existence | **FIXED** — present and tracked, now including `ER_API_KEY` (commit `7fbcf7d`) **[P]** |
| X6 | Guardiant pin `ab0fd24` pushed | **VERIFIED** — child confirmed `git ls-remote` matches `origin/main`; Buffy's original blocker resolved **[P]** |

## Not covered this pass (scope note)

- **LLM-verification wording** (Buffy §3's ambiguity: "verified" in marketing vs `_aimode-matrix`
  recall_any 1.0/0.75/0.667 from eval artifacts, no independent key-spend): needs a wording pass
  deciding how "verified" is qualified wherever it appears on the site — parent session, next batch.
- **47-pattern recount** (S4): locate catalog first.
- Sitemap/SEO/meta files: not swept.

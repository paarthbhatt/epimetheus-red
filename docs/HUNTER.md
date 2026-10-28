# Hunter — bounded URL assessment integration

Hunter is platform code for scope-checked URL reconnaissance and candidate
playbooks. It is **not a guarantee of complete autonomous execution of the manual
bug-bounty methodology**. Read the
[current capability/publication contract](CURRENT-CAPABILITY-CONTRACT.md).

## Workflow and evidence boundaries

The implementation has H0–H7 scope/recon/surface/hunt/chain/PoC/verification phases
and tool adapters. Record what actually executed, tool availability, receipts,
errors and scope exclusions. A phase label, generated curl command, receipt count
or zero candidates does not establish completed testing or a clean target.
Unavailable tools/requested phases are failed/degraded diagnostics; they do not
become a silently empty assessment.

**Iron Law:** candidate automation must not create customer confirmation without
real LLM adjudication plus an evidence anchor and same-target reproduction of the
claimed harm. **Two-Account Rule:** authorization impact requires two distinct
principals and demonstrated cross-principal access, not merely a response code.
Missing evidence remains `needs_review`, not a confirmed vulnerability.

Causal/graph chains must retain actual participating evidence. Inferred compatibility
is not exploit execution. Generated replay-only PoCs do not mean the request was run.
The standalone Hunter summary is an operator diagnostic, not a customer publication
waiver. A degraded/incompletely verified run may not produce/expose reports, Trust
Centers, exports, clean-posture claims or verified-fix badges.

## Scope and tools

Only test explicitly authorized targets. Scope/rate checks and receipts exist;
operators must still verify the effective host/subdomain/redirect policy, permitted
actions and exclusions. Do not infer client authorization from a URL. Bundled tool
provenance is documented in `platform/bin/MANIFEST.md`; tool availability and actual
execution must be recorded, not assumed from that manifest.

MCP self-service, where used, must be a reviewed registry/tool/policy-controlled
capability with bounded subprocess execution and receipts. Do not infer safe or
complete autonomy from default policy booleans. Historical enablement directives in
`HUNTER-AUTONOMY.md` are not a current enforcement attestation.

## CLI

From `platform/`, inspect the current interface before authorized execution:

```bash
.venv/bin/python -m app.hunter_cli --help
# Authorized example only; this invokes network tools when actually executed.
.venv/bin/python -m app.hunter_cli --url https://authorized-staging.example \
  --out-dir /path/to/engagement/hunter-diagnostics
```

The inspected parser supports `--url` and `--out-dir`, not a positional URL or
`--vector`/`--detailed` flags. No Hunter network campaign was run by the claims audit.

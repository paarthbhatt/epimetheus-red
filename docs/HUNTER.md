# Hunter

Hunter is Epimetheus Red's URL-class hunting engine. It runs bounded
reconnaissance and candidate scanning, then emits the same `Finding` and
`Evidence` objects as every other engine. Hunter is not a license to scan
arbitrary hosts: every tool call is scope-checked and rate-limited.

## H0-H7 phases

| Phase | Name | Purpose |
| --- | --- | --- |
| H0 | Scope | Parse the target and hard-deny out-of-scope hosts. |
| H1 | Passive | Gather zero-interaction public surface information. |
| H2 | Active | Probe the approved live host and fingerprint it. |
| H3 | Surface | Map endpoints, parameters, and authorization surfaces. |
| H4 | Hunt | Generate candidates with approved scanner templates and one vector. |
| H5 | Chain | Reason about exploit chains and authorization boundaries. |
| H6 | PoC | Preserve reproducible request/response evidence. |
| H7 | Report | Map the result to the platform report and evidence graph. |

The current URL entry point uses the H2 `httpx` probe and H4 `nuclei`
candidate scan. Unsupported or unavailable tooling degrades to an honest
empty result; it never fabricates a finding.

## Methodology gates

**Iron Law:** automation may find candidates, but nothing is confirmed without
an LLM verification verdict of at least 0.90 and a mechanical evidence anchor
(a request/response pair or a file-and-line snippet).

**Two-Account Rule:** an authorization finding must show access across two
distinct principals. Without attacker and victim evidence it remains
`needs_review` and cannot leave the chain/PoC gates as confirmed.

## Scope guard

The default policy allows the supplied HTTP(S) host and its subdomains, with a
token bucket of one request per second and a burst of five. Private and
loopback ranges are hard-denied, including RFC1918 addresses, link-local
addresses, IPv6 loopback, `localhost`, and `*.localhost`. `file:` and `data:`
URLs are also denied. Every decision is recorded as a scope receipt before a
network-capable tool can run.

## Bundled tools

Hunter invokes pinned command-line tools from `platform/bin/`:

- `httpx` — live host probing and technology fingerprinting;
- `nuclei` — non-intrusive template candidate scanning;
- `subfinder`, `katana`, `dalfox`, `gobuster`, and `wafw00f` are part of the
  bundled arsenal for later phase adapters.

The binary manifest is at `platform/bin/MANIFEST.md`. Tool installation is
documented in `scripts/install-hunter-tools.sh`.

## Run it

From the platform directory:

```bash
python -m app.hunter_cli --url https://example.com
python -m app.hunter_cli --url https://example.com --out-dir reports/my-hunt
```

The CLI prints JSON containing completed phases, tools attempted, candidate and
confirmed counts, receipt counts by phase, and the standalone report path.
Scope denial exits non-zero and prints the denial reason. In a campaign, a
Hunter error is recorded in `skipped_engines`; other engines and the shared
verify/report pipeline continue unchanged.

## Full autonomy map

| Phase | Executable work | Proof output |
| --- | --- | --- |
| H0 | Scope guard and rate-limit admission | Scope receipt |
| H1 | Passive certificates, archive, and JavaScript surface collection | Recon receipts |
| H2 | Httpx host probe and fingerprinting | Probe receipt |
| H3 | Surface endpoints and optional capability self-service | Surface/MCP receipts |
| H4 | Nuclei plus the selected 4.1–4.8 methodology playbook | Candidate evidence |
| H5 | Compatible recon → surface → hunt findings become causal chains | `cross_engine_exploit` edge and chain Finding |
| H6 | Confirmed finding request/response becomes a replay-only PoC | Redacted curl and replay record |
| H7 | Shared verifier annotates confidence and report consumes only honest status | Verification receipt and report data |

H5 never invents a receipt ID: a participating Hunter finding must carry an
explicit evidence receipt. Chains require at least two compatible findings and
reuse the graph store's `cross_engine_exploit` relation. H6 does not execute a
new request; its curl line is an operator instruction only. H7 uses the
platform verifier and a finding cannot become confirmed without the calibrated
0.90 verdict threshold and mechanical evidence anchor.

## MCP self-service

When a phase declares a missing capability, `app.hunter.mcp_selfserve` can look
up a reviewed server in `platform/app/hunter/mcp_registry.json`. It is
**disabled by default** and requires `mcp_selfserve: true` in the engagement
policy. The module launches only the registry command, only allowlisted tools,
over stdio, with a bounded timeout and capped stdout. Every attempt records a
receipt naming the server, tool, and reason. Private and loopback URLs in a
registry command are hard-denied; the registry is committed and never fetched
at runtime.

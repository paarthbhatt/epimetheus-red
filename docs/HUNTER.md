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

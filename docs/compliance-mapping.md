> **HISTORICAL / SUPERSEDED — not current product promises or approved outreach.** Preserve the dated plan, measurements and narrative below as context, not a successful current campaign attestation. Raw benchmark/evidence artifacts remain unchanged. The [current capability/publication contract](CURRENT-CAPABILITY-CONTRACT.md) overrides old engine-count, automatic-patch, complete-coverage, signed-proof, SaaS, isolation, retention and delivery claims. Degraded or incompletely verified runs cannot expose reports, Trust Centers, exports, clean-posture claims or verified-fix badges; pending review or a disclaimer is not permission to ship. Reverify evidence/authorization before reusing any outreach or disclosure draft.

# Compliance & framework mapping

Generated from `docs/compliance-mapping.json` — do not hand-edit this table; edit the JSON and regenerate.

Coverage legend: **full** = shipped capability + measurable evidence artifact today; **partial** = capability exists but with a documented gap (recall, precision, or scope caveat); **roadmap** = not built yet. Evidence: every finding carries hash-chained sha256 `Evidence`; LLM verification verdicts persist as `kind='llm_verification'` (0.90 threshold, `app/verify/verifier.py`).

Measured artifacts cited below: `external-validation/results/verified-corpus.json` (212-finding machine-verified precision corpus), `external-validation/results/eval/_matrix.json` (seeded-bug recall sweep 10/31, guardiant-degraded-mode caveat), `platform/tests/test_taint_py.py` (taint gates 4/4 planted flows, 98.5% FP suppression).

## Summary

39 controls mapped — full 4, partial 23, roadmap 12.

| Framework | Controls | Full | Partial | Roadmap |
|---|---|---|---|---|
| SOC 2 (Trust Services Criteria) | 5 | 1 | 3 | 1 |
| ISO/IEC 27001:2022 Annex A | 5 | 1 | 3 | 1 |
| OWASP Top 10 for LLM Applications 2025 | 10 | 0 | 5 | 5 |
| OWASP Top 10 for Agentic Applications 2026 (ASI IDs: verify-before-citing) | 7 | 0 | 4 | 3 |
| MITRE ATLAS (IDs not re-verified this pass where marked) | 4 | 0 | 3 | 1 |
| NIST AI RMF 1.0 (subcategory IDs marked verify-before-citing where not re-checked) | 5 | 2 | 3 | 0 |
| PCI DSS 4.0 (angle mapping; not a PCI-validated scanner) | 3 | 0 | 2 | 1 |

## Mapping

### SOC 2 (Trust Services Criteria)

| Control | Epimetheus capability | Engines | Evidence artifact | Coverage |
|---|---|---|---|---|
| CC3.2 Risk identification | Discovery maps target attack surface and selects relevant engines per campaign; measured coverage gaps recorded in eval matrix | all | Campaign ledger + Security Graph; external-validation/results/eval/_matrix.json | partial |
| CC4.1 Ongoing evaluations | Continuous campaign model with retest states; repeatable external-validation harness (recall sweep, precision corpus) | all | Campaign ledger; external-validation/results/eval/_matrix.json; external-validation/results/verified-corpus.json | full |
| CC7.1 Detection of vulnerabilities | Guardiant static scans + Atreides live MCP audit; detection breadth confirmed, precision gap documented (FP-dominated raw output pre-verification) | Guardiant, Atreides | Hash-chained Evidence; external-validation/results/verified-corpus.json | partial |
| CC7.2 Monitoring for anomalies | Agentyc production trace replay / incident monitoring not yet integrated | Agentyc | Evidence kind=receipt | roadmap |
| CC8.1 Change evaluation | Approval-gated patch/PR workflow; retest proves fix before closure | Guardiant | Retest state in report; technical report section | partial |

### ISO/IEC 27001:2022 Annex A

| Control | Epimetheus capability | Engines | Evidence artifact | Coverage |
|---|---|---|---|---|
| A.8.8 Management of technical vulnerabilities | Engine campaigns rank findings with LLM verification verdicts; recall 10/31 seeded bugs in guardiant-degraded mode (caveat: fallback_after_cli_error) | Guardiant, Atreides, Entropy, Leviathan | Findings + llm_verification verdicts; external-validation/results/eval/_matrix.json | partial |
| A.8.16 Monitoring activities | Runtime agent telemetry monitoring via Agentyc replay | Agentyc | Evidence kind=receipt | roadmap |
| A.8.25 Secure development lifecycle | Guardiant source-code review class coverage (exec/eval, deserialization, injection) with taint gates | Guardiant | Technical report code-findings section; platform/tests/test_taint_py.py | partial |
| A.8.28 Secure coding practices | Findings drive suggested fixes with retest verification; Python taint engine gates 4/4 planted source-to-sink flows with 98.5% FP suppression | Guardiant | platform/tests/test_taint_py.py; suggested-fix section of technical report | partial |
| A.8.29 Secure development and test environments | Disposable sandbox: read-only mounts, egress allowlists, no inherited credentials, resource budgets, encrypted evidence retention | all | Assessment safety model (README); campaign config | full |

### OWASP Top 10 for LLM Applications 2025

| Control | Epimetheus capability | Engines | Evidence artifact | Coverage |
|---|---|---|---|---|
| LLM01:2025 Prompt Injection | Entropy firewall screening (policy_evaluation) + Leviathan adversarial injection suites; live-target model reachability limited in current sweep | Entropy, Leviathan | Evidence kind=policy_evaluation; report: injection-firewall section | partial |
| LLM02:2025 Insecure Output Handling | Guardiant output-sink analysis (exec/eval, pickle deserialization, path traversal) with taint gates | Guardiant | Evidence kind=llm_verification (threshold 0.90, app/verify/verifier.py); hash-chained sha256 Evidence; platform/tests/test_taint_py.py | partial |
| LLM03:2025 Training Data Poisoning | No training-data provenance testing capability | [] | — | roadmap |
| LLM04:2025 Model and Denial of Service | No resource-exhaustion / loop-probing campaigns | [] | — | roadmap |
| LLM05:2025 Supply Chain | Guardiant supply-chain and dependency analysis; secrets detector FP-dominated per precision audit | Guardiant | Code-findings section; external-validation/results/verified-corpus.json | partial |
| LLM06:2025 Sensitive Information Disclosure | Guardiant hardcoded-secret detection + Entropy policy-bypass/discrimination rules; secrets precision gap documented | Guardiant, Entropy | Findings + external-validation/results/verified-corpus.json | partial |
| LLM07:2025 Insecure Design | No design-review / threat-model automation | [] | — | roadmap |
| LLM08:2025 Excessive Agency | Atreides live MCP authz audit: 41/41 sampled findings target_verified live observations; severity needs stdio-vs-HTTP calibration | Atreides | Evidence kind=target_verified (hash-chained sha256); report: MCP attack-surface section | partial |
| LLM09:2025 Misinformation | Leviathan system-prompt-adherence signal exists but unverified; no hallucination measurement | Leviathan | Leviathan eval output (unverified) | roadmap |
| LLM10:2025 Unbounded Consumption | No token/cost-consumption probing | [] | — | roadmap |

### OWASP Top 10 for Agentic Applications 2026 (ASI IDs: verify-before-citing)

| Control | Epimetheus capability | Engines | Evidence artifact | Coverage |
|---|---|---|---|---|
| ASI01 Agent prompt injection | Entropy injection firewall + Leviathan adversarial campaigns against agent entry points | Entropy, Leviathan | Evidence kind=policy_evaluation; report: injection-firewall section | partial |
| ASI02 Tool misuse / excessive agency | Atreides live tools/list + authz audit of MCP servers and agent tools | Atreides | Evidence kind=target_verified (hash-chained sha256); report: MCP attack-surface section | partial |
| ASI03 Privilege compromise | Atreides signed decision receipts on tool calls; Agentyc runtime replay for post-hoc privilege-path review | Atreides, Agentyc | Evidence kind=target_verified (hash-chained sha256); report: MCP attack-surface section; Evidence kind=receipt (trace replay); report: incident section | partial |
| ASI04 Memory / context poisoning | No memory-store poisoning test suites | [] | — | roadmap |
| ASI05 Agent impersonation / identity abuse | No agent identity/forgery testing | [] | — | roadmap |
| ASI06 Unexpected code execution | Guardiant exec/eval/new Function detection + Python taint engine (4/4 planted flows gated, 98.5% suppression) | Guardiant | platform/tests/test_taint_py.py | partial |
| ASI07 Cascading multi-agent failures | Multi-agent cascade analysis deferred with Agentyc integration | Agentyc | — | roadmap |

### MITRE ATLAS (IDs not re-verified this pass where marked)

| Control | Epimetheus capability | Engines | Evidence artifact | Coverage |
|---|---|---|---|---|
| AML.T0051.001 Direct prompt injection | Leviathan adversarial eval suite exercises direct injection on reachable models | Leviathan, Entropy | Evidence kind=policy_evaluation; report: injection-firewall section | partial |
| AML.T0051.002 Indirect prompt injection | Entropy firewall evaluates injected-content classes; indirect channel (RAG/tool output) coverage partial | Entropy | Evidence kind=policy_evaluation; report: injection-firewall section | partial |
| AML.T0054 AI model access (verify-before-citing)) | Atreides observes live MCP server authz posture including unauthenticated tool exposure | Atreides | Evidence kind=target_verified (hash-chained sha256); report: MCP attack-surface section | partial |
| AML.T009x Agentic evasion/monitoring-evasion techniques (IDs verify-before-citing) | Trace-replay based detection of agent runtime anomalies | Agentyc | Evidence kind=receipt (trace replay); report: incident section | roadmap |

### NIST AI RMF 1.0 (subcategory IDs marked verify-before-citing where not re-checked)

| Control | Epimetheus capability | Engines | Evidence artifact | Coverage |
|---|---|---|---|---|
| MEASURE 2.9 Adverse behaviors are tracked | Every finding carries hash-chained Evidence; LLM verification verdicts persisted kind='llm_verification' at 0.90 threshold; FP/suspect verdicts retained, not discarded | all | Evidence kind=llm_verification (threshold 0.90, app/verify/verifier.py); hash-chained sha256 Evidence | full |
| MEASURE 2.10 Third-party/AI-component risks tracked (verify-before-citing)) | Atreides audits third-party MCP servers; Guardiant audits vendored/upstream OSS (autogen, langgraph corpus) | Atreides, Guardiant | Verified corpus report; external-validation/results/verified-corpus.json | partial |
| MEASURE category 3 documented analytics approach (verify-before-citing)) | Published external-validation methodology: 212-finding machine-verified precision corpus + seeded-bug recall matrix with degraded-mode caveats | Guardiant, Atreides | external-validation/results/verified-corpus.json; external-validation/results/eval/_matrix.json | full |
| MANAGE 2.2 Risks mitigated per metrics (verify-before-citing) | Suggested fixes + approval-gated PR + retest-before-close workflow | Guardiant | Retest state; remediation report section | partial |
| MAP 1.x Organizational AI context mapped (verify-before-citing)) | Asset discovery + attack-surface mapping per target; engine selection is context-driven, not blanket | all | Campaign ledger Security Graph section | partial |

### PCI DSS 4.0 (angle mapping; not a PCI-validated scanner)

| Control | Epimetheus capability | Engines | Evidence artifact | Coverage |
|---|---|---|---|---|
| Req 6.3 Identify and address vulnerabilities (verify exact sub-req before citing) | Guardiant source-level vulnerability detection for AI app code in scope; verification verdicts reduce remediation noise | Guardiant | llm_verification verdicts; Evidence kind=llm_verification (threshold 0.90, app/verify/verifier.py); hash-chained sha256 Evidence | partial |
| Req 11.3 Vulnerability scanning (verify exact sub-req before citing) | Campaign-based scan cadence + retest cycles against in-scope targets; live MCP surface observation | Guardiant, Atreides | external-validation/results/eval/_matrix.json; Evidence kind=target_verified (hash-chained sha256); report: MCP attack-surface section | partial |
| Req 12.10 Incident response plan (verify exact sub-req before citing) | Agentyc replay receipts as IR evidence; not yet integrated | Agentyc | Evidence kind=receipt (trace replay); report: incident section | roadmap |


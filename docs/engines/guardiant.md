> **UPSTREAM ENGINE REVIEW — historical/integration context.** Standalone engine capabilities below are not Epimetheus current customer promises. See the [current platform contract](../CURRENT-CAPABILITY-CONTRACT.md); adapter presence does not establish successful target-bound execution or publication eligibility.

# Guardiant Technical Review

## 1) ARCHITECTURE & PACKAGE LAYOUT

Guardiant is a TypeScript monorepo managed with `pnpm` (`packageManager: pnpm@9.15.0`, `package.json:52`) and Turborepo (`turbo.json:1-25`). Its code is partitioned under `apps/` (3 applications) and `packages/` (4 shared packages):

### Applications (`apps/`)

- **`apps/cli` (`@guardiant/cli`, `apps/cli/package.json:2`):** Command-line interface built with Commander (`commander: ^12.1.0`), Chalk, Ora, Ink, and React (`apps/cli/package.json:59-69`). Registers the `guardiant` and `vibeguard` binaries (`apps/cli/package.json:28-31`). It coordinates the scanning lifecycle, report formatting, PoC exploit generation, and automated patch creation by invoking `@guardiant/core`, while optionally persisting runs to SQLite via `@guardiant/database` and enqueueing background jobs via `@guardiant/queue`. Key files: `apps/cli/src/index.ts`, `apps/cli/src/commands/scan.ts`, `apps/cli/src/commands/report.ts`, `apps/cli/src/commands/exploit.ts`, `apps/cli/src/commands/fix.ts`, `apps/cli/src/validation/scan-args.ts`.
- **`apps/vscode` (`guardiant-vscode`, `apps/vscode/package.json:2`):** Visual Studio Code extension providing real-time vulnerability diagnostics as developers type/save (`apps/vscode/src/extension.ts:91-96`), a workspace scan command `guardiant.scanWorkspace` (`apps/vscode/src/extension.ts:43-69`), and quick-fix CodeAction providers. Directly imports `Orchestrator` from `@guardiant/core`. Key files: `apps/vscode/src/extension.ts`.
- **`apps/web` (`@guardiant/web`, `apps/web/package.json:2`):** Static web landing and dashboard interface served via `sirv-cli` on port 3000 (`apps/web/package.json:6-12`). Contains static presentation assets; no server-side backend logic lives in this app. Key files: `apps/web/index.html`, `apps/web/package.json`.

### Packages (`packages/`)

- **`packages/core` (`@guardiant/core`, `packages/core/package.json:2`):** Central scanning engine and agent coordinator. Manages the 10-agent swarm (`recon`, `baas`, `secrets`, `auth`, `injection`, `supply_chain`, `business_logic`, `race_condition`, `exploit`, `fix`), the `CriticAgent` reflection pass, LLM completions via Anthropic/OpenAI/Gemini SDKs, AST/regex analyzers (VCVF matcher, CVC chain builder, TIEF trust inversion detector), application classification, finding validation/suppression, and report generators (including SARIF). Key files: `packages/core/src/orchestrator/orchestrator.ts`, `packages/core/src/agents/registry.ts`, `packages/core/src/analyzers/vcvf-matcher.ts`, `packages/core/src/analyzers/cvc-analyzer.ts`, `packages/core/src/analyzers/tief-detector.ts`, `packages/core/src/analyzers/ast-parser.ts`, `packages/core/src/rules/rule-loader.ts`, `packages/core/src/classifier/app-classifier.ts`, `packages/core/src/validators/finding-validator.ts`, `packages/core/src/agents/critic-agent.ts`, `packages/core/src/report/generator.ts`.
- **`packages/shared` (`@guardiant/shared`, `packages/shared/package.json:2`):** Shared domain types, Zod schemas, security constants, and utility helpers used across all apps and packages. Defines `Finding`, `ScanResult`, `Report`, `AgentResult`, `ScanConfig`, OWASP categories, severity models, and default VCVF patterns. Key files: `packages/shared/src/types/vulnerability.ts`, `packages/shared/src/types/scan.ts`, `packages/shared/src/types/agent.ts`, `packages/shared/src/types/report.ts`, `packages/shared/src/constants/severities.ts`, `packages/shared/src/constants/vcvf-patterns.ts`, `packages/shared/src/utils/logger.ts`.
- **`packages/database` (`@guardiant/database`, `packages/database/package.json:2`):** Persistence layer utilizing SQLite with Drizzle ORM (`drizzle.config.ts:1-8`). Manages database connections and CRUD operations for scans, agent runs, and findings. Designed with optional `better-sqlite3` binding; gracefully falls back to ephemeral execution when native SQLite compilation fails. Key files: `packages/database/src/schema/index.ts`, `packages/database/src/connection.ts`, `packages/database/src/operations/scans.ts`, `packages/database/src/operations/findings.ts`.
- **`packages/queue` (`@guardiant/queue`, `packages/queue/package.json:2`):** Background job processing module with dual backends: an in-memory queue for local execution and a BullMQ/Redis queue for distributed, asynchronous worker execution of scans, agent tasks, analysis, and report generation. Key files: `packages/queue/src/queues/memory-queue.ts`, `packages/queue/src/queues/redis-queue.ts`, `packages/queue/src/jobs/scan-job.ts`, `packages/queue/src/jobs/agent-job.ts`.

---

## 2) ENTRYPOINTS

Guardiant provides CLI commands, programmatic TypeScript library entrypoints, and job queue handlers. It does not provide a standalone HTTP/REST API server.

### (a) CLI Commands
Exposed via binary links `guardiant` and `vibeguard` (`apps/cli/package.json:28-31`, `apps/cli/src/index.ts:24-55`):
- **`guardiant scan <target> [options]`** (`apps/cli/src/commands/scan.ts:178-478`): Primary CLI scanning command. Supports targets as URLs, directory paths, or git repository paths (`-t, --type <url|directory|repository>`, `scan.ts:181`). Flags allow agent selection (`-a, --agents <list>`, `scan.ts:182`), concurrency limits (`--max-concurrency <n>`, `scan.ts:185`), incremental git scanning (`--incremental --base-ref <ref>`, `scan.ts:190-191`), early termination on criticals (`--stop-on-critical`, `scan.ts:187`), and structured output formatting (`-f, --format <json|markdown|html|sarif> -o <path>`, `scan.ts:188-189`).
- **`guardiant report <scan-id> [options]`** (`apps/cli/src/commands/report.ts:8-60`): Reads persisted scan and finding records from SQLite and formats reports tailored to audience (`-a <executive|developer|security>`).
- **`guardiant exploit <target>`** (`apps/cli/src/commands/exploit.ts:85`): Runs exploit generation against targets to generate runnable or educational attack PoCs.
- **`guardiant fix <target>`** (`apps/cli/src/commands/fix.ts:79`): Generates unified diff patches for detected vulnerabilities.
- **`guardiant config`** (`apps/cli/src/commands/config.ts`) & **`guardiant version`** (`apps/cli/src/commands/version.ts`).

### (b) Programmatic / Headless Entrypoint (Orchestrator Interface)
The headless programmatic entrypoint an orchestrator calls in-process is:
- **`Orchestrator.prototype.runScan(config: ScanConfig)`** in `packages/core/src/orchestrator/orchestrator.ts:40-318`.
- Exported from `@guardiant/core` root (`packages/core/src/index.ts:4`) via the factory function `createOrchestrator()` (`packages/core/src/orchestrator/orchestrator.ts:465-467`).
- Programmatic usage:
  ```ts
  import { createOrchestrator, registerDefaultAgents } from '@guardiant/core';
  registerDefaultAgents(); // packages/core/src/agents/registry.ts:133
  const orchestrator = createOrchestrator();
  const results = await orchestrator.runScan({
    target: '/path/to/target',
    type: 'directory',
    maxConcurrency: 4,
    timeout: 600000,
  });
  ```
- Alternatively, headless CLI execution via standard I/O:
  `guardiant scan /path/to/target -t directory -f json -o /path/to/output.json` (`apps/cli/src/commands/scan.ts:43-57, 432-446`) or `-f sarif -o output.sarif` (`apps/cli/src/commands/scan.ts:28-41`).

### (c) Other Entrypoints
- **Job Worker:** `ScanJobProcessor` in `packages/queue/src/jobs/scan-job.ts:1` handles background execution when driven by BullMQ / Redis queues.
- **VS Code Extension:** `activate()` in `apps/vscode/src/extension.ts:36`.
- **HTTP/API Server:** None exists. `apps/web` serves only static assets (`sirv-cli`). An external HTTP adapter would need to be added if Epimetheus Red requires REST/gRPC communication.

---

## 3) THE FINDINGS / OUTPUT FORMAT

This is the primary contract for Epimetheus Red integration.

### (a) Top-Level Object Shapes

1. **In-Memory Orchestrator Result (`packages/core/src/orchestrator/orchestrator.ts:40-49`):**
   ```ts
   Promise<{
     findings: Finding[];
     agentResults: Record<AgentId, AgentResult>;
     chains: VulnerabilityChain[];
     vcvfFingerprints: VCVFFingerprint[];
     trustInversions: TrustInversion[];
     reconData?: ReconData;
     exploitNarratives: ExploitNarrative[];
     fixPatches: FixPatch[];
   }>
   ```

2. **`ScanResult` Interface (`packages/shared/src/types/scan.ts:146-173`):**
   - `scanId: string` (`scan.ts:148`)
   - `config: ScanConfig` (`scan.ts:149`)
   - `status: ScanStatus` (`'pending' | 'running' | 'completed' | 'failed' | 'cancelled'`, `scan.ts:8, 152`)
   - `findings: Finding[]` (`scan.ts:154`)
   - `agentResults: Record<AgentId, AgentResult>` (`scan.ts:156`)
   - `chains: VulnerabilityChain[]` (`scan.ts:158`)
   - `vcvfFingerprints: VCVFFingerprint[]` (`scan.ts:160`)
   - `trustInversions: TrustInversion[]` (`scan.ts:162`)
   - `duration: number` (`scan.ts:164`)
   - `timestamps: { created: string; started?: string; completed?: string }` (`scan.ts:166-170`)
   - `error?: string` (`scan.ts:172`)

3. **CLI JSON File Envelope (`apps/cli/src/commands/scan.ts:43-57`):**
   ```json
   {
     "scanId": "scan-1726942485-abc123",
     "target": "https://example.com",
     "duration": 45120,
     "findings": [...],
     "chains": [...],
     "trustInversions": [...],
     "exploitNarratives": [...],
     "fixPatches": [...],
     "agentResults": {
       "recon": { "status": "completed", "findings": 0, "duration": 5200 },
       "secrets": { "status": "completed", "findings": 1, "duration": 1800 }
     }
   }
   ```

4. **`Report` Interface (`packages/shared/src/types/report.ts:175-202`):** Produced by `ReportGenerator.generate()` (`packages/core/src/report/generator.ts:36-50`). Wraps `id`, `scanId`, `target`, `timestamp`, `duration`, `agentResults`, `findings`, `chains`, `vcvfFingerprints`, `trustInversions`, with optional audience projections (`executive: ExecutiveSummary`, `developer: DeveloperReport`, `security: SecurityReport`).

5. **SARIF v2.1.0 (`packages/core/src/report/formats/sarif.ts:7-106`):** Standard OASIS SARIF output for GitHub Code Scanning compatibility.

### (b) Per-Finding Record Shape (`Finding`)
The core finding record is defined in `packages/shared/src/types/vulnerability.ts:147-180` and validated at runtime by `FindingSchema` (`vulnerability.ts:185-230`):

- **`id` (`string`, line 149):** Unique finding identifier (e.g. `"f1"`, `"finding_injection_llm_0_1726942485"`).
- **`title` (`string`, line 151):** Human-readable vulnerability name.
- **`description` (`string`, line 153):** Detailed technical explanation of the issue.
- **`severity` (`Severity`, line 155):** Enumerated severity string (`'critical' | 'high' | 'medium' | 'low' | 'info'`).
- **`category` (`OWASPCategory`, line 157):** OWASP Top 10 (2021) enum code:
  `'A01_BROKEN_ACCESS_CONTROL' | 'A02_CRYPTOGRAPHIC_FAILURES' | 'A03_INJECTION' | 'A04_INSECURE_DESIGN' | 'A05_SECURITY_MISCONFIGURATION' | 'A06_VULNERABLE_COMPONENTS' | 'A07_AUTH_FAILURES' | 'A08_INTEGRITY_FAILURES' | 'A09_LOGGING_FAILURES' | 'A10_SSRF'` (`vulnerability.ts:12-22`).
- **`cvssScore` (`number`, line 159):** Float between `0.0` and `10.0`.
- **`confidence` (`number`, line 161):** Float between `0.0` and `1.0`.
- **`discoveredBy` (`string`, line 163):** Identifier of the discovering agent (`'recon' | 'baas' | 'secrets' | 'auth' | 'injection' | 'supply_chain' | 'business_logic' | 'race_condition' | 'exploit' | 'fix'`).
- **`timestamp` (`string`, line 165):** ISO 8601 creation timestamp.
- **`evidence` (`VulnerabilityEvidence`, lines 98-124, 167):**
  - `request?: string` (raw HTTP request)
  - `response?: string` (raw HTTP response)
  - `file?: string` (relative source file path)
  - `line?: number` (source line number)
  - `endLine?: number`
  - `column?: number`
  - `snippet?: string` (code snippet)
  - `payload?: string` (exploit/injection string used)
  - `screenshot?: string`
  - `references?: string[]`
  - `context?: Record<string, unknown>`
  - `endpoints?: string[]`
  - `pattern?: string` (regex or rule matched)
  - `bucket?: string` (storage bucket identifier)
  - `rpcCalls?: string[]`
- **`remediation` (`Remediation`, lines 129-142, 169):**
  - `summary: string`
  - `steps: string[]`
  - `codeExample?: string`
  - `references?: string[]`
  - `effort: 'trivial' | 'low' | 'medium' | 'high'`
  - `priority: number`
- **`status` (`FindingStatus`, lines 93, 171):** `'open' | 'confirmed' | 'false_positive' | 'fixed' | 'wont_fix'`.
- **`cvcChainId?: string` (line 173):** Foreign key linking finding into a `VulnerabilityChain`.
- **`vcvfPattern?: string` (line 175):** Associated VCVF pattern identifier.
- **`tiefIndicator?: string` (line 177):** Associated TIEF inversion indicator.
- **`tags: string[]` (line 179):** Classification tags.

### (c) Severity Levels
Defined in `packages/shared/src/types/vulnerability.ts:80-88` and `packages/shared/src/constants/severities.ts:1-35`:
- `critical`: numeric score 10, color `#dc2626`, label `"Critical"`
- `high`: numeric score 8, color `#ea580c`, label `"High"`
- `medium`: numeric score 5, color `#d97706`, label `"Medium"`
- `low`: numeric score 3, color `#059669`, label `"Low"`
- `info`: numeric score 0, color `#6b7280`, label `"Info"`

### (d) Rule & Pattern IDs
- **VCVF Rule IDs (`packages/core/rules/vcvf/*.yaml`, `packages/shared/src/constants/vcvf-patterns.ts:97-458`):** `symmetric_crud_vulnerabilities`, `auth_authz_conflation`, `optimistic_trust_patterns`, `copy_paste_insecurity`, `documentation_reality_gap`, `baas_bypass_architecture`, `missing_negative_cases`, `phantom_dependencies`, `over_permissive_defaults`.
- **Secret Pattern IDs (`packages/core/rules/secrets/*.yaml`):** `secret_api_keys`, `generic_secrets`, `jwt_tokens`.
- **TIEF Pattern IDs (`packages/shared/src/types/vulnerability.ts:299-305`):** `frontend_auth_logic`, `direct_database_access`, `client_secrets`, `missing_server_validation`, `over_permissive_cors`, `insecure_defaults`.
- **SARIF Rule IDs (`packages/core/src/report/formats/sarif.ts:19`):** Composed deterministically as `${finding.category}_${finding.title.replace(/\s+/g, '_').toLowerCase()}`.

### (e) Batch Wrapping & Secondary Artifacts
Findings are wrapped as a flat list (`findings: Finding[]`) inside the top-level scan envelope, accompanied by structured secondary analyses:
- **`VulnerabilityChain[]` (`packages/shared/src/types/vulnerability.ts:236-249`):** Links related vulnerabilities into attack paths (`id`, `findings: Finding[]`, `compoundSeverity: Severity`, `compoundCvssScore: number`, `exploitPath: string`, `attackSteps: AttackStep[]`).
- **`TrustInversion[]` (`packages/shared/src/types/vulnerability.ts:282-297`):** Identifies misplaced trust boundaries (`id`, `type`, `misplacedTrust`, `expectedBoundary`, `actualBoundary`, `severity`, `findingIds: string[]`).
- **`ExploitNarrative[]` (`packages/shared/src/types/agent.ts:423-432`):** PoC narrative generated by `ExploitAgent` (`findingId`, `attackSteps`, `pocCommand`, `whyItWorks`, `trustBoundary`, `fix`, `severity`, `runnable`).
- **`FixPatch[]` (`packages/shared/src/types/agent.ts:437-447`):** Code diffs generated by `FixAgent` (`findingId`, `filePath`, `description`, `diff`, `before`, `after`, `reasoning`, `confidence`, `autoApplicable`).

### (f) Concrete JSON Example (from test fixture `packages/core/src/__tests__/report.test.ts:9-56`)
```json
{
  "scanId": "test-scan-123",
  "target": "https://example.com",
  "duration": 60000,
  "findings": [
    {
      "id": "f1",
      "title": "SQL Injection",
      "description": "SQL injection vulnerability in user input",
      "severity": "critical",
      "category": "A03_INJECTION",
      "cvssScore": 9.8,
      "confidence": 0.9,
      "discoveredBy": "injection-agent",
      "timestamp": "2026-09-21T18:00:00.000Z",
      "evidence": {
        "request": "GET /api/users?id=1' OR 1=1 --",
        "payload": "' OR 1=1 --"
      },
      "remediation": {
        "summary": "Use parameterized queries",
        "steps": [
          "Use ORM",
          "Validate input"
        ],
        "effort": "low",
        "priority": 1
      },
      "status": "open",
      "tags": [
        "injection",
        "sql"
      ]
    },
    {
      "id": "f2",
      "title": "Exposed API Key",
      "description": "API key found in client-side code",
      "severity": "high",
      "category": "A02_CRYPTOGRAPHIC_FAILURES",
      "cvssScore": 7.5,
      "confidence": 0.95,
      "discoveredBy": "secrets-agent",
      "timestamp": "2026-09-21T18:00:00.000Z",
      "evidence": {
        "file": "src/app.ts",
        "line": 42
      },
      "remediation": {
        "summary": "Move secrets to server-side",
        "steps": [
          "Remove from client code",
          "Use environment variables"
        ],
        "effort": "trivial",
        "priority": 1
      },
      "status": "open",
      "tags": [
        "secret",
        "api-key"
      ]
    }
  ],
  "chains": [],
  "trustInversions": [],
  "exploitNarratives": [],
  "fixPatches": [],
  "agentResults": {
    "recon": { "status": "completed", "findings": 0, "duration": 5000 },
    "injection": { "status": "completed", "findings": 1, "duration": 30000 },
    "secrets": { "status": "completed", "findings": 1, "duration": 1000 }
  }
}
```

---

## 4) SCANNING ENGINE INTERNALS

Guardiant uses a hybrid pipeline combining static heuristics, AST parsing, taint analysis, and LLM reasoning across 8 distinct phases (`packages/core/src/orchestrator/orchestrator.ts:40-318`).

### The Analysis Frameworks
1. **VCVF (Vibe Code Vulnerability Fingerprint, `packages/core/src/analyzers/vcvf-matcher.ts:18-245`):**
   - Heuristics specifically tuned to identify flaws characteristic of AI-assisted ("vibe-coded") code generation.
   - Defined in YAML under `packages/core/rules/vcvf/*.yaml` (e.g. `auth-authz-conflation.yaml`, `baas-bypass.yaml`, `optimistic-trust.yaml`, `copy-paste-insecurity.yaml`, `missing-negatives.yaml`, `over-permissive-defaults.yaml`) with hardcoded fallbacks in `packages/shared/src/constants/vcvf-patterns.ts:98-458`.
   - Loaded by `RuleLoader.prototype.loadVCVFRules()` (`packages/core/src/rules/rule-loader.ts:87-138`) and validated by `VCVFRuleSchema` (`rule-loader.ts:36-49`).
   - Evaluated by `VCVFMatcher.analyze()` (`vcvf-matcher.ts:51-65`). Evaluates glob file patterns, regex `code_patterns`, AST patterns, and taint patterns. Supports **negative suppressors** (`vcvf-matcher.ts:94-97`): if defensive patterns (such as `requireRole`, `isAuthorized`, `checkPermission`) are found in the same file, pattern matching is suppressed to eliminate false positives.

2. **CVC (Compound Vulnerability Chains, `packages/core/src/analyzers/cvc-analyzer.ts:9-241`):**
   - Identifies multi-step exploit paths where vulnerability $V_1$ facilitates exploitation of $V_2$.
   - `CVCAnalyzer.findChains()` (`cvc-analyzer.ts:13-41`) builds a directed graph across findings using `canChain(v1, v2)` (`cvc-analyzer.ts:67-98`).
   - Evaluates chainable category transitions (`cvc-analyzer.ts:69-79`), such as `A01_BROKEN_ACCESS_CONTROL -> A03_INJECTION` (IDOR reveals injection targets), `A05_SECURITY_MISCONFIGURATION -> A01_BROKEN_ACCESS_CONTROL`, `A02_CRYPTOGRAPHIC_FAILURES -> A07_AUTH_FAILURES`, and computes a unified `compoundSeverity` and step-by-step `attackSteps` (`cvc-analyzer.ts:121-152`).

3. **TIEF (Trust Inversion Exploit Framework, `packages/core/src/analyzers/tief-detector.ts:9-243`):**
   - Detects architecture-level trust boundary inversions where servers improperly trust client assertions or client-side SDKs.
   - Evaluates 6 core patterns (`tief-detector.ts:13-69`): `frontend_auth_logic`, `direct_database_access`, `client_secrets`, `missing_server_validation`, `over_permissive_cors`, and `insecure_defaults`.
   - Maps finding categories and VCVF indicators into explicit `misplacedTrust` vs. `expectedBoundary` vs. `actualBoundary` records (`tief-detector.ts:87-95`).

### AST & Code Traversal
- **JavaScript / TypeScript:** Parsed via `@babel/parser` (`packages/core/src/analyzers/ast-parser.ts:27-30`) with plugins `['typescript', 'jsx']`. AST traversal is handled by `@babel/traverse` (`ast-parser.ts:50-65`) to identify specific node types (`findNodesByType`) or specific method invocations on target objects (`findMethodCalls`, e.g. `supabase.from().insert()`, `ast-parser.ts:73-120`).
- **Python:** Custom line-and-regex fallback parser (`PythonParser` in `packages/core/src/analyzers/python-parser.ts:10-88`) that detects subprocess execution, shell invocations, and SQL calls. As explicitly noted in `python-parser.ts:11`, this custom regex fallback is used because native `tree-sitter` modules encountered compile failures across platforms.
- Semgrep is **not** used; all static matching is performed in-engine via Babel AST, regexes, and YAML rule configurations.

### Rule Authoring Shape
Rules are authored in YAML matching `VCVFRuleSchema` (`packages/core/src/rules/rule-loader.ts:36-49`):
```yaml
id: auth_authz_conflation
name: "Authentication/Authorization Conflation"
description: "Vibe-coded apps frequently conflate authentication with authorization."
enabled: true
confidence: 0.90
file_patterns:
  - "**/*.{ts,tsx,js,jsx}"
exclude_patterns:
  - "**/*.test.*"
  - "**/node_modules/**"
code_patterns:
  - pattern: "(?:req\\.user\\s*&&\\s*!req\\.user\\.(?:role|permissions|access))"
    description: "User object without role checking"
    weight: 0.95
    is_vulnerability: true
negative_suppressors:
  - "requireRole"
  - "checkPermission"
predicted_vulnerabilities:
  - type: privilege_escalation
    probability: 0.85
    owasp: A01_BROKEN_ACCESS_CONTROL
    reason: "Auth check without authz check allows horizontal/vertical escalation"
```

### Execution Lifecycle & Finding Synthesis
1. **Phase 1 (Recon, `orchestrator.ts:69-84`):** `ReconAgent` maps endpoints, technology stack, and BaaS backends.
2. **Phase 1.5 (Classification, `orchestrator.ts:86-93`):** `AppClassifier` (`packages/core/src/classifier/app-classifier.ts:6-93`) determines application domain (`ecommerce`, `crm`, `saas`, etc.) and determines rule suppressions (`appContext.suppressions`).
3. **Phase 1.7 (Indexing, `orchestrator.ts:94-103`):** `buildCodeIndex()` (`packages/core/src/indexer/code-index.ts:9-103`) scans directory files into an in-memory index.
4. **Phase 2 (Agent Swarm, `orchestrator.ts:105-189`):** Agents execute in parallel up to `maxConcurrency`. Each agent executes both static analysis rules and LLM reasoning via `runLLMAgent()` (`orchestrator.ts:371-459`), which feeds code context into model prompts and extracts findings adhering to strict JSON schemas.
5. **Phase 2.5 (Deterministic Validation, `orchestrator.ts:197-201`):** `FindingValidator` (`packages/core/src/validators/finding-validator.ts:19-75`) removes duplicates, evaluates evidence validity, and filters findings matching application suppression rules.
6. **Phase 2.6 (Critic Agent Reflection, `orchestrator.ts:203-207`):** `CriticAgent` (`packages/core/src/agents/critic-agent.ts:1-95`) runs an LLM reflection pass to challenge findings and discard false positives.
7. **Phases 3-5 (Synthesis, `orchestrator.ts:222-240`):** `CVCAnalyzer` finds compound chains, `VCVFMatcher` produces fingerprints, and `TIEFDetector` generates trust inversions.
8. **Phases 6-7 (Exploit & Fix, `orchestrator.ts:243-300`):** `ExploitAgent` generates attack steps and PoCs; `FixAgent` generates code diffs and patches.

---

## 5) CONFIG & INVOCATION

### Config Files
- **`config/default-agents.yaml` (`default-agents.yaml:1-101`):** Defines global scan defaults (`maxConcurrency: 3`, `requestTimeoutMs: 30000`, `scanTimeoutMs: 3600000`, `userAgent: "Guardiant Security Scanner/0.1.0"`) and per-agent configurations (`enabled`, `priority`, `timeout`, `maxRetries`, and specialized agent settings for `recon`, `baas`, `secrets`, `auth`, `injection`, `supply_chain`, `business_logic`, `race_condition`).
- **`config/vcvf-rules.yaml` (`vcvf-rules.yaml:1-106`):** Declares baseline VCVF pattern heuristics, indicators, and OWASP predictions.
- **`packages/core/rules/` (`packages/core/src/rules/rule-loader.ts:77-80`):** Granular rule files categorized under `rules/vcvf/*.yaml` and `rules/secrets/*.yaml`.

### Programmatic Invocation
An orchestrator invokes Guardiant via TypeScript:
```ts
import { createOrchestrator, registerDefaultAgents } from '@guardiant/core';
import type { ScanConfig } from '@guardiant/shared';

// Register all 10 default agents into the agent registry
registerDefaultAgents(); // packages/core/src/agents/registry.ts:133

const orchestrator = createOrchestrator(); // packages/core/src/orchestrator/orchestrator.ts:465

const config: ScanConfig = {
  target: '/path/to/repo', // Directory path, URL, or repository URL
  type: 'directory',        // 'url' | 'directory' | 'repository'
  agents: ['secrets', 'auth', 'injection', 'baas'], // Optional: specific agents or omit for all
  maxConcurrency: 4,
  timeout: 600000,
  incremental: false,
  phases: {
    recon: true,
    agentSwarm: true,
    analysis: true,
    exploit: true,
    fix: true,
  },
  llm: {
    provider: 'anthropic',  // 'anthropic' | 'openrouter' | 'gemini'
    model: 'claude-3-5-sonnet-20241022',
  },
};

const results = await orchestrator.runScan(config);
```

### CLI Invocation
```bash
guardiant scan /path/to/project \
  --type directory \
  --format json \
  --output /path/to/output.json \
  --max-concurrency 4 \
  --timeout 600000
```

### Inputs & Outputs Summary
- **Inputs:**
  - `target` (string): Target HTTP URL, local directory path, or remote repository URL (`packages/shared/src/types/scan.ts:20`).
  - `type` (`ScanType`): `'url' | 'directory' | 'repository'` (`scan.ts:13, 22`).
  - `agents` (`AgentId[]`): Optional subset of agents (`scan.ts:24`).
  - `incremental` (`boolean`) & `baseRef` (`string`): Git diff-based scope limiting (`scan.ts:31-34`).
  - `phases`: Granular toggles for `recon`, `agentSwarm`, `analysis`, `exploit`, `fix` (`scan.ts:50-57`).
- **Outputs:**
  - In-memory object containing `{ findings, agentResults, chains, vcvfFingerprints, trustInversions, reconData, exploitNarratives, fixPatches }` (`packages/core/src/orchestrator/orchestrator.ts:40-49`).
  - Serialized files: JSON, SARIF v2.1.0, Markdown, HTML.

---

## 6) BUILD / TEST STATE

### Build & Package Architecture
- Package Manager: `pnpm@9.15.0` (`package.json:52`).
- Monorepo Orchestration: Turborepo v2 (`turbo.json:1-25`).
- Compiler: TypeScript `tsc` across all workspaces (`packages/*/package.json`, `apps/*/package.json`).
- Test Framework: Vitest v2.1.8 (`vitest.config.ts`).

### Commands
- **Install:** `corepack enable && corepack prepare pnpm@9.15.0 --activate && pnpm install`
- **Build:** `pnpm build` (runs `turbo build`, invoking `tsc` per package)
- **Test:** `pnpm test` (runs `turbo test`, which invokes `vitest run` across packages)
- **Targeted Test:** `pnpm --filter @guardiant/core test`
- **Typecheck:** `pnpm typecheck` (runs `turbo typecheck`)

### Current Test Execution Status
- In the current sandboxed agent environment, `pnpm` is not installed globally (`bash: pnpm: command not found`), and `node_modules` are not pre-installed in the workspace.
- Executing `pnpm install` requires downloading dependencies from the public npm registry. Because external network access is blocked in this sandbox environment, dependencies cannot be fetched locally.
- Per the task instructions (*"if they are slow or need network, say so and don't block"*), tests are not blocked on network access. Test suites are located at `packages/core/src/__tests__/*.test.ts`, `packages/queue/src/__tests__/*.test.ts`, `packages/shared/src/__tests__/*.test.ts`, and `apps/cli/src/__tests__/e2e/cli.test.ts`.

---

## 7) INTEGRATION SEAMS

From the perspective of the Epimetheus Red orchestrator:

### What Is Already Present
- **Strongly Typed In-Memory Orchestrator:** `Orchestrator.prototype.runScan(config)` (`packages/core/src/orchestrator/orchestrator.ts:40`) is a clean, direct TypeScript entrypoint that returns typed finding records, attack chains, and trust inversions without needing CLI child processes.
- **Headless CLI with JSON and SARIF Export:** The CLI supports `-f json` (`apps/cli/src/commands/scan.ts:43-57`) and `-f sarif` (`apps/cli/src/commands/scan.ts:28-41`) writing to standard files or stdout, allowing subprocess invocation.
- **Unified Finding Schema & Zod Validators:** `Finding` and `FindingSchema` (`packages/shared/src/types/vulnerability.ts:147-230`) provide comprehensive metadata (OWASP category, CVSS score, confidence, file locations, line numbers, remediation steps, and evidence).
- **Secondary Exploitation & Remediation Data:** `ExploitNarrative` (`packages/shared/src/types/agent.ts:423-432`) and `FixPatch` (`packages/shared/src/types/agent.ts:437-447`) supply actionable PoCs and unified diffs.
- **Queue/Worker Primitives:** `packages/queue` provides BullMQ job definitions (`scan-job.ts`, `agent-job.ts`) for asynchronous worker pools backed by Redis.
- **Containerization:** A multi-stage Dockerfile exists (`Dockerfile:1-82`) using `node:20-alpine`, setting up `pnpm@9.15.0`, building all packages, and setting a non-root runtime environment.

### What Would Need to Be Built
1. **Epimetheus Red Findings Adapter:**
   - An adapter to map Guardiant's `Finding` structure into Epimetheus Red's cross-engine schema.
   - Specifically: map `category` (`OWASPCategory` enum, e.g. `A01_BROKEN_ACCESS_CONTROL`), `evidence` (`file`, `line`, `snippet`, `payload`), `cvssScore`, `confidence`, and normalize compound structures (`VulnerabilityChain` and `TrustInversion`) into Epimetheus Red's relationship graph.
2. **HTTP Service / Microservice Wrapper (Optional):**
   - Guardiant does not include an HTTP API server daemon (no FastAPI/Express routes). If Epimetheus Red invokes scanning engines via REST or gRPC rather than direct in-process imports or CLI subprocesses, a thin HTTP service wrapping `createOrchestrator().runScan()` must be deployed.
3. **Execution Runtime / Container Image:**
   - To avoid local host node/pnpm dependency discrepancies, build and run Guardiant using the existing `Dockerfile:1-82` (`docker build -t guardiant .`) so Epimetheus Red can invoke it as an isolated containerized worker.

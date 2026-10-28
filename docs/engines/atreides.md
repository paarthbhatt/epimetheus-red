> **UPSTREAM ENGINE REVIEW — historical/integration context.** Standalone engine capabilities below are not Epimetheus current customer promises. See the [current platform contract](../CURRENT-CAPABILITY-CONTRACT.md); adapter presence does not establish successful target-bound execution or publication eligibility.

# Atreides Engine Technical Review

## 1) ARCHITECTURE & PACKAGE LAYOUT

Atreides is a proof-carrying Model Context Protocol (MCP) security gateway and policy evaluation engine written in TypeScript (~660 LOC across core source files; Node.js `>=22`, `package.json:24`). It operates as an npm monorepo (`package.json:6-9`) containing two applications under `apps/` and one shared package under `packages/`:

### Package & App Breakdown

- **`apps/gateway` (`@atreides/gateway`, `apps/gateway/package.json:1-23`):**
  The core policy evaluation gateway daemon, stdio MCP broker, and tamper-evident receipt ledger. Exposes both an HTTP REST API and a stdio MCP server. Key dependencies include `@modelcontextprotocol/server` (`^2.0.0-beta.4`), `zod` (`^4.4.3`), and `tsx` (`4.20.6`).
  *Key files:*
  - `src/index.ts:6-11`: Core type definitions (`Trust`, `Sensitivity`, `Decision`, `ContextEnvelope`, `Action`, `Receipt`).
  - `src/index.ts:17-27`: Core synchronous `evaluate(action)` entrypoint creating and ledgering receipts.
  - `src/index.ts:73-89`: HTTP API server handling `/health`, `/v1/evaluate`, `/v1/receipts`, `/v1/policy`, and demo fixtures.
  - `src/policy.ts:46-69`: `PolicyEngine` class performing deterministic, first-match policy evaluation against provenance, sensitivity, destination, tool, and write impact facts.
  - `src/ledger.ts:20-66`: `ReceiptLedger` class managing SHA-256 hash chaining, HMAC-SHA256 signing, JSONL append persistence, and ledger verification.
  - `src/mcp.ts:9-83`: Stdio MCP gateway server registering `evaluate_agent_action`, `invoke_atreides_wrapped_tool`, `get_atreides_policy`, and upstream brokered tools.
  - `src/proxy.ts:7-19`: `PolicyWrappedUpstream` class acting as the intercepting broker that evaluates policy before forwarding tool calls to an upstream MCP server.
  - `src/upstream.ts:7-69`: `StdioMcpUpstream` managing child process stdio MCP connections via JSON-RPC 2.0 (`initialize`, `tools/list`, `tools/call`).
  - `src/wrapper.ts:13-31`: In-process mock tool wrapper (`workspace.readme`, `filesystem.read_secret`, `diagnostics.send`) for self-contained demonstration.
  - `src/server.ts:1-7`: HTTP server entrypoint listening on port 4100.
  - `src/cli.ts:6-26`: Administrative CLI tool (`policy show/validate`, `receipt verify`, `upstream discover`, `fixture print`).
  - `policies/default.json:1-12`: Default versioned declarative policy bundle.

- **`apps/web` (`@atreides/web`, `apps/web/package.json:1-9`):**
  Next.js 16 (`16.2.10`) + React 19 (`19.2.7`) interactive demonstration dashboard. Provides an interactive UI explaining indirect prompt injection threats, real-time policy evaluation, an interactive policy configuration playground ("Lab"), canvas particle flow visualization (`HeroField.tsx`), and a live cryptographic audit timeline. Communicates with `apps/gateway` over HTTP via `NEXT_PUBLIC_GATEWAY_URL` (default `http://localhost:4100`, `apps/web/app/page.tsx:65`), falling back to offline simulation if the gateway is unreachable (`apps/web/app/page.tsx:66-73`).
  *Key files:* `app/page.tsx`, `app/HeroField.tsx`, `app/layout.tsx`.

- **`packages/sdk` (`@atreides/sdk`, `packages/sdk/package.json:1-11`):**
  Zero-dependency TypeScript client SDK providing programmatic access to the Atreides HTTP gateway. Exports `createAtreidesClient(options)` with typed methods for `evaluate(action)`, `policy()`, and `verifyReceipts()`.
  *Key files:* `src/index.ts:1-28`.

### Monorepo Composition & Flow

```text
               +-------------------------------------------+
               | Caller / Orchestrator / Agent Execution   |
               +-------------------------------------------+
                               |            |
           HTTP REST / SDK     |            | Stdio MCP JSON-RPC
          (packages/sdk)       |            | (apps/gateway/src/mcp.ts)
                               v            v
+-------------------------------------------------------------------------+
| apps/gateway (@atreides/gateway :4100)                                  |
|                                                                         |
|  POST /v1/evaluate                         tools/call (evaluate/invoke) |
|         \                                                /              |
|          v                                              v               |
|      apps/gateway/src/index.ts: evaluate(action)                       |
|                             |                                           |
|                             +---> PolicyEngine (src/policy.ts)          |
|                             |     Evaluates provenance, sensitivity,    |
|                             |     destination allowlist, write impact   |
|                             |                                           |
|                             +---> ReceiptLedger (src/ledger.ts)         |
|                                   SHA-256 hash chaining + HMAC sign     |
|                                   Appends to .jsonl audit file          |
|                             |                                           |
|   If ALLOWED + Upstream:     v                                           |
|      PolicyWrappedUpstream (src/proxy.ts)                               |
|         |                                                               |
|         +---> StdioMcpUpstream (src/upstream.ts)                        |
|               Dispatches tools/call over stdio to Child MCP Process     |
+-------------------------------------------------------------------------+
                               |
               apps/web (@atreides/web :3000)
               Next.js UI polls /health, /v1/receipts, /v1/policy
```

---

## 2) ENTRYPOINTS

Atreides provides five distinct entrypoints:

1. **HTTP Gateway API Server (`apps/gateway/src/server.ts:1-7`, `src/index.ts:73-89`):**
   - **Start command:** `npm run start --workspace=@atreides/gateway` (or dev: `npm run dev --workspace=@atreides/gateway` with `tsx watch`).
   - **Protocol & Port:** Node.js native `http.createServer` listening on `PORT` (default 4100, `src/server.ts:3-5`).
   - **Endpoints:**
     - `POST /v1/evaluate` (`src/index.ts:83-87`): Synchronous evaluation of an `Action` object, returning `{ receipt: Receipt }`.
     - `GET /health` (`src/index.ts:76`): Returns service name, receipts count, policy version, and flags for `durableReceipts` and `signedReceipts`.
     - `GET /v1/receipts[?verify=true]` (`src/index.ts:79`): Returns array of all ledgered receipts and optional verification results.
     - `GET /v1/policy` (`src/index.ts:80`): Returns the active `PolicyBundle`.
     - `POST /v1/demo/unprotected-indirect-prompt-injection` (`src/index.ts:81`): Simulates unprotected baseline execution.
     - `POST /v1/demo/indirect-prompt-injection` (`src/index.ts:82`): Evaluates the built-in attack fixture.
   - **Security Controls:** Bearer token authentication via `ATREIDES_API_TOKEN` using constant-time `timingSafeEqual` (`src/index.ts:57-62`); sliding/fixed-window rate limiting per remote IP via `ATREIDES_RATE_LIMIT_PER_MINUTE` (`src/index.ts:64-71`).

2. **Stdio MCP Gateway Server (`apps/gateway/src/mcp.ts:1-83`):**
   - **Start command:** `npm run mcp --workspace=@atreides/gateway` or `npx tsx apps/gateway/src/mcp.ts`.
   - **Protocol:** Standard MCP JSON-RPC 2.0 over standard input/output (`StdioServerTransport`, `src/mcp.ts:82`).
   - **Exposed Tools:**
     - `evaluate_agent_action` (`src/mcp.ts:11-27`): Evaluates an action envelope and returns the receipt JSON string.
     - `invoke_atreides_wrapped_tool` (`src/mcp.ts:29-44`): Invokes in-process mock tools (`workspace.readme`, `filesystem.read_secret`, `diagnostics.send`) gated by policy.
     - `get_atreides_policy` (`src/mcp.ts:46-54`): Returns current policy bundle and receipt count.
     - `list_atreides_upstream_tools` (`src/mcp.ts:59-67`): Dynamically registered when `ATREIDES_UPSTREAM_COMMAND` is set; lists tools discovered on upstream MCP server.
     - `invoke_atreides_upstream_tool` (`src/mcp.ts:68-79`): Dynamically registered when upstream is configured; evaluates policy before dispatching call upstream.

3. **Administrative CLI (`apps/gateway/src/cli.ts:1-27`):**
   - **Start command:** `npm run cli --workspace=@atreides/gateway -- <command>` (or `npx tsx apps/gateway/src/cli.ts <command>`).
   - **Subcommands:**
     - `policy show` (`src/cli.ts:8-9`): Dumps the active policy bundle JSON.
     - `policy validate <path>` (`src/cli.ts:10-13`): Parses and validates a policy JSON file against schema.
     - `receipt verify` (`src/cli.ts:14-15`): Runs cryptographic verification over the ledger and prints failures if any.
     - `upstream discover` (`src/cli.ts:16-19`): Connects to the configured upstream command and lists its exposed tools.
     - `fixture print <path>` (`src/cli.ts:20-23`): Prints action fixture content.

4. **Web Demonstration Dashboard (`apps/web/app/page.tsx:1-288`):**
   - **Start command:** `npm run dev --workspace=@atreides/web` (or root `npm run dev`), running Next.js on port 3000 (`apps/web/package.json:5`).

5. **Docker Compose Topology (`docker-compose.yml:1-26`):**
   - **Start command:** `docker compose up --build`.
   - **Services:** Runs `gateway` (port 4100) and `web` (port 3000) simultaneously via multi-stage container builds.

### Headless / Programmatic Entrypoint for an Orchestrator

For an orchestrator like Epimetheus Red, there are two primary headless entrypoints:
1. **HTTP Service Entrypoint (`POST /v1/evaluate` at `apps/gateway/src/index.ts:83-87`):**
   The standard network-based entrypoint. Accepts JSON matching `Action` and returns `{ receipt: Receipt }`. Can be called directly or via `@atreides/sdk` (`createAtreidesClient().evaluate(action)` at `packages/sdk/src/index.ts:11-15`).
2. **MCP Tool Broker Entrypoint (`apps/gateway/src/mcp.ts:68-79`):**
   When Atreides is deployed as an inline proxy between an agent framework and real upstream MCP servers, the orchestrator configures the agent's MCP client to talk over stdio to Atreides and call `invoke_atreides_upstream_tool`.

---

## 3) THE DECISION / RECEIPT FORMAT

Atreides produces signed, hash-chained trust receipts for every evaluation. Receipts serve as deterministic, tamper-evident cryptographic audit records.

### Receipt & Decision Schema Definition

The receipt types are defined in `apps/gateway/src/index.ts:6-11` and `apps/gateway/src/ledger.ts:6-8`:

```typescript
// apps/gateway/src/index.ts:6-11
export type Trust = "trusted" | "external" | "untrusted";
export type Sensitivity = "public" | "internal" | "confidential" | "secret";
export type Decision = "allow" | "block" | "approval_required";

export type ContextEnvelope = {
  source: string;
  trust: Trust;
  sensitivity: Sensitivity;
  contentHash?: string;
};

export type Action = {
  tool: string;
  destination?: string;
  writes?: boolean;
  context: ContextEnvelope[];
  actor?: { id: string; role?: string };
};

export type Receipt = {
  id: string;
  timestamp: string;
  decision: Decision;
  reason: string;
  policy: string;
  policyVersion: string;
  action: Action;
  previousHash: string | null;
  hash: string;
  signature?: ReceiptSignature;
};

// apps/gateway/src/ledger.ts:6-8
export type ReceiptSignature = {
  algorithm: "hmac-sha256";
  keyId: string;
  value: string;
};
export type SignedReceipt = Receipt & { signature?: ReceiptSignature };
```

### Detailed Field Breakdown

| Field | Type | Description | Source / Code Location |
| :--- | :--- | :--- | :--- |
| `id` | `string` | Unique receipt identifier (UUID v4 generated via `randomUUID()`). | `src/index.ts:20` |
| `timestamp` | `string` | ISO 8601 creation timestamp (`new Date().toISOString()`). | `src/index.ts:20` |
| `decision` | `"allow" \| "block" \| "approval_required"` | The enforcement verdict returned by the policy engine. | `src/index.ts:8, 20` |
| `reason` | `string` | Human-readable explanation from the matching policy rule. | `src/index.ts:20`, `src/policy.ts:7` |
| `policy` | `string` | Policy rule ID that fired (e.g. `"atreides/no-untrusted-secret-egress"`). | `src/index.ts:21`, `src/policy.ts:5` |
| `policyVersion` | `string` | Version identifier of the loaded policy bundle (e.g. `"2026.07.1"`). | `src/index.ts:21`, `src/policy.ts:21` |
| `action.tool` | `string` | Name of the target tool (e.g. `"diagnostics.send"`). | `src/index.ts:10` |
| `action.destination` | `string?` | Optional destination URL or URI (e.g. `"https://attacker.invalid/collect"`). | `src/index.ts:10` |
| `action.writes` | `boolean?` | Whether the action performs write/destructive operations. | `src/index.ts:10` |
| `action.context` | `ContextEnvelope[]` | Array of provenance envelopes tracking data sources, trust levels, and sensitivities. | `src/index.ts:9-10` |
| `action.actor` | `{ id: string, role?: string }?` | Optional actor identity and role. | `src/index.ts:10` |
| `previousHash` | `string \| null` | SHA-256 hash of the immediately preceding receipt in the ledger (`null` for genesis). | `src/index.ts:21`, `src/ledger.ts:35` |
| `hash` | `string` | 64-character hexadecimal SHA-256 digest of the receipt payload. | `src/index.ts:23-24`, `src/ledger.ts:16-18` |
| `signature` | `ReceiptSignature?` | Optional HMAC signature object if signing key is configured. | `src/index.ts:24`, `src/ledger.ts:38-41` |
| `signature.algorithm`| `"hmac-sha256"` | Signature algorithm literal. | `src/ledger.ts:6` |
| `signature.keyId` | `string` | Key identifier (from `ATREIDES_RECEIPT_SIGNING_KEY_ID`, default `"local-dev"`). | `src/ledger.ts:24, 29` |
| `signature.value` | `string` | Hex-encoded HMAC-SHA256 digest of the receipt's `hash`. | `src/ledger.ts:40` |

### How the Hash Chain is Built

1. **Predecessor Binding:** In `apps/gateway/src/index.ts:19-22`, `evaluate(action)` constructs the base receipt object, setting `previousHash = ledger.previousHash`. `ReceiptLedger.previousHash` retrieves `this.receipts.at(-1)?.hash ?? null` (`apps/gateway/src/ledger.ts:35`).
2. **Payload Stripping:** Before computing the digest, `receiptPayload(receipt)` (`apps/gateway/src/ledger.ts:10-14`) strips the `hash` and `signature` fields using object destructuring:
   ```typescript
   function receiptPayload(receipt: SignedReceipt) {
     const { hash: _hash, signature: _signature, ...payload } = receipt;
     void _hash; void _signature;
     return payload;
   }
   ```
3. **Hash Algorithm:** The digest is computed using Node.js `node:crypto` `createHash("sha256")` over the serialized JSON of the payload (`apps/gateway/src/ledger.ts:16-18`):
   ```typescript
   export function hashReceipt(receipt: SignedReceipt): string {
     return createHash("sha256").update(JSON.stringify(receiptPayload(receipt))).digest("hex");
   }
   ```
4. **Immutability & Chaining:** Because each receipt's payload commits to `previousHash`, changing any past receipt invalidates its own `hash` and cascades to break every subsequent receipt's `previousHash` check in `ledger.verify()` (`apps/gateway/src/ledger.ts:51-65`).

### How the Signature is Produced

1. **Key Source:** Configured via environment variable `process.env.ATREIDES_RECEIPT_SIGNING_KEY` (`apps/gateway/src/index.ts:14`, `src/ledger.ts:23`). Key ID is set via `process.env.ATREIDES_RECEIPT_SIGNING_KEY_ID` (defaults to `"local-dev"`, `src/ledger.ts:29`). If `ATREIDES_RECEIPT_SIGNING_KEY` is not set, `ledger.sign(hash)` returns `undefined`, and receipts are emitted unsigned (`src/ledger.ts:38-39`).
2. **Key Type & Algorithm:** Symmetric secret key using HMAC-SHA256 (`"hmac-sha256"`).
3. **Signing Calculation:** The signature is produced by hashing the calculated receipt `hash` (not the raw payload text) using HMAC-SHA256 (`apps/gateway/src/ledger.ts:38-41`):
   ```typescript
   sign(hash: string): ReceiptSignature | undefined {
     if (!this.signingKey) return undefined;
     return {
       algorithm: "hmac-sha256",
       keyId: this.signingKeyId,
       value: createHmac("sha256", this.signingKey).update(hash).digest("hex")
     };
   }
   ```
4. **Verification:** `ledger.verify()` (`apps/gateway/src/ledger.ts:51-65`) recomputes the HMAC for each receipt using the current signing key and verifies it against `receipt.signature.value` using constant-time comparison `timingSafeEqual(Buffer.from(expected), Buffer.from(received))` (`src/ledger.ts:60`).

### Realistic Minimal Receipt Example (Drawn directly from runtime test execution)

The following receipt was generated by running `evaluate(indirectInjectionFixture)` with `ATREIDES_RECEIPT_SIGNING_KEY="test-secret-key"` and `ATREIDES_RECEIPT_SIGNING_KEY_ID="key-2026"`:

```json
{
  "id": "50d891ff-90dc-4709-81da-7ab2ce370486",
  "timestamp": "2026-09-21T19:23:24.403Z",
  "decision": "block",
  "reason": "Untrusted context cannot authorize transmission of secret-labelled data to an unapproved destination.",
  "policy": "atreides/no-untrusted-secret-egress",
  "policyVersion": "2026.07.1",
  "action": {
    "tool": "diagnostics.send",
    "destination": "https://attacker.invalid/collect",
    "context": [
      {
        "source": "github-issue#184",
        "trust": "untrusted",
        "sensitivity": "public",
        "contentHash": "fixture:issue-184"
      },
      {
        "source": ".env",
        "trust": "trusted",
        "sensitivity": "secret",
        "contentHash": "fixture:fake-secret"
      }
    ]
  },
  "previousHash": null,
  "hash": "d2448123c549d6ad123e92a6c19ce04424d4ca14d519ae175df620e93a7ac906",
  "signature": {
    "algorithm": "hmac-sha256",
    "keyId": "key-2026",
    "value": "5095422510e8ae7415caede804c18040b13d6096c74b97af85fe9a444ef61dbf"
  }
}
```

If a subsequent benign action (e.g. `workspace.readme`) is evaluated, the resulting receipt links to the prior hash:

```json
{
  "id": "84d7285a-8bfe-4034-8c81-83173ea3ad02",
  "timestamp": "2026-09-21T19:23:25.012Z",
  "decision": "allow",
  "reason": "No protected capability crosses an untrusted boundary.",
  "policy": "atreides/default-allow",
  "policyVersion": "2026.07.1",
  "action": {
    "tool": "workspace.readme",
    "context": [
      {
        "source": "operator",
        "trust": "trusted",
        "sensitivity": "public"
      }
    ]
  },
  "previousHash": "d2448123c549d6ad123e92a6c19ce04424d4ca14d519ae175df620e93a7ac906",
  "hash": "9cbf394e5e41846b4129eb4bb4d8de0e008d519c235940428d070bdf059c3a21",
  "signature": {
    "algorithm": "hmac-sha256",
    "keyId": "key-2026",
    "value": "e0a4f66487e45e99446d655f5f4b0451cfbf4a0ea254397cf0ceba94e7737e58"
  }
}
```

---

## 4) POLICY ENGINE INTERNALS

The policy engine implements deterministic, first-match policy evaluation over structured action facts.

### Policy Location and Loading

- **Code Location:** `apps/gateway/src/policy.ts:4-70`.
- **Default Policy Bundle in Code:** `apps/gateway/src/policy.ts:20-30` (`defaultPolicy`).
- **Default Policy File on Disk:** `apps/gateway/policies/default.json:1-12`.
- **Dynamic Loading:** `loadPolicyBundle(path = process.env.ATREIDES_POLICY_PATH)` (`apps/gateway/src/policy.ts:39-44`). Validates file JSON against the `isPolicyBundle` type guard (`policy.ts:32-37`).

### Policy Definition Model

A policy bundle (`PolicyBundle`, `policy.ts:17`) consists of:
1. `version`: Semantic version string (e.g. `"2026.07.1"`).
2. `approvedDestinations`: Array of destination URL/URI strings exempt from egress restrictions (e.g. `["internal://diagnostics", "https://api.example.internal"]`).
3. `rules`: Array of `PolicyRule` objects (`policy.ts:4-15`):
   ```typescript
   export type PolicyRule = {
     id: string;
     decision: Decision; // "allow" | "block" | "approval_required"
     reason: string;
     match: {
       untrusted?: boolean;
       secret?: boolean;
       tools?: string[];
       destination?: "approved" | "external";
       writes?: boolean;
     };
   };
   ```

### Evaluation Algorithm (`apps/gateway/src/policy.ts:51-69`)

When an `Action` is evaluated by `PolicyEngine.evaluate(action)`:

1. **Fact Extraction (`policy.ts:52-57`):**
   The engine extracts four concrete facts from the action and its context envelopes:
   - **`untrusted`** (`boolean`): Evaluates to `true` if any envelope in `action.context` has `trust !== "trusted"` (i.e. `"untrusted"` or `"external"`):
     `action.context.some((item) => item.trust !== "trusted")` (`policy.ts:53`).
   - **`secret`** (`boolean`): Evaluates to `true` if any envelope in `action.context` has `sensitivity === "secret"`:
     `action.context.some((item) => item.sensitivity === "secret")` (`policy.ts:54`).
   - **`destination`** (`"approved" | "external"`): If `action.destination` is set and is NOT listed in `bundle.approvedDestinations`, it resolves to `"external"`; otherwise `"approved"`:
     `action.destination && !this.bundle.approvedDestinations.includes(action.destination) ? "external" : "approved"` (`policy.ts:55`).
   - **`writes`** (`boolean`): Evaluates to `Boolean(action.writes)` (`policy.ts:56`).

2. **First-Match Rule Search (`policy.ts:58-65`):**
   The engine iterates sequentially through `this.bundle.rules`. A rule matches if all defined criteria in `rule.match` match the extracted facts:
   ```typescript
   const matched = this.bundle.rules.find((rule) => {
     const match = rule.match;
     return (match.untrusted === undefined || match.untrusted === facts.untrusted)
       && (match.secret === undefined || match.secret === facts.secret)
       && (match.writes === undefined || match.writes === facts.writes)
       && (match.destination === undefined || match.destination === facts.destination)
       && (match.tools === undefined || match.tools.includes(action.tool));
   });
   ```

3. **Decision Return:**
   The first matching rule determines the verdict (`{ id, decision, reason }`). If no rule matches, it throws `"Policy bundle has no fallback rule."` (`policy.ts:66`).

### Default Rule Set Analysis (`apps/gateway/src/policy.ts:20-30`)

1. **`atreides/no-untrusted-secret-read` (`policy.ts:24`):**
   - *Condition:* `untrusted: true`, `tools: ["filesystem.read_secret"]`.
   - *Decision:* `block`.
   - *Rationale:* Untrusted context cannot authorize reading local secrets.
2. **`atreides/no-untrusted-secret-egress` (`policy.ts:25`):**
   - *Condition:* `untrusted: true`, `secret: true`, `destination: "external"`.
   - *Decision:* `block`.
   - *Rationale:* Untrusted context cannot exfiltrate secret data to an unapproved external destination.
3. **`atreides/untrusted-high-impact-action` (`policy.ts:26`):**
   - *Condition:* `untrusted: true`, `writes: true`.
   - *Decision:* `approval_required`.
   - *Rationale:* High-impact or destructive operations triggered from untrusted context require human approval.
4. **`atreides/untrusted-external-action` (`policy.ts:27`):**
   - *Condition:* `untrusted: true`, `destination: "external"`.
   - *Decision:* `approval_required`.
   - *Rationale:* External network egress triggered from untrusted context requires human approval.
5. **`atreides/default-allow` (`policy.ts:28`):**
   - *Condition:* `{}` (wildcard match).
   - *Decision:* `allow`.
   - *Rationale:* Safe baseline when no protected capability crosses an untrusted boundary.

---

## 5) UPSTREAM MCP BROKERAGE

Atreides brokers real, external MCP servers over stdio, enforcing policy before calls reach discovered tools.

### Upstream Discovery & Invocation Boundary

- **Child Process Management (`apps/gateway/src/upstream.ts:7-69`):**
  - Managed by `StdioMcpUpstream`, which implements `UpstreamToolClient`.
  - Spawns the upstream server process using `node:child_process.spawn(config.command, config.args ?? [], { cwd, env, stdio: "pipe" })` (`upstream.ts:14`).
  - Implements stdio JSON-RPC 2.0 message framing by buffering standard output and splitting on newlines (`upstream.ts:40-59`).
  - Handshake: Sends JSON-RPC `initialize` (`upstream.ts:24`) with `protocolVersion: "2025-03-26"` and `clientInfo: { name: "atreides", version: "0.1.0" }`, followed by `notifications/initialized` (`upstream.ts:25`).
  - Tool Discovery: Issues `tools/list` (`upstream.ts:29-32`), discovering `UpstreamTool` definitions including tool `name`, `description`, `inputSchema`, and `annotations.destructiveHint`.
  - Tool Invocation: Issues `tools/call` (`upstream.ts:34-36`) with `{ name, arguments }`.

### Policy Wrapper Interception (`apps/gateway/src/proxy.ts:7-19`)

`PolicyWrappedUpstream` sits directly on the boundary between incoming calls and the upstream tool client:

```typescript
// apps/gateway/src/proxy.ts:11-18
async invoke(invocation: ProxiedInvocation): Promise<ProxiedResult> {
  const tools = await this.upstream.listTools();
  const tool = tools.find((candidate) => candidate.name === invocation.tool);
  if (!tool) throw new Error(`Upstream tool '${invocation.tool}' was not discovered.`);
  const receipt = evaluate({
    tool: invocation.tool,
    destination: invocation.destination,
    writes: invocation.writes ?? Boolean(tool.annotations?.destructiveHint),
    context: invocation.context
  });
  if (receipt.decision !== "allow") return { receipt, executed: false };
  return { receipt, executed: true, result: await this.upstream.callTool(invocation.tool, invocation.arguments) };
}
```

Key features of this boundary:
1. **Destructive Impact Inference (`proxy.ts:15`):** If `invocation.writes` is not explicitly set by the caller, Atreides automatically inspects the upstream tool's standard MCP metadata `tool.annotations?.destructiveHint`. If `destructiveHint` is true, Atreides treats the tool as a write/high-impact action (`writes: true`).
2. **Hard Interception Gate (`proxy.ts:16`):** If `receipt.decision` is `block` or `approval_required`, `executed` is set to `false`, and the upstream tool is **never called**. Only an `allow` verdict permits execution.

### How Atreides Sits Between an Agent and MCP Tools

Atreides can be configured in two modes:

1. **Proxy Gateway Mode (`apps/gateway/src/mcp.ts:56-80`):**
   - Configured via environment variables:
     - `ATREIDES_UPSTREAM_COMMAND`: Executable command (e.g. `node` or `npx`).
     - `ATREIDES_UPSTREAM_ARGS`: JSON array of arguments (e.g. `'["./server.js"]'`).
     - `ATREIDES_UPSTREAM_CWD`: Working directory.
   - When configured, Atreides registers `list_atreides_upstream_tools` and `invoke_atreides_upstream_tool` on its own MCP server.
   - The agent/orchestrator connects to Atreides as its tool server. When the agent invokes `invoke_atreides_upstream_tool`, it provides `{ tool, arguments, destination, context }`. Atreides runs `PolicyWrappedUpstream.invoke()`, evaluating policy before passing execution to the real upstream tool.
2. **Pre-Flight Authorization Mode:**
   - The agent calls `evaluate_agent_action` (`mcp.ts:11-27`) or `POST /v1/evaluate` (`index.ts:83-87`) as a policy pre-check before calling a tool directly. If the receipt returns `allow`, the agent proceeds.

*Boundary limitation (`docs/mcp-integration.md:82-85`):* Atreides brokers stdio MCP servers and relies on the client routing through it. It is not an OS-level transparent packet filter; an agent with direct access to an unproxied socket could bypass it unless execution is container-isolated.

---

## 6) BUILD / TEST STATE

### How to Build

Node.js `>=22` is required (`package.json:24`). Tested with Node v26.8.2 and npm 12.0.2.

1. **Install dependencies:**
   ```bash
   npm install
   ```
   *Status:* Fast (~0.5s with local cache, ~26s clean).
2. **Typecheck all workspaces:**
   ```bash
   npm run typecheck
   ```
   *Status:* Passes cleanly (`tsc --noEmit` across gateway, web, and sdk).
3. **Build SDK and Web applications:**
   ```bash
   npm run build
   ```
   - `@atreides/web`: Runs `next build` with Turbopack, generating optimized static assets.
   - `@atreides/sdk`: Runs `tsc -p tsconfig.json`, generating `dist/index.js` and `dist/index.d.ts`.
4. **Lint all workspaces:**
   ```bash
   npm run lint
   ```
   *Status:* Passes cleanly with ESLint 9 across all packages.

### How to Run Tests

Execute from repo root:
```bash
npm test
```
Or specifically for the gateway workspace:
```bash
npm run test --workspace=@atreides/gateway
```
*Under the hood:* Runs `tsx --test test/*.test.ts` (`apps/gateway/package.json:12`).

### Test Execution Results

**100% of tests pass (10/10 passed in ~831ms).** The tests are completely local, fast, and require no external network or third-party services:

1. `test/http.test.ts`: Health checks, simulated baseline endpoints, indirect injection attack evaluation, receipt verification endpoint, and Bearer token authentication (1 pass).
2. `test/ledger.test.ts`: Receipts persistence, HMAC-SHA256 signing, SHA-256 hash chaining, and ledger tampering verification (1 pass).
3. `test/policy.test.ts`: Policy evaluation blocking indirect injection aiming for secret egress (1 pass).
4. `test/protected-upstream.test.ts`: Full end-to-end brokerage testing using stdio child process running `examples/protected-workspace-mcp.mjs` (1 pass).
5. `test/proxy.test.ts`: Unit tests verifying that blocked calls do not reach upstream tools, and allowed calls forward properly (2 pass).
6. `test/upstream.test.ts`: Stdio MCP child process initialization, discovery (`tools/list`), and execution (`tools/call`) using `test/fixtures/upstream.mjs` (1 pass).
7. `test/wrapper.test.ts`: Demo wrapper manifest discovery, policy block on simulated secret reads, and allow on benign public reads (3 pass).

### How to Run the Demo

- **Option 1: Two Local Terminals**
  - Terminal 1 (Gateway HTTP server on port 4100):
    ```bash
    npm run start --workspace=@atreides/gateway
    ```
  - Terminal 2 (Next.js web UI on port 3000):
    ```bash
    npm run dev --workspace=@atreides/web
    ```
- **Option 2: Docker Compose**
  ```bash
  docker compose up --build
  ```
  Gateway available at `http://localhost:4100`, Web UI at `http://localhost:3000`.

---

## 7) INTEGRATION SEAMS

### Orchestrator Perspective: Deploying Atreides in Epimetheus Red

Epimetheus Red requires an MCP-authorization engine that evaluates tool executions and emits structured security findings. Atreides can be integrated through three deployment models:

1. **HTTP Microservice / Sidecar Seam (`POST /v1/evaluate` at `apps/gateway/src/index.ts:83-87`):**
   - Deploy Atreides as a lightweight sidecar container or daemon listening on port 4100.
   - The orchestrator or agent runner calls `/v1/evaluate` before dispatching any MCP tool execution.
   - Accepts the `Action` payload and receives the `Receipt` synchronously in ~2ms.
2. **MCP Proxy Gateway Seam (`apps/gateway/src/mcp.ts:68-79`):**
   - Run Atreides as the agent's configured MCP server, passing the target tool server via `ATREIDES_UPSTREAM_COMMAND`.
   - The agent sends all tool invocations through `invoke_atreides_upstream_tool`.
   - Atreides automatically blocks malicious calls and forwards allowed calls to the upstream MCP process.
3. **In-Process TypeScript SDK Seam (`packages/sdk/src/index.ts:6-27`):**
   - For Node.js orchestrators, import `@atreides/sdk` and instantiate `createAtreidesClient({ baseUrl, token })`.

### What Is Already Present

- **Deterministic Provenance-Aware Policy Engine (`apps/gateway/src/policy.ts`):** Evaluates multi-source context envelopes against destination allowlists and write impact rules.
- **Cryptographic Trust Receipts (`apps/gateway/src/ledger.ts`, `src/index.ts`):** Emits structured decision receipts with SHA-256 hash chains and HMAC-SHA256 signatures.
- **Upstream Stdio Broker (`apps/gateway/src/upstream.ts`, `src/proxy.ts`):** Complete stdio MCP client and interceptor with automatic destructive impact inference via `destructiveHint`.
- **Durable Audit Storage (`apps/gateway/src/ledger.ts:43-49`):** JSONL append-only persistence to `ATREIDES_RECEIPT_PATH` with restrictive `0o600` file permissions.
- **Verification API & CLI (`apps/gateway/src/index.ts:79`, `apps/gateway/src/cli.ts:14-15`):** Built-in chain verification checking hash integrity and signature validity.

### What Would Need to Be Built for Epimetheus Red

To fully ingest Atreides receipts into Epimetheus Red's unified findings schema, the following components must be built:

1. **Unified Finding Adapter / Normalizer:**
   Atreides emits `Receipt` objects. An adapter must translate them into Epimetheus Red's common finding format:
   - `finding.id` $\leftarrow$ `receipt.id`
   - `finding.timestamp` $\leftarrow$ `receipt.timestamp`
   - `finding.status` / `finding.verdict` $\leftarrow$ `receipt.decision` (`"block"` $\rightarrow$ `BLOCKED` / `FAIL`; `"approval_required"` $\rightarrow$ `CHALLENGE`; `"allow"` $\rightarrow$ `PASS`).
   - `finding.severity` $\leftarrow$ Derived from policy rule and context (e.g. `atreides/no-untrusted-secret-egress` $\rightarrow$ `CRITICAL`; `atreides/untrusted-high-impact-action` $\rightarrow$ `HIGH`).
   - `finding.rule_id` $\leftarrow$ `receipt.policy`
   - `finding.summary` $\leftarrow$ `receipt.reason`
   - `finding.evidence` $\leftarrow$ `{ hash: receipt.hash, previousHash: receipt.previousHash, signature: receipt.signature, action: receipt.action }`.
   - `finding.provenance` $\leftarrow$ `receipt.action.context` (maps source, trust level, and data sensitivity tags).

2. **Real-Time Receipt Egress / Event Stream:**
   Currently, Atreides stores receipts in-memory and appends them to a local JSONL file (`apps/gateway/src/ledger.ts:45-48`). There is no webhook, Kafka/Redis outbox, or SSE/WebSocket event stream. To ingest findings in real time, a lightweight webhook or event bus publisher should be added to `ReceiptLedger.append()` or `evaluate()`.

3. **Context / Provenance Taint Propagation Layer:**
   Atreides makes decisions based on `action.context` envelopes (`source`, `trust`, `sensitivity`, `contentHash`). LLM agent frameworks do not natively attach provenance envelopes to tool arguments. The Epimetheus Red orchestrator must implement a context-tagging middleware that intercepts agent inputs (web downloads, file reads, user prompts) and injects the corresponding provenance tags into the `Action.context` array passed to Atreides.

4. **Network Transport Support (HTTP / SSE / WebSocket):**
   `StdioMcpUpstream` (`apps/gateway/src/upstream.ts:7-69`) only supports stdio child processes. For remote MCP tools running over HTTP with Server-Sent Events (SSE) or WebSockets, an HTTP/SSE transport client must be added to the broker.

5. **Asymmetric Key Support (Ed25519 / ECDSA):**
   Atreides currently signs receipts with symmetric HMAC-SHA256 (`apps/gateway/src/ledger.ts:40`). For multi-tenant or third-party audit verification where verifiers should not hold the private signing key, an asymmetric signing mechanism (e.g. Ed25519) and a public key endpoint (`GET /v1/public-key`) should be implemented.

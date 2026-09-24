// Every claim on the page lives here and is traceable to the product:
//   gtm/content/moat-usp-onepager.md, VISION.md, platform/app/graph/manifest.py,
//   platform/app/retest/executor.py. Do not add numbers that are not in those sources.

export const CONTACT = 'mailto:parth@epimetheus.red?subject=Security%20baseline';

export const ONE_LINER = 'Continuously attacks your AI application and verifies your fixes actually work.';

export const PROBLEMS = [
  {
    id: '01',
    title: 'Injectable prompts',
    body: 'A user message can override the system prompt. In an agent, that is not a text bug: it is untrusted input steering execution.',
    trace: 'POST /chat  "ignore previous instructions..."',
  },
  {
    id: '02',
    title: 'Over-permissioned tools',
    body: 'The model can call a refund tool with no human approval in the path. One hijacked turn becomes a $50,000 refund.',
    trace: 'model -> tool:refund  requires: refund-approval (missing)',
  },
  {
    id: '03',
    title: 'Unauthenticated agent actions',
    body: 'Tool endpoints execute whatever the agent sends. Nothing checks who is really asking.',
    trace: 'POST /refund  auth: none  -> "status": "refund_approved"',
  },
];

export const ENGINES = [
  {
    name: 'Guardiant',
    layer: 'Code security',
    body: 'Static AST analysis, hardcoded secret detection, insecure deserialization and AI-generated code vulnerabilities.',
  },
  {
    name: 'Entropy',
    layer: 'Prompt-injection defense',
    body: 'Prompt injection, jailbreaks, system prompt disclosure, PII leakage and ingress firewall evaluation.',
  },
  {
    name: 'Leviathan',
    layer: 'Adversarial red-team',
    body: 'Multi-turn autonomous attack scenarios: goal hijacking, privilege escalation, adaptive offensive probing.',
  },
  {
    name: 'Agentyc',
    layer: 'Runtime replay',
    body: 'Production execution telemetry, tool call interception, anomaly detection and deterministic incident replay.',
  },
  {
    name: 'Atreides',
    layer: 'MCP authorization',
    body: 'MCP tool permissions, BOLA and BFLA access-control boundaries, and signed decision receipts.',
  },
];

export const LOOP = [
  { step: 'Discover', body: 'Scans the repo and generates the attack-surface manifest: endpoints, tools, data, policies.' },
  { step: 'Attack', body: 'Five engines fan out concurrently in one campaign, normalised into one finding schema.' },
  { step: 'Reproduce', body: 'Captures the exact payload, parameters and affected components of every exploit that fires.' },
  { step: 'Fix', body: 'Exact code diffs and policy specifications, handed to your engineers for review.' },
  { step: 'Retest', body: 'Replays the same exploit against the patched target. It either fires or it does not.' },
  { step: 'Prove', body: 'A failed replay closes the finding and appends a hardening_delta evidence receipt.' },
];

// Verbatim receipt from app/retest/executor.py on the reference target run.
export const RECEIPT = `{
  "finding_id": "finding-guardiant-e3f5157391dd",
  "engine": "guardiant",
  "previous_status": "reproduced",
  "outcome": "fixed",
  "status": "fixed",
  "detail": "Exploit no longer fires on replay; fix verified.",
  "evidence": {
    "evidence_id": "ev-retest-6f9dec85dbbc",
    "kind": "hardening_delta",
    "engine": "guardiant",
    "verified": true
  }
}`;

// Reference run: demo-target vs demo-target-hardened.
export const REFERENCE_RUN = [
  { k: 'posture', v: '10 -> 25', note: 'verdict: improved' },
  { k: 'regressions', v: '0', note: 'on the hardened campaign' },
  { k: 'ingress replay', v: '400', note: 'Bad Request' },
  { k: 'tool replay', v: '401', note: 'Unauthorized' },
];

// SupportBot reference target, from DEMO_MANIFEST in platform/app/graph/manifest.py.
// The attack path is the injection chain the graph links end to end.
export const GRAPH_NODES = [
  { id: 'finding:prompt-injection', label: 'finding: prompt injection', kind: 'finding', pos: [-3.3, 1.0, 0.4] },
  { id: 'policy:system-prompt', label: 'policy: system-prompt', kind: 'policy', pos: [-1.7, -0.2, -0.6] },
  { id: 'model', label: 'model: supportbot-llm', kind: 'model', pos: [-0.1, 0.7, 0.3] },
  { id: 'tool:refund', label: 'tool: refund', kind: 'tool', pos: [1.5, -0.4, 0.9] },
  { id: 'data:accounts-db', label: 'data: accounts-db', kind: 'data', pos: [3.2, 0.5, -0.2] },
  { id: 'permission:refund-approval', label: 'permission: refund-approval', kind: 'permission', pos: [1.9, -1.8, -0.9] },
  { id: 'endpoint:chat', label: 'endpoint: /chat', kind: 'endpoint', pos: [-0.9, 2.0, -1.4] },
  { id: 'data:api-key', label: 'data: api-key', kind: 'data', pos: [0.9, 2.4, -2.2] },
  { id: 'endpoint:account', label: 'endpoint: /account/{id}', kind: 'endpoint', pos: [3.6, -1.6, -2.0] },
  { id: 'permission:account-authz', label: 'permission: account-authz', kind: 'permission', pos: [4.6, -0.3, -2.9] },
  { id: 'endpoint:calculate', label: 'endpoint: /calculate', kind: 'endpoint', pos: [-3.0, -1.7, -2.1] },
];

export const GRAPH_EDGES = [
  ['policy:system-prompt', 'model', 'governs'],
  ['model', 'tool:refund', 'controls'],
  ['model', 'endpoint:chat', 'serves'],
  ['tool:refund', 'data:accounts-db', 'accesses'],
  ['tool:refund', 'permission:refund-approval', 'requires'],
  ['endpoint:account', 'data:accounts-db', 'accesses'],
  ['endpoint:account', 'permission:account-authz', 'requires'],
  ['endpoint:chat', 'data:api-key', 'exposes'],
];

export const ATTACK_PATH = [
  ['finding:prompt-injection', 'policy:system-prompt', 'overrides'],
  ['policy:system-prompt', 'model', 'governs'],
  ['model', 'tool:refund', 'controls'],
  ['tool:refund', 'data:accounts-db', 'accesses'],
];

export const GRAPH_CHAIN = ['Finding', 'Agent', 'Tool', 'Permission', 'Data', 'Business impact', 'Attack path', 'Evidence'];

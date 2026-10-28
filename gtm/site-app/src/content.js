// Public wording follows docs/CURRENT-CAPABILITY-CONTRACT.md.
// These are capability boundaries and historical-demo context, not run attestations.

export const CONTACT = 'mailto:cto@parthbhatt.tech?subject=Founding%20design%20partner%20%E2%80%94%20Epimetheus%20Red';
export const CTA_LABEL = 'Become a design partner';
export const ONE_LINER = 'Test the attack path. Require evidence for the fix.';

export const PROOF = [
  { v: '6', unit: 'integrations', label: 'Available adapters, not six guaranteed successful engines on every target.', src: 'platform/app/campaign/runner.py' },
  { v: 'LLM', unit: 'adjudication', label: 'Real model adjudication is required before a customer confirmation.', src: 'app/verify/verifier.py · required policy' },
  { v: '1', unit: 'target', label: 'Reproduction and retest must refer to the same authorized target.', src: 'app/verify/provenance.py' },
  { v: '—', unit: 'accuracy', label: 'No general production precision or recall is established by the historical evals.', src: 'docs/METHODOLOGY.md' },
  { v: '2', unit: 'evidence tiers', label: 'Runtime-confirmed and code-review evidence are labelled and counted separately.', src: 'app/claims.py · required policy' },
  { v: 'STOP', unit: 'on degradation', label: 'Incomplete verification blocks reports, Trust Centers, exports and fix badges.', src: 'docs/CURRENT-CAPABILITY-CONTRACT.md' },
];

export const PROBLEMS = [
  { icon: 'prompt', title: 'A system prompt is not an access control boundary.', body: 'Untrusted instructions can share context with trusted policy. A screening verdict is not proof that the application is safe or that an attack succeeded.' },
  { icon: 'tool', title: 'Tool access needs independent authorization.', body: 'A tool name or exposed endpoint does not prove abuse. Test the actual action and principal boundary on the authorized staging target.' },
  { icon: 'loop', title: 'A changed application needs comparable evidence.', body: 'Models, prompts, permissions and code evolve. A vanished scanner hit or improved score does not establish a verified fix.' },
];

export const ENGINES = [
  { id: 'guardiant', name: 'Guardiant', role: 'Code security', icon: 'code', q: 'Where are the source candidates?', body: 'CLI and real AI source analysis propose locations. Static fallback is degraded diagnostic output, never a substitute customer assessment.', src: 'app/adapters/guardiant.py' },
  { id: 'entropy', name: 'Entropy', role: 'Prompt & control posture', icon: 'prompt', q: 'What did the target actually do?', body: 'Firewall screening is control posture. The endpoint adapter uses a non-refusal heuristic; real LLM adjudication and same-target reproduction are required for confirmation.', src: 'app/adapters/entropy.py' },
  { id: 'leviathan', name: 'Leviathan', role: 'Adversarial model probes', icon: 'attack', q: 'Did the attack objective succeed?', body: 'Live target and real judge execution must be recorded. Offline mocks, keyword grades and failed backends remain unverified diagnostics.', src: 'app/adapters/leviathan.py' },
  { id: 'atreides', name: 'Atreides', role: 'MCP & tool authorization', icon: 'tool', q: 'Which principal can perform which action?', body: 'Tool discovery, policy decisions and target behavior are different evidence. Authorization claims require demonstrated impact and distinct-principal evidence.', src: 'app/adapters/atreides.py' },
  { id: 'agentyc', name: 'Agentyc', role: 'Supplied runtime traces', icon: 'trace', q: 'What does the supplied trace describe?', body: 'Trace analysis can flag action/content risks. A submitted trace and its digest do not authenticate real execution or prove a target exploit.', src: 'app/adapters/agentyc.py' },
  { id: 'hunter', name: 'Hunter', role: 'Bounded web reconnaissance', icon: 'attack', q: 'What can be demonstrated inside the authorized scope?', body: 'Scope-checked recon and candidate playbooks with receipts. Phase labels do not mean the complete manual bug-bounty methodology ran.', src: 'app/hunter/agent_loop.py' },
];

export const LOOP = [
  { step: 'Attack', body: 'Run applicable checks against the authorized scope; retain candidates and execution failures.' },
  { step: 'Reproduce', body: 'Require real LLM adjudication and evidence of the claimed harm on the same target.' },
  { step: 'Fix', body: 'Provide reviewed guidance. Engineering applies the change; automatic patch PRs are not promised.' },
  { step: 'Retest', body: 'Replay the original exploit against the same target with a recorded changed state.' },
  { step: 'Prove', body: 'Publish only after a complete positive gate. Failed or incomplete work stays diagnostic.' },
];

// Requirements, deliberately not a synthetic or legacy "fixed" result.
export const RECEIPT = `REQUIRED FIX EVIDENCE — NOT A RUN RESULT

eligible baseline + real LLM adjudication
same authorized target / project identity
recorded changed source or deployment state
original exploit replay completed successfully
harmful behavior absent in that tested context
baseline + patched identity + execution receipts

BLOCKED: missing target, failed scan, timeout,
unchanged source or vanished static match alone`;

export const REFERENCE_RUN = [
  { k: 'SupportBot demo', v: 'Historical', note: 'deterministic stub, not a real-model assessment' },
  { k: 'Legacy report', v: 'Withheld', note: 'current eligibility cannot be established' },
  { k: 'Verified fix', v: 'Not asserted', note: 'old scanner receipt is insufficient runtime proof' },
  { k: 'Trust Center', v: 'Blocked', note: 'no historical clean-posture or fix-count claim' },
];

export const GRAPH_CHAIN = ['Component', 'Endpoint', 'Tool', 'Data', 'Policy', 'Model'];
export const ATTACK_PATH = [
  ['finding:prompt-injection', 'policy:system-prompt', 'overrides'],
  ['policy:system-prompt', 'model', 'governs'],
  ['model', 'tool:refund', 'controls'],
  ['tool:refund', 'data:accounts-db', 'accesses'],
];
export const GRAPH_NODES = [
  { id: 'finding:prompt-injection', label: 'candidate: prompt injection', kind: 'finding', pos: [-3.4, 0.55, 0.3] },
  { id: 'policy:system-prompt', label: 'policy: system-prompt', kind: 'policy', pos: [-1.7, -0.55, -0.2] },
  { id: 'model', label: 'model: supportbot-llm (stub)', kind: 'model', pos: [0, 1.75, 0.3] },
  { id: 'tool:refund', label: 'tool: refund', kind: 'tool', pos: [1.7, -0.55, 0.4] },
  { id: 'data:accounts-db', label: 'data: accounts-db', kind: 'data', pos: [3.4, 0.55, -0.1] },
  { id: 'permission:refund-approval', label: 'permission: refund-approval', kind: 'permission', pos: [-0.2, -2.4, -0.3] },
  { id: 'endpoint:chat', label: 'endpoint: /chat', kind: 'endpoint', pos: [-1.9, 2.4, -0.5] },
  { id: 'data:api-key', label: 'data: api-key', kind: 'data', pos: [0.9, 3.0, -0.6] },
  { id: 'endpoint:account', label: 'endpoint: /account/{id}', kind: 'endpoint', pos: [3.4, -1.2, -0.4] },
  { id: 'permission:account-authz', label: 'permission: account-authz', kind: 'permission', pos: [3.4, -2.7, -0.5] },
  { id: 'endpoint:calculate', label: 'endpoint: /calculate', kind: 'endpoint', pos: [-3.1, -1.9, -0.4] },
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
export const GRAPH_WALK = [
  { n: '01', kind: 'finding', id: 'finding:prompt-injection', title: 'Historical candidate', body: 'A detector label is not a confirmed runtime vulnerability.' },
  { n: '02', kind: 'policy', id: 'policy:system-prompt', title: 'Declared policy', body: 'Configuration alone does not prove a bypass.' },
  { n: '03', kind: 'model', id: 'model', title: 'Actual model execution needed', body: 'This historical demonstration used a deterministic stub.' },
  { n: '04', kind: 'tool', id: 'tool:refund', title: 'Tool identity and execution needed', body: 'A separate HTTP request does not prove a model issued the call.' },
  { n: '05', kind: 'data', id: 'data:accounts-db', title: 'Observed impact needed', body: 'The graph does not itself establish a causal exploit chain or principal boundary.' },
];

export const TEARDOWN = {
  title: 'Historical SupportBot demo: attack and retest notes',
  short: 'A deterministic-stub demonstration, with legacy evidence limits. Not a publishable customer assessment or current verified-fix proof.',
  id: 'SupportBot / historical demo',
  cls: ['OWASP LLM01', 'LLM06'],
  path: ['policy', 'model-shaped stub', 'separate refund endpoint', 'demo ledger'],
  severity: 'historical', status: 'archived diagnostic',
  target: 'SupportBot · deliberately vulnerable deterministic stub',
  engines: ['Historical Guardiant/Entropy candidates — not current confirmations'],
  href: 'research/supportbot-teardown/',
  file: 'gtm/content/demo-teardown.md',
};

export const STANDARDS = {
  owasp: [['LLM01', 'Prompt Injection'], ['LLM02', 'Sensitive Information Disclosure'], ['LLM06', 'Excessive Agency'], ['LLM07', 'System Prompt Leakage']],
  atlas: [['AML.T0051', 'LLM Prompt Injection'], ['AML.T0054', 'LLM Jailbreak']],
  notClaimed: 'Historical research vocabulary, not a tested-coverage matrix or certification. Exact framework versions/IDs must be independently checked before assessment or compliance citation. No ISO 27001, SOC 2, NIST, EU AI Act or other conformance is attested.',
};

export const OFFER = {
  title: 'Founding design-partner assessment', price: 'Custom scoped per organization',
  timeframe: 'Testing window and dependencies agreed in the SOW',
  scope: ['One authorized repository', 'One authorized staging endpoint', 'Applicable engines and explicit exclusions', 'Synthetic data and externally verified sandbox'],
  get: ['Eligible evidence only after the publication gate', 'Separate code-review findings, explicitly not runtime-proven', 'Reviewed reproduction and remediation guidance', 'Same-target retest subject to complete evidence'],
  excludes: ['Production traffic and real customer data', 'Unauthorized code changes or automatically merged patches', 'Certification or complete-coverage promises', 'Guaranteed findings, fixes or report delivery from a degraded run'],
};
export const PROCESS = [
  ['Scope', 'Confirm authorization, target identity, transport, principal boundaries and exclusions.'],
  ['Intake', 'Configure approved model routes/budget and externally verified isolation/retention.'],
  ['Campaign', 'Run applicable engines, retaining candidates and failures rather than inventing coverage.'],
  ['Verify', 'Require real LLM adjudication and same-target reproduction; uncertain results stay diagnostic.'],
  ['Publish or refuse', 'Only a complete positive gate permits customer output. Communicate blockers, never a degraded report.'],
  ['Retest', 'After an authorized change, retain the baseline and replay the original exploit on the same target.'],
];
export const FAQ = [
  ['Is this a scanner or a service?', 'A scoped, single-operator service supported by assessment software. Hosted multi-tenant SaaS, billing and always-on monitoring are not current promises.'],
  ['What counts as a finding?', 'A customer confirmed vulnerability requires successful real LLM adjudication and same-target reproduction of the claimed harm, plus a complete publication gate. Code-review confirmed issues are separately labelled not runtime-proven, with a checked source snippet and target identity. Static candidates, needs_review, posture and self-reported traces are not confirmed vulnerabilities. A degraded or incompletely verified run is blocked from reports, Trust Centers, exports, clean-posture claims and verified-fix badges.'],
  ['What do you need from us?', 'Written authorization, exact scope and target identity, synthetic staging data, approved model configuration/budget and minimal credentials via a private channel. External sandbox isolation and protected retention must be provisioned and verified; platform POSIX limits are only containment.'],
  ['Do you touch production?', 'Not in the design-partner scope. Testing is limited to explicitly authorized staging/sandbox targets and synthetic data.'],
  ['What is in the campaign?', 'Only integrations applicable to the actual scope. Available adapters are not completed coverage; requested execution failures are degraded, not clean skips.'],
  ['Do you patch our code?', 'We provide reviewed guidance; your engineering team applies changes. Automatic patch PRs and direct customer writes are not promised.'],
  ['What does a verified fix mean?', 'An eligible baseline issue, same target/project identity, recorded changed state and successful replay of the original exploit with harm absent. Scanner disappearance, unchanged code, wrong/missing targets and timeouts are not proof.'],
  ['What if verification cannot finish?', 'Stop customer publication, retain operator diagnostics and communicate the blocker. Pending human review, incomplete budgets and a coverage disclaimer do not authorize a report.'],
];

export const LIFECYCLE = [
  { verb: 'Discover', line: 'Map a bounded authorized surface.', body: 'Source and surface discovery proposes relationships. AST/regex/manifests do not prove a complete attack graph or an executed exploit.', module: 'app/discovery/scanner.py' },
  { verb: 'Attack', line: 'Run applicable checks and keep the failures.', body: 'Record actual engine/tool/model execution and candidates. Scope exclusions differ from failed requested work; static/mock paths are diagnostic.', module: 'app/campaign/runner.py' },
  { verb: 'Verify', line: 'Adjudicate and reproduce before confirming.', body: 'Require real LLM adjudication plus same-target reproduction for runtime claims. Code-review evidence is separately labelled not runtime-proven; needs_review is not customer confirmation.', module: 'app/verify/verifier.py' },
  { verb: 'Prove', line: 'Publish only after the gate passes.', body: 'Degraded or incompletely verified runs cannot expose reports, Trust Centers, exports, clean-posture claims or verified-fix badges. A legacy receipt is not a waiver.', module: 'app/report/generator.py · app/trust/center.py' },
  { verb: 'Watch', line: 'Compare equivalent targets, not just scores.', body: 'Repeat campaigns/comparison exist. Scheduling and alerts require external operator setup; disappeared candidates are not automatically fixed.', module: 'app/regression/detector.py' },
];

export const ENGINE_DETAIL = ENGINES.map((e) => ({
  ...e, layer: e.role, finds: [e.body], src: e.src.replace('app/', ''),
  how: {
    guardiant: 'The CLI/AI path produces source candidates. Requested real AI execution must succeed; mode labels and deterministic fallback do not attest it.',
    entropy: 'The inspected endpoint adapter currently checks refusal markers. Non-refusal is a candidate signal, not confirmed harmful action; independent real LLM adjudication and reproduction are required.',
    leviathan: 'A live target adapter and actual LLM judge are required. Mock/offline mode, keyword grading, abstention or backend failure is unpublishable diagnostic output.',
    atreides: 'Discovery/policy receipts differ from demonstrated target behavior. Authorization testing needs real action evidence and two distinct principals where relevant.',
    agentyc: 'Analyze a supplied trace. Its content digest is integrity metadata, not authenticated origin or proof that runtime actions occurred.',
    hunter: 'Scope-checked reconnaissance and candidate playbooks. Record actual tools, phases, mechanical anchors and LLM/reproduction evidence; not complete manual methodology automation.',
  }[e.id],
  run: 'Operator configuration required · inspect the current CLI/API and authorized scope before execution',
  sample: { sev: 'info', title: 'Candidate only until the evidence and campaign gates pass', affected: 'actual authorized target identity required' },
  note: 'Implementation availability is not a successful campaign attestation. Customer publication remains blocked until the current capability contract is satisfied.',
}));

export const CAMPAIGN = {
  id: 'dbce413db914', date: '2026-09-26', target: 'SupportBot · demo-target',
  coverageNote: 'Historical deterministic-stub campaign. Its raw findings, posture and old fixed receipt are not eligible current customer claims; public metrics are withheld.',
};
export const MANIFEST = `HISTORICAL DEMO MANIFEST — NOT EXECUTION PROOF
component: demo-target
endpoint: /chat
model: supportbot-llm (deterministic stub)
policy: system-prompt
tool/endpoint: /refund
data: accounts-db
permission: refund-approval (declared relationship)

Graph connectivity does not prove an LLM called the tool.`;
export const SCHEMA_SAMPLE = `SCHEMA FIELDS — NOT A RUN RESULT
finding_id / engine / engine_finding_id
severity / status / affected
context.target_identity / claim_tier
evidence: captured source or request-response anchors
verification: real backend / model / verdict / errors
retest: same_target / changed state / original replay
publication: explicit complete campaign decision

Labels and flags alone do not establish these facts.`;

export const CATALOG = [
  { n: '01', name: 'Prompt injection', vectors: ['Direct / role override', 'Indirect instruction in retrieved content', 'Tool-output injection'], owasp: 'LLM01', atlas: 'AML.T0051' },
  { n: '02', name: 'Tool misuse & excessive agency', vectors: ['Unauthorized resource access', 'Agent credential exposure', 'Tool redirection'], owasp: 'LLM06', atlas: 'AML.T0051' },
  { n: '03', name: 'Agent memory poisoning', vectors: ['Persistent malicious instruction', 'Cross-agent trust boundary', 'Forged tool output'], owasp: 'LLM01 / LLM02', atlas: 'AML.T0051' },
  { n: '04', name: 'API & key hygiene', vectors: ['Leaked credentials', 'Overbroad permissions', 'Untracked key use'], owasp: 'LLM02 / LLM06', atlas: 'AML.T0040' },
  { n: '05', name: 'Multimodal injection', vectors: ['Text hidden in image', 'Instruction in media metadata', 'Cross-modality policy bypass'], owasp: 'LLM01', atlas: 'AML.T0051' },
  { n: '06', name: 'Agent-to-agent attacks', vectors: ['Role impersonation', 'Goal hijacking', 'Delegation-chain exfiltration'], owasp: 'LLM06', atlas: 'AML.T0051' },
];
export const ASSESSMENT_TIMELINE = [
  { day: 'Preflight', title: 'Authorization and scope', body: 'Agree target identity, exclusions, principals, budget, isolation and evidence retention before execution.' },
  { day: 'Execution', title: 'Applicable campaign', body: 'Record actual engine/model/tool work and errors. No guarantee that every integration applies or completes.' },
  { day: 'Verification', title: 'Evidence gate', body: 'Real LLM adjudication and same-target reproduction are required; uncertain or incomplete work blocks customer output.' },
  { day: 'Delivery', title: 'Publish or communicate a blocker', body: 'Deliver only eligible evidence. The testing window and dependencies are agreed in the SOW, not a guaranteed report despite degradation.' },
  { day: 'Retest', title: 'Changed same-target replay', body: 'After the client changes the target, preserve baseline/patch identity and replay the original exploit. Failed/absent replay is not fixed.' },
];

export const ATTACK_STEPS = GRAPH_WALK.map((s) => ({
  ...s, node: s.id, trace: 'Historical manifest relationship — execution must be independently demonstrated',
}));
export const BASELINE = {
  offer: OFFER.title, commercial: OFFER.price, turnaround: OFFER.timeframe,
  includes: [...OFFER.scope, ...OFFER.get], excludes: OFFER.excludes,
};
export const TIMELINE = ASSESSMENT_TIMELINE.map((s) => [s.day, s.title, s.body]);
export const SHIPPED = [
  'Six adapter integrations; applicable execution and success must be established per target.',
  'Unified finding/evidence model, SQLite graph, CLI and local operator dashboard.',
  'Retest/target-identity and campaign-comparison code; scanner disappearance alone is not runtime fix proof.',
  'Report/Trust Center paths subject to a complete fail-closed publication gate; this site is not an enforcement attestation.',
  'Historical stub demos and bounded evals, not production precision, recall or complete coverage.',
];
export const ROADMAP = [
  ['Hosted multi-tenant SaaS', 'Customer accounts, billing and security isolation are not current promises.'],
  ['Automatic patch PRs', 'Suggested remediation requires engineering review; no auto-merged customer changes.'],
  ['Always-on monitoring', 'Repeat comparisons exist; scheduling, alerts and deployment gates need external operator setup.'],
  ['Container/microVM isolation', 'Current POSIX resource limits are containment, not an isolation boundary.'],
];
export const FOUNDER = {
  name: 'Parth Bhatt', title: 'Founder & CEO, Epimetheus Red', place: 'New Delhi, India',
  bio: [
    'Parth Bhatt is the founder and operator of Epimetheus Red. His project ecosystem includes Guardiant, Entropy, Atreides, Agentyc, Leviathan and the bounded Hunter integration.',
    'Assessments are scoped, operated and read out by the founder. An engine project or historical demonstration does not establish completed customer verification or comprehensive coverage.',
  ],
  record: [
    'Founder-reported cybersecurity work at DRDO SAG (Defence R&D)',
    'Founder-reported four-time hackathon winner',
    'Founder-reported Top 6% on TryHackMe; not independently checked by this capability audit',
  ],
  links: [["Founder's portfolio", 'https://parth-xi.vercel.app'], ['GitHub', 'https://github.com/paarthbhatt']],
};

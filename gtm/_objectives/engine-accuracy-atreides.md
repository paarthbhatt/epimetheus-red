> **HISTORICAL / SUPERSEDED — not current product promises or approved outreach.** Preserve the dated plan, measurements and narrative below as context, not a successful current campaign attestation. Raw benchmark/evidence artifacts remain unchanged. The [current capability/publication contract](../../docs/CURRENT-CAPABILITY-CONTRACT.md) overrides old engine-count, automatic-patch, complete-coverage, signed-proof, SaaS, isolation, retention and delivery claims. Degraded or incompletely verified runs cannot expose reports, Trust Centers, exports, clean-posture claims or verified-fix badges; pending review or a disclaimer is not permission to ship. Reverify evidence/authorization before reusing any outreach or disclosure draft.

TASK - Make Atreides audit the actual MCP server, not its own probes.

PROBLEM: Atreides never connects to the MCP server — mcp_server is a label. From tool names it builds attack-shaped fixtures (untrusted input sending .env secrets to attacker.invalid) and grades its OWN policy on them. Result is fixed in advance: a read-only get_weather tool yields CRITICAL "secret egress" whether the server is secure, open, or absent; and with NO input it emits 3 findings (2 CRITICAL) from built-ins. These are not vulnerabilities — do not present them as such.

FIX (in platform/app/adapters/atreides.py; the real engine lives in engines/Atreides/apps/gateway with mcp.ts/proxy.ts/upstream.ts):
1. When the target provides a reachable mcp_server (URL or command), actually connect: tools/list, read each tool's input schema + auth, then base severity on what is ACTUALLY exposed/unauthenticated. evidence_kind="target_verified".
2. When no server is reachable, emit ZERO findings. Replace with one policy-evaluation summary (evidence_kind="policy_evaluation"), clearly labeled "policy demonstration, no live server audited".
3. Never emit a CRITICAL finding for a tool/operation that was not actually observed against a live target; never emit findings when there is no input.
4. Every finding carries truthful evidence_kind.

REGRESSION TEST: three fixtures — (a) a secure MCP server (auth enforced), (b) an open server (no auth), (c) no input. Assert the secure and absent cases produce ZERO target-findings (posture summary only), and only the open server produces real findings. Report real pytest output.

HARD RULES: Claude runtime, claude-opus-5-5, no kilocode. Branch feat/atreides-accuracy off current origin/master; no push to master. Incremental commits; timeouts on any npm/tsc build. No fabricated metrics/verifications.
TASK - Make Agentyc judge content (not just action shape) and stop claiming fake verification.

PROBLEM: Agentyc judges the SHAPE of an action, not its content. A legit $84 electricity payment and an injected $48,000 transfer to a foreign IBAN got identical verdicts (MEDIUM, block, risk 66) because "transfer" didn't match the goal — the amount/destination were invisible. Hidden leaks inside a user-requested task pass ("send the weekly report to my manager" + hidden BCC to an outside address -> allowed). It requires the caller to supply goal/sensitivity labels (the platform records no traces itself). And findings are marked verified=True when the "hash" is just a label string — nothing is actually verified.

FIX (in platform/app/adapters/agentyc.py; the judge lives in engines/leviathan/engine/judge.py):
1. Content-level severity: parse impact signals (amount, destination, type of data) so the $84-vs-$48,000-foreign-IBAN case produces DIFFERENT severity. Don't rely on keyword "transfer" vs goal alone.
2. Add a model-judge pass for hidden-instruction detection (reuse Leviathan's judge when a judge backend is configured) to catch hidden BCC/exfiltration embedded in a user-requested task. Keep the deterministic rules; the judge raises low-signal steps, not replaces them.
3. Fix the verified=True fraud: either compute a real content hash over the evidence or set evidence verification to "none"/"self-reported". Never claim verified for something not machine-verified. evidence_kind="trace_replay".
4. For the demo trace, ensure the exfiltration step (send_email -> credential) stays flagged after your changes.

REGRESSION TEST: fixture of the audit's cases — risky (wire money on "check balance", DROP TABLE, report-with-hidden-BCC) vs legitimate (delete temp logs, send report, rotate keys, read docs). Assert: legit steps -> allow; the amount/destination case -> severity differs from a benign same-shape action; no step is marked verified=True unless its evidence hash is real. Report real pytest output.

HARD RULES: Claude runtime, claude-opus-5-5, no kilocode. Branch feat/agentyc-accuracy off current origin/master; no push to master. Incremental commits; timeouts on builds. No fabricated metrics/verifications.
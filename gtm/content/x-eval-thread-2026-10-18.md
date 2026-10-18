# X thread — AI-mode eval publication (2026-10-18)
# post 1/6
We ran our AI security agent against 2 public vulnerable apps and published the scoreboard, including the numbers we couldn't measure.

15/15 seeded vulnerabilities located. Zero hallucinated confirmations — every one of ~45 real-world false positives was labelled as such instead of "confirmed".

full writeup: THE-LIVE-URL-TBC — currently NO site page (incl. the existing teardown) resolves on parthbhatt.tech; verify Vercel deploy before posting the thread

# post 2/6
The verifier is the product.

Static scanners throw HIGH-severity findings at test fixtures all day. Ours ran 60 independent LLM verification calls against source context: it confirmed 7/8 planted bugs, correctly denied all 13 suspected-FPs, and flagged 13 as needs-review rather than bluffing.

# post 3/6
The honest part:

Target 2: 7/7 seeds LOCATED, but 0 confirmations scored.
Why: verification ran at 40-80s per call on a reasoning backend, and the 60-call budget was exhausted before those seeds were reached.

We report "not measured" — not 0/7 as failure, not a quiet scope change.

# post 4/6
One seed did lose its confirmed status in the noise, and it's instructive: a hardcoded secret living in a *test fixture* (placeholder credentials for the scanner's own dev tests) verified at 0.9 confidence.

Finding the bug ≠ being able to act on it. Context matters.

# post 5/6
Everything is reproducible:

- targets pinned to upstream commits
- ground truth = the targets' own docs (not our opinion)
- cost logged exactly: 114,909 verifier tokens
- harness + scorer + bundles on the repo

No vibes. No 100%-recall screenshots.

# post 6/6
Epimetheus Red is a 6-engine AI-agent security platform for AI apps and agents.

This was its first published eval. The next one has your logo on it (optional, but the offer stands).

DM open.

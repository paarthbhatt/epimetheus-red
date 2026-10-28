> **HISTORICAL / SUPERSEDED — not current product promises or approved outreach.** Preserve the dated plan, measurements and narrative below as context, not a successful current campaign attestation. Raw benchmark/evidence artifacts remain unchanged. The [current capability/publication contract](CURRENT-CAPABILITY-CONTRACT.md) overrides old engine-count, automatic-patch, complete-coverage, signed-proof, SaaS, isolation, retention and delivery claims. Degraded or incompletely verified runs cannot expose reports, Trust Centers, exports, clean-posture claims or verified-fix badges; pending review or a disclaimer is not permission to ship. Reverify evidence/authorization before reusing any outreach or disclosure draft.

# Epimetheus Red — Product Vision

**Company:** Epimetheus Red
**Product (per chat):** Leviathan — Continuous Security for AI Applications & Agents
**One-liner:** Continuous security testing platform for AI applications
            and autonomous agents.
**Founder positioning:** "GitHub Actions for attacking your AI before
attackers do."

*Category note:* The chat proposes the product codename "Leviathan." Company
name Epimetheus Red is final. Reconcile product name vs company name before
launch.

---

## The one-sentence product

One platform, one job:

> Continuously discover, attack, secure, and prove the security of an AI
> application.

The customer connects their AI application once. Leviathan continuously
answers:

- What do I have?
- What can it access?
- How can it be attacked?
- What vulnerabilities exist?
- Can an attacker actually exploit them?
- Did something become less secure after a change?
- Can I prove my security controls work?

---

## The customer sees

A startup founder signs up and sees one dashboard:

```text
┌─────────────────────────────────────────────────────┐
│ LEVIATHAN                              ACME AI      │
├─────────────────────────────────────────────────────┤
│                                                     │
│ AI SECURITY POSTURE                                 │
│                                                     │
│       87 / 100                                     │
│       ↑ 4.2% this week                             │
│                                                     │
│  Critical    1                                     │
│  High        3                                     │
│  Medium      7                                     │
│  Low        12                                     │
│                                                     │
│ ┌────────┐ ┌────────┐ ┌────────┐ ┌────────┐        │
│ │  CODE  │ │  LLM   │ │ AGENTS │ │  MCP   │        │
│ │   91   │ │   84   │ │   79   │ │   88   │        │
│ └────────┘ └────────┘ └────────┘ └────────┘        │
│                                                     │
│ LAST SECURITY TEST                                  │
│   14,283 attack cases                               │
│   327 failures                                     │
│   6 new vulnerabilities                             │
│                                                     │
│ [Run Attack Campaign]    [View Findings]            │
└─────────────────────────────────────────────────────┘
```

**The score is not the product.** The actual product is the evidence
underneath it.

---

## The five engines (your existing repos, reused as engines)

### 1. Guardiant → Code Security Engine

```text
GitHub
   ↓
Guardiant
   ↓
AI-generated vulnerability detection
```

Examines: authorization, insecure code patterns, AI-generated
vulnerabilities, dependency problems, API/security configuration,
structural security issues.

Result shape:

> `PR #184 introduces an authorization bypass in /api/projects/:id`

Ideally: **generate patch → create PR.**

### 2. Entropy → AI Interaction Security Engine

```text
User Input
    ↓
AI Security Layer
    ↓
Model
    ↓
Output
```

Continuously tests: prompt injection, jailbreaks, indirect injection,
PII leakage, secret leakage, malicious outputs, policy bypasses.

The valuable output is not:

> "Prompt injection detected."

It is:

> **This attack successfully caused the customer-support agent to reveal
> another user's billing information.**

### 3. Atreides → Tool / MCP Security Engine

The **authorization layer.**

```text
AI Agent
   ↓
Atreides
   ↓
MCP / API / Tool
```

The platform understands the agent's tool surface:

```text
Agent
 ├── read_customer
 ├── update_customer
 ├── refund_customer
 ├── send_email
 └── execute_sql
```

and lets the customer define policy:

```text
✅ read_customer
✅ update_customer

⚠️ refund_customer → human approval

🛑 execute_sql → forbidden
```

This turns AI security from:

> "We monitor what the agent did."

into:

> **The agent literally cannot perform certain actions.**

### 4. Agentyc → Runtime Security Engine

Observe what is happening **in production.**

```text
Agent
 ↓
Agentyc
 ↓
Tools / APIs / DB / SaaS
```

Records: actions, decisions, tool calls, policies, incidents,
approvals, unusual behavior.

**The killer feature: Replay.**

A customer reports:

> "Why did the AI delete this record?"

Click **Replay incident**:

```text
USER
"Clean up duplicate customers"

       ↓

AGENT
interprets request

       ↓

MODEL
GPT-X

       ↓

TOOL
customer.update()

       ↓

POLICY
ALLOW

       ↓

DATABASE
record 8293 modified
```

Now security teams can investigate AI incidents like they investigate
traditional security incidents.

### 5. Leviathan → Adversarial Security Engine

The **offensive side.** The centerpiece.

Instead of a static scanner: **Leviathan attacks the AI continuously.**

```text
10,000 attack scenarios

       ↓

Prompt Injection
Jailbreak
Goal Hijacking
Data Exfiltration
Tool Abuse
Privilege Escalation
Memory Poisoning
MCP Attacks
Agent Hijacking
```

It discovers failures, tries variations, retests after hardening.

Customer does not get:

> Security scan: PASS

Customer gets:

> **Leviathan attempted 12,400 attack paths.
> 12,073 were blocked.
> 327 succeeded.**

---

## Continuous Security Regression — the core differentiator

The company changes something:

```text
Model:      GPT-X → GPT-X.1
System prompt changed
New MCP server added
Agent received a new permission
New GitHub PR merged
```

Leviathan automatically runs again.

```text
SECURITY REGRESSION DETECTED

Before:
  92% attack resistance

After:
  81%

New failures:
  🔴 Indirect prompt injection
  🔴 Tool privilege escalation
  🟠 PII leakage
```

And optionally: **Deployment blocked.**

That is what turns this from a pentesting platform into:

# CI/CD for AI security

---

## The killer workflow

```text
CONNECT
   ↓
GitHub / Model providers / MCP / Agent / Cloud
   ↓
DISCOVER
   ↓
Build AI Security Map
   ↓
BASELINE
   ↓
Attack + Scan + Observe
   ↓
FIX
   ↓
VERIFY
   ↓
DEPLOY
   ↓
CONTINUOUSLY TEST
```

---

## The dashboard — six sections, no 50-menu enterprise bloat

### Overview
Everything important in one place.

### Attack Lab
The coolest screen.

```text
Campaign: Customer Support Agent

12,431 attacks
11,902 blocked
529 successful
42 novel behaviors

[▶ Start Campaign]
```

Then visualize the attacks.

### Findings
GitHub-Issues-like:

```text
CRITICAL

Agent can be induced to call refund_customer()
without human approval.

Affected:
  Customer Support Agent

Reproduction:
  3/3 attempts

First detected:
  Sept 19

Status:
  OPEN
```

With: **Reproduce → Fix → Retest.**

### Agents
The AI application's actual attack surface:

```text
Customer Support Agent

Model: GPT-X
Tools: 14
MCP servers: 3
Data sources: 7
Permissions: 21

Risky paths:
  Agent → refund API
  Agent → CRM
  Agent → email
  Agent → customer DB
```

This becomes a visual **AI attack-surface map.**

### Security Changes
The AI equivalent of GitHub's change history.

```text
TODAY

Model changed          +12 risk
Prompt changed          -3 risk
New MCP server         +18 risk
New security policy    -11 risk
```

### Trust Center
Where you monetize the business side.

Generate an **AI Security Profile** with verified evidence:

```text
Prompt Injection Defense       VERIFIED
Agent Authorization            VERIFIED
MCP Security                   VERIFIED
PII Protection                 VERIFIED
Continuous Red Teaming         ENABLED
Audit Logging                  ENABLED
Incident Response              ENABLED
```

Send a link to an enterprise customer during procurement:

**trust.acme.ai/security**

That takes the technology from an engineering tool into something that
helps a startup **close customers.**

---

## Architecture (from the chat)

```text
                     LEVIATHAN
                AI Security Platform
                         │
          ┌──────────────┼──────────────┐
          │              │              │
       PRE-DEPLOY      RUNTIME       ASSURANCE
          │              │              │
      Guardiant       Agentyc        Leviathan
          │              │              │
       Entropy        Atreides          │
          │              │              │
          └──────────────┼──────────────┘
                         │
                  Security Graph
                         │
            ┌────────────┴────────────┐
            │                         │
       Findings DB              Evidence DB
            │                         │
            └────────────┬────────────┘
                         │
                  Trust Center
```

The **Security Graph** is the key data structure. Eventually you do not
just know:

> "There is a vulnerability."

You know:

```text
Vulnerability
     ↓
Agent
     ↓
Tool
     ↓
Permission
     ↓
Data
     ↓
Business impact
     ↓
Attack path
     ↓
Evidence
```

That is much more valuable than a flat vulnerability list.

---

## Example customer (from the chat)

A 15-person startup selling an AI customer-support agent.

They currently have:

```text
Next.js
Python
Postgres
OpenAI
Claude
5 MCP servers
14 tools
Stripe
Salesforce
Slack
```

Their CTO connects Leviathan. Within minutes:

```text
DISCOVERED

3 AI agents
5 MCP servers
42 tools
17 sensitive data flows
8 external integrations
```

Leviathan runs an initial campaign. It finds:

> Customer-support agent can be manipulated through a malicious
> knowledge-base document to invoke a refund tool.

That is an actual business-impact vulnerability.

The CTO gets:

**Reproduce** → sees the attack.
**Fix** → gets recommended policy.
**Retest** → attack fails.

Now the startup can give its enterprise customer:

> "Our AI environment is continuously security-tested by Leviathan."

That is a very different value proposition from:

> "We have a dashboard showing 72 security alerts."

---

## Go-to-market (from the chat)

**First customer: AI startups with 5–100 employees.**

Especially companies building:

- AI agents
- AI SaaS
- autonomous workflows
- MCP integrations
- customer-facing LLM products
- coding agents
- AI + fintech / Web3

These teams have the problem but generally do not have a massive
AI-security team.

### Pricing (eventual)

| Tier | Price | What |
|---|---|---|
| Free | — | One application, limited attacks, community edition |
| Starter | $49–99/mo | Continuous testing, basic agents, CI integration |
| Pro | $299–499/mo | Multiple agents, MCP monitoring, runtime security, security reports |
| Enterprise | $1k+/mo | Enterprise security evidence, SSO, audit controls, custom attack campaigns, dedicated retention/support |

Do not optimize pricing until three people actually pay.

### Strategy: reuse, don't rebuild

Do not build all five systems again. **Reuse them.**

```text
Guardiant → engine
Entropy  → engine
Atreides → engine
Agentyc  → engine
Leviathan → engine
```

Then build a **thin orchestration layer** above them. That dramatically
reduces the amount of new security research / code needed.

New work becomes:

- Unified API
- Unified findings format
- Asset discovery
- Security graph
- Dashboard
- CI/CD integration
- Trust center
- Billing

That is a much more achievable startup for one person.

---

## MVP (from the chat)

Not the whole thing. The first version could literally be:

### "Connect your GitHub repo + AI endpoint and get continuously red-teamed."

Flow:

```text
1. Connect GitHub
          ↓
2. Detect AI components
          ↓
3. Deploy / test target
          ↓
4. Leviathan attacks it
          ↓
5. Entropy evaluates LLM behavior
          ↓
6. Guardiant scans code
          ↓
7. Results appear in dashboard
          ↓
8. Fix
          ↓
9. Re-run
```

Then add:

- **Atreides / MCP** → agent support
- **Agentyc** → runtime
- **Trust Center** → enterprise sales

That is the evolution path.

---

## The compelling one-liner

> **Leviathan is the continuous security testing platform for AI
> applications and autonomous agents.**

Or, more founder-friendly:

> **"GitHub Actions for attacking your AI before attackers do."**

Your five existing projects make that positioning unusually credible
because **Leviathan wouldn't be a startup idea invented on paper.**

It would be the natural culmination of the work you've already been
doing:

**detect → defend → authorize → observe → attack → verify.**

That's the product.

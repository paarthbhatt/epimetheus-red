> **HISTORICAL / SUPERSEDED — not current product promises or approved outreach.** Preserve the dated plan, measurements and narrative below as context, not a successful current campaign attestation. Raw benchmark/evidence artifacts remain unchanged. The [current capability/publication contract](../docs/CURRENT-CAPABILITY-CONTRACT.md) overrides old engine-count, automatic-patch, complete-coverage, signed-proof, SaaS, isolation, retention and delivery claims. Degraded or incompletely verified runs cannot expose reports, Trust Centers, exports, clean-posture claims or verified-fix badges; pending review or a disclaimer is not permission to ship. Reverify evidence/authorization before reusing any outreach or disclosure draft.

# 05 — Compliance & Legal Due-Diligence Guide (GORDON)

**Author**: Gordon (compliance & legal risk advisory)  
**Date**: 2026-09-22  
**Basis**: `gordon-legal.md` brief, `VISION.md`, cross-border offensive security practices (US/UK/EU/India)  
**Tone**: Rigorous, defensive, operational, and practical — built for a solo technical founder based in India providing offensive AI/agent security assessments to overseas startups.

> [!WARNING]
> **LEGAL NOTICE & DISCLAIMER**  
> This document constitutes operational risk assessment and due-diligence guidance. It does **not** constitute formal legal advice, nor does it create an attorney-client relationship. The founder must engage qualified legal counsel in India and target jurisdictions (US/UK/EU) to review and execute final contracts.

---

## Executive Summary

Epimetheus Red delivers continuous security testing and red-teaming for AI applications, autonomous agents, and MCP integrations. Because offensive security assessments actively seek, probe, and record zero-day vulnerabilities in client systems, the legal exposure is fundamentally asymmetric:
- An unauthorized test or scope creep is treated as an illegal cyberattack under computer crime statutes (**US CFAA**, **UK CMA**, **India IT Act**).
- Vulnerability findings are essentially live, unpatched exploits against client infrastructure — mishandling them creates severe trade-secret and negligence liabilities.
- If a client suffers a breach post-assessment, a service provider without ironclad liability caps and disclaimers faces catastrophic existential litigation.

For an India-based solo operator selling to US/UK/EU AI startups, surviving and thriving requires a disciplined contractual perimeter, crystal-clear Rules of Engagement (RoE), and zero tolerance for uncapped indemnities.

---

## 1. Legal & Compliance Exposure List for AI Security Assessments

Operating a cross-border offensive AI security testing consultancy exposes the founder to six core legal and regulatory vectors:

### 1.1 Authorization to Test & Criminal Statute Immunity
- **The Core Risk**: Probing, injecting, or fuzzing computer systems without express authorization violates:
  - **United States**: Computer Fraud and Abuse Act (CFAA, 18 U.S.C. § 1030).
  - **United Kingdom**: Computer Misuse Act 1990 (CMA §§ 1–3).
  - **European Union**: Directive 2013/40/EU on attacks against information systems.
  - **India**: Information Technology Act 2000 (§§ 43, 66).
- **The AI / Multi-Tenant Complication**:
  - Startups rarely own the underlying LLM infrastructure. When testing prompts and agents, traffic hits third-party APIs (OpenAI, Anthropic, AWS Bedrock, Pinecone).
  - Most provider Terms of Service (ToS) prohibit reverse engineering, adversarial fuzzing, or security testing without written exemption.
  - **Legal Exposure**: If a client authorizes Epimetheus Red to test an agent, but the client does not have the legal right under their cloud/model vendor contract to permit penetration testing, Epimetheus Red risks third-party tortious interference or CFAA claims from the model provider.
- **Scope Creep & Cascading Tool Execution**:
  - Autonomous agents connect to external tools via MCP (Model Context Protocol), web search, webhooks, and third-party APIs (Stripe, GitHub, Slack).
  - If a jailbreak payload causes an agent to invoke an MCP tool against a production third-party service, Epimetheus Red has unwittingly attacked a non-consenting external party.

### 1.2 Data Handling & Retention: Client Source Code & Vulnerability Findings
- **Findings as "Toxic Assets"**:
  - Detailed vulnerability reports, exploit payloads, and replay traces are effectively unpatched 0-day disclosures. If leaked, stolen, or accidentally committed to a public repo, Epimetheus Red faces direct liability for breach of confidentiality, trade secret misappropriation, and commercial negligence.
- **Source Code Exposure**:
  - Guardiant scans client repositories. Holding proprietary customer source code on local Indian workstations creates high scrutiny during client due diligence and significant liability in case of hardware theft or malware infection.
- **Privacy Regulations (GDPR / UK GDPR / CCPA / India DPDPA 2023)**:
  - Adversarial prompts or RAG extractions may inadvertently pull PII, customer records, or confidential embedding vectors into Epimetheus Red's logs.
  - Cross-border transfer: Moving EU/UK personal data into India requires compliance with GDPR Chapter V (Standard Contractual Clauses - SCCs) or strict data minimization preventing PII capture.

### 1.3 Confidentiality & Disclosure Rights
- **Confidentiality Breadth**: Clients will demand broad NDAs classifying all code, prompt architectures, and vulnerability findings as proprietary.
- **Aggregated Telemetry & Benchmarks**: Epimetheus Red’s moat thesis relies on building anonymized vulnerability benchmarks (e.g., OWASP-style agent vulnerability metrics). If the contract forbids deriving aggregate, anonymized statistics, the founder cannot use engagement learnings to train engines or publish industry benchmarks.
- **Coordinated Vulnerability Disclosure (CVD)**: If Epimetheus Red uncovers a foundational flaw in an upstream model (e.g., universal prompt bypass in GPT-4o or a zero-day in an open-source MCP server), standard client NDAs may prevent upstream responsible disclosure to OpenAI/Anthropic unless explicitly carved out.

### 1.4 Liability Caps & Consequential Damages
- **The Post-Assessment Breach Lawsuit**:
  - A common threat in AppSec: Client gets breached by a ransomware gang or third-party attacker 30 days after an Epimetheus Red engagement. The client claims:
    - *"You failed to find the vulnerability that caused the breach (negligence)."*
    - *"Your testing altered our production state or disabled a guardrail (property damage / causation)."*
- **Without an explicit liability cap**, an overseas lawsuit in Delaware or London can bankrupt an Indian solo founder through litigation defense costs alone.

### 1.5 Indemnities
- **Asymmetric Indemnity Traps**: US enterprise contracts regularly slip in clauses requiring the vendor to indemnify the client for *"any breach of confidentiality, regulatory fine, data breach, or third-party intellectual property claim."*
- For a boutique consultancy, indemnifying a client against data breaches or regulatory fines is a lethal risk. Epimetheus Red cannot insure or absorb the client's multi-million-dollar cybersecurity liabilities.

### 1.6 Export Controls, Sanctions & Cross-Border Tax (India ↔ US/UK/EU)
- **Sanctions & OFAC**: US Office of Foreign Assets Control (OFAC) regulations prohibit doing business with sanctioned individuals, entities, or jurisdictions (Cuba, Iran, North Korea, Syria, Russian-occupied regions of Ukraine). Screening client entities and beneficial owners is mandatory.
- **Dual-Use Cyber Tools & SCOMET (India)**:
  - India’s Special Chemicals, Organisms, Materials, Equipment and Technologies (SCOMET) List (Category 8) regulates export of "intrusion software" and offensive cyber tools designed to evade monitoring or extract data without authorization.
  - Delivering written vulnerability reports and remediation guidance is standard consulting. Exporting pre-compiled weaponized offensive toolkits can trigger SCOMET licensing scrutiny.
- **Cross-Border Tax Compliance**:
  - **India GST**: Services exported outside India are zero-rated under a **Letter of Undertaking (LUT)** filed under Section 16 of the IGST Act, requiring payment receipt in convertible foreign exchange (FIRC/e-BRC).
  - **US Withholding Tax**: US clients will demand IRS **Form W-8BEN** (or **W-8BEN-E** for an entity) and Tax Residency Certificate (TRC) + Form 10F to prevent 30% US withholding tax under the India-US Double Tax Avoidance Agreement (DTAA).

---

## 2. Contractual Architecture Before Engagement #1

No testing can commence until four core documents are executed. These form the legal shield protecting the founder from civil lawsuits and criminal prosecution.

```
+-------------------------------------------------------------------------+
|                  1. Master Services Agreement (MSA)                     |
|  (Standard terms, IP ownership, liability caps, warranties, governing law)|
+------------------------------------+------------------------------------+
                                     |
             +-----------------------+-----------------------+
             |                                               |
+------------v------------+                     +------------v------------+
| 2. Statement of Work    |                     | 3. Rules of Engagement  |
|         (SOW)           |                     |       (RoE) / Auth      |
| (Fees, schedule, targets|                     | (CFAA consent, bounds,  |
| deliverable milestones) |                     | kill switch, white-list)|
+------------+------------+                     +------------+------------+
             |                                               |
             +-----------------------+-----------------------+
                                     |
+------------------------------------v------------------------------------+
| 4. Mutual Non-Disclosure & Findings-Handling Agreement (NDA + Protocols) |
|   (Zero-day handling, PGP/vault storage, retention & deletion SLA)      |
+-------------------------------------------------------------------------+
```

### 2.1 Master Services Agreement (MSA) — Required Clauses
- **Independent Contractor Status**: Clear declaration that Epimetheus Red is an independent contractor, not an employee, agent, or partner.
- **Standard of Care (Commercially Reasonable Efforts)**:
  - Must state that services are provided using standard industry practices and commercially reasonable efforts.
  - **Crucial Negative Covenant**: Explicitly state that services **do not guarantee** that all vulnerabilities, backdoors, or logic flaws will be discovered, and do not guarantee immunity from future cyberattacks.
- **Intellectual Property Rights**:
  - *Client Owns*: The final assessment report, client-specific configuration analysis, and bespoke remediation roadmaps upon full payment.
  - *Epimetheus Red Retains*: All pre-existing IP, proprietary testing methodologies, engines (Guardiant, Entropy, Leviathan, Atreides, Agentyc), scripts, heuristics, attack payload libraries, and generic security knowledge.
  - *Aggregated / Anonymized Data License*: Worldwide, royalty-free, perpetual license to use aggregated, de-identified telemetry and vulnerability patterns for benchmark statistics and engine improvement.
- **Limitation of Liability & Waiver of Consequential Damages**: (See Section 3 for precise structure).
- **Mutual Indemnification**:
  - Epimetheus Red indemnifies the client *solely* for direct third-party claims that Epimetheus Red's proprietary tools infringe third-party IP (with liability capped).
  - Client indemnifies Epimetheus Red against any claims arising from:
    1. Lack of authority to test designated targets.
    2. Third-party cloud/LLM provider claims (OpenAI, AWS, Anthropic, etc.).
    3. Operational disruptions caused by authorized testing within RoE bounds.
- **Governing Law & Dispute Resolution**: Choice of law and arbitration forum (see Section 6).

### 2.2 Statement of Work (SOW) — Engagement Specifics
- **Explicit Scope Boundaries**: Specific Git repositories, deployed agent IDs, API endpoints, and staging URLs.
- **Deliverable Specification**:
  - Vulnerability Assessment Report (PDF/Markdown with CVSS/risk ratings).
  - Reproducible re-test verifiers (where supported).
  - 1x Executive Debrief Call (30–60 min).
- **Fees & Payment Terms**: Upfront deposit (e.g., 50% on signature, 50% upon report delivery). Net-15 or Net-30 day payment via international wire (SWIFT) or Stripe.
- **Timeline & Extension Terms**: Strict start and stop dates. Inactivity on client’s side (e.g., broken staging environment) does not extend engagement indefinitely without fee adjustments.

### 2.3 Rules of Engagement (RoE) & Authorization to Test — The Operational Shield
*This is the most critical document to prevent criminal liability.*
- **Express Legal Authorization**:
  - The client represents and warrants that they are the owner or have explicit contractual authorization to permit security testing on every listed asset, IP, domain, and API.
  - Explicit written permission invoking safe harbor under US CFAA (18 U.S.C. § 1030) and applicable computer crime laws.
- **In-Scope vs. Out-of-Scope Assets**:
  - In-scope: Specific staging/sandbox agent endpoints, specified code repositories, test LLM gateways.
  - Strictly Out-of-scope: Production user databases, financial/payment processing systems, third-party enterprise integrations (unless explicit sandbox credentials provided), denial-of-service (DoS/DDoS) of underlying LLM infrastructure.
- **Agent & MCP Specific Parameters**:
  - *State Mutation Limits*: Prohibition against agents executing state-modifying actions in production (e.g., deleting real data, sending external emails, initiating financial transactions).
  - *Model Calling Rate Limits*: Capping requests per minute to avoid exhausting client API quotas or incurring massive token bills.
- **Emergency Halt Protocol ("Red Button" / Kill Switch)**:
  - 24/7 designated emergency contacts for both parties with mobile phone and Signal/instant messenger details.
  - Requirement that if abnormal system behavior, database corruption, or cascading tool failures occur, testing halts immediately upon notification.
- **Attacker Source Identification**:
  - Fixed egress IP addresses from which Epimetheus Red will conduct tests, allowing client WAFs/SOCs to whitelist and correlate traffic.

### 2.4 Findings-Handling Clause & Data Deletion Protocol
- **Encryption in Transit and at Rest**: All vulnerability data, transcripts, and reports must be stored using AES-256 encryption and transmitted via encrypted channels (Signal, PGP email, or end-to-end encrypted portals). Never sent via raw Slack/unencrypted email.
- **Client Code Deletion SLA**:
  - Epimetheus Red commits to securely deleting (cryptographic wipe) all local clones of client source code within **14 days** of engagement sign-off.
- **Findings Retention Window**:
  - Retain encrypted findings and replay logs for a maximum of **90 to 180 days** solely to support re-testing and legal defensibility, after which data is purged unless continuous testing is active.
- **Upstream Coordinated Vulnerability Disclosure (CVD)**:
  - If a novel, systemic vulnerability in an upstream vendor (e.g., Anthropic, OpenAI, LiteLLM, LangChain) is discovered, the client has a 60–90 day embargo to remediate their implementation, after which Epimetheus Red may report the generic bug upstream under standard responsible disclosure guidelines without disclosing client identity.

---

## 3. Liability Posture & Insurance

### 3.1 How Boutique Security Firms Cap Liability
Standard commercial terms in high-risk cybersecurity consulting adhere to strict caps:
1. **The 1x Fees Cap (Standard)**:
   > *"The total aggregate liability of Consultant arising out of or related to this Agreement or any Statement of Work, under any legal or equitable theory (including breach of contract, tort, negligence, or strict liability), shall not exceed the total fees actually paid by Client to Consultant under the specific Statement of Work giving rise to the claim."*
2. **The "Super-Cap" (Enterprise Negotiation)**:
   - Enterprise clients frequently reject a 1x fee cap ($5k–$20k) for security assessments.
   - Standard boutique compromise: Agree to a "super-cap" of **2x to 3x fees paid**, or a fixed ceiling matching the deductible of the firm's insurance policy ($50,000 to $100,000 maximum).
3. **Absolute Exclusion of Consequential & Indirect Damages**:
   - Must explicitly exclude lost profits, loss of data, loss of goodwill, system downtime, business interruption, and cost of substitute services. This clause must apply mutually to survive court scrutiny.

### 3.2 What a Solo Operator Should and Shouldn't Accept

| Clause / Request | Acceptable? | Solo Operator Posture & Pushback Strategy |
|---|:---:|---|
| **Unlimited Liability for Confidentiality** | ❌ **NEVER** | **Fatal trap.** An accidental laptop loss or compromised email could trigger unlimited claims. Demand a capped confidentiality carve-out (e.g., capped at 2x fees or insurance policy limit). |
| **Unlimited Liability for "Gross Negligence"** | 🟡 **Standard / Cautious** | US law often prevents capping intentional misconduct or gross negligence. Ensure "gross negligence" is strictly defined under law, not equated with simple human error or missed bugs. |
| **Guarantee of 100% Security / No Bugs** | ❌ **NEVER** | Reject immediately. AppSec is an empirical sample, not an absolute warranty. Stand on "commercially reasonable efforts." |
| **Liquidated Damages for Delayed Reports** | ❌ **NEVER** | Security assessments involve discovery variables. Never accept financial penalties for deliverable timeline adjustments. |
| **Client Indemnity for Upstream Infrastructure** | ✅ **MUST HAVE** | Client must indemnify you if OpenAI or AWS sues because client authorized testing on their API keys. |
| **IP Indemnity from Vendor** | 🟡 **Accept with Cap** | Standard IP indemnity (warranting Epimetheus Red’s engines do not infringe patents/copyrights), but must be subject to the overall liability cap. |

### 3.3 Insurance Basics: Errors & Omissions (E&O / Tech E&O) & Cyber
- **What is Tech E&O?**: Covers legal defense costs and settlement payouts if a client sues alleging your security assessment was deficient, missed a critical flaw, caused downtime, or breached contract.
- **The Cross-Border Challenge for Indian Solo Founders**:
  - Standard domestic Professional Indemnity (PI) policies issued by Indian insurers (New India Assurance, ICICI Lombard, HDFC ERGO) often restrict jurisdiction to Indian courts and exclude North America.
  - **Required Endorsement**: Must obtain a policy specifying **"Worldwide Territory, Worldwide Jurisdiction including USA and Canada"**.
  - Sourcing: Available through specialized Indian brokers dealing with international syndicates (e.g., Marsh India, Aon, PolicyBachat, SecureNow) or international digital brokers.
- **Policy Size & Budget**:
  - **Starting Policy**: $1,000,000 Aggregate Limit / $1,000,000 Each Occurrence with a $5,000–$10,000 deductible.
  - **Estimated Annual Cost**: ₹1,20,000 – ₹2,50,000 INR (~$1,500 – $3,000 USD/year).
  - *Timing*: Nice-to-have for Beta customer #1 (if friends/friendly network), but an absolute **Must-Have before signing customer #2 or any cold US corporate client**, who will require a Certificate of Insurance (COI) naming them as additional insured.

---

## 4. Report Disclaimers & Deliverable Shielding

Every deliverable (PDF, Markdown report, platform dashboard export) must carry a prominent, legally defensible disclaimer block. A report without disclaimers invites breach-of-warranty lawsuits.

### 4.1 Four Required Shielding Pillars
1. **Point-in-Time Reality**: The assessment represents the security posture of the tested target only at the specific time tests were conducted. Subsequent code commits, prompt adjustments, model updates by OpenAI/Anthropic, or infrastructure changes render findings historical.
2. **Scope Limitation**: The findings are limited strictly to the components, repositories, and endpoints enumerated in the SOW. No inference can be drawn regarding uninspected systems, third-party dependencies, or physical/social engineering risks.
3. **No Warranty / No Certification**: The report does not constitute a legal certification, compliance guarantee (SOC 2, ISO 27001, EU AI Act, HIPAA), or warranty that the target application is secure, immune from attack, or invulnerable to exploitation.
4. **Third-Party Non-Reliance**: The report is prepared solely for the internal confidential use of the client. Third parties (including investors, insurers, or customers of the client) may not rely on the report without Epimetheus Red’s express written consent.

### 4.2 Standard Deliverable Disclaimer Template (Ready to Embed)

```markdown
> ### IMPORTANT NOTICE & LEGAL DISCLAIMER
>
> **Nature of Assessment**: This document contains confidential security assessment findings prepared by Epimetheus Red ("Consultant") solely for the internal use of [Client Name] ("Client") pursuant to the executed Master Services Agreement and Statement of Work.
>
> **Point-in-Time Analysis**: Security assessments are empirical and representative of the tested systems only at the specific dates and times testing occurred. Software environments, threat landscapes, model weights, and system configurations change continuously. Consultant makes no representation that the target systems remain in the evaluated state following the conclusion of testing.
>
> **No Warranty or Guarantee**: Consultant has utilized commercially reasonable industry methodologies to identify security vulnerabilities. However, due to the inherent complexity of software, autonomous agent architectures, and machine learning models, **Consultant does not warrant or guarantee that all vulnerabilities, security flaws, backdoors, or malicious logic have been detected.** This report does NOT certify, warrant, or guarantee that Client's applications, networks, or agents are immune from cyberattack, intrusion, or data compromise.
>
> **Non-Certification**: This assessment does NOT constitute formal regulatory certification, compliance validation, or an audit under ISO 27001, SOC 2, HIPAA, the EU AI Act, or NIST guidelines.
>
> **Non-Reliance by Third Parties**: This report is strictly proprietary to Client. No third party (including Client's investors, customers, partners, or insurers) is entitled to rely on the contents of this report. Consultant disclaims all liability for any damages incurred by any third party acting in reliance upon this document.
```

---

## 5. Data Ethics & Operational Risks in AI Testing

Testing LLMs, RAG systems, and autonomous agents introduces novel operational hazards distinct from classic network or web penetration testing.

```
+-------------------------------------------------------------------------------+
|                    AI & AGENTIC TESTING RISK MATRIX                           |
+-------------------------------------------------------------------------------+
| 1. Live State Mutation     --> Agent tool calls delete/alter real data        |
| 2. API Denial-of-Wallet    --> Prompt loops rack up massive LLM billing costs |
| 3. Upstream Telemetry Leak --> Sensitive PII sent into OpenAI training logs   |
| 4. Multi-Tenant Contamination-> Prompt injection leaks neighbor tenant data   |
+-------------------------------------------------------------------------------+
```

### 5.1 Handling Client Production Data & PII
- **The Staging-Only Rule**: Never run adversarial injection or agent fuzzing against live production environments storing real customer PII or payment data. Testing must occur on staging, preview environments, or dedicated sandbox accounts with synthetic data.
- **Data Minimization on Exfiltration**:
  - When testing for prompt injection, indirect injection, or RAG extraction, the goal is proving access, not harvesting data.
  - *Operational Rule*: The moment an exploit payload proves unauthorized access (e.g., retrieving the first 4 characters of an internal secret or synthetic PII record), the test stops. Do not dump the entire vector store or database.
- **Handling Inadvertently Harvested PII**:
  - If real PII is extracted, Epimetheus Red must immediately notify the client, sanitize raw logs, and redact PII from final reports.

### 5.2 PII in Prompts & Upstream Model Logging
- **The Telemetry Exposure**:
  - When Epimetheus Red tests an LLM endpoint, prompts and responses pass through upstream model providers (e.g., OpenAI, Anthropic, Google).
  - Consumer-tier API accounts often retain data for 30 days or feed user prompts into model training loops.
  - **Contractual Requirement**: SOW must stipulate that the client provides API endpoints backed by **Zero Data Retention (ZDR)** or Enterprise agreements where the model provider does not log prompt payloads for training.

### 5.3 Specific Operational Risks of Attacking Live Agents & MCP Tools
- **State Mutation & Unintended External Action**:
  - Autonomous agents have agency: they call tools, make HTTP POST requests, query databases, and write files.
  - An adversarial prompt injection payload may hijack an agent to execute tool calls:
    - *Example*: An injected prompt forces a customer-support agent to execute a SQL `DROP TABLE` or trigger a refund API.
  - *Defense*: The RoE must mandate that all MCP tools connected to agents during testing are **mocked or sandboxed**. Read-only API tokens must be enforced.
- **Denial-of-Wallet (Token & API Flooding)**:
  - Adversarial fuzzing engines (like Entropy and Leviathan) can trigger recursive reasoning loops, chain-of-thought explosions, or infinite tool-calling cascades.
  - This can generate thousands of dollars in LLM API bills within hours.
  - *Contractual Defense*: The SOW must state that Epimetheus Red is **not liable for client API or infrastructure consumption costs** incurred during authorized testing, provided testing adhered to the agreed rate limits in the RoE.

---

## 6. Minimum Viable Legal Stack (Ranked Must-Have vs. Nice-to-Have)

For a solo founder in India, legal setup must balance risk management with speed and limited working capital.

```
       [Phase 3: Scale] SOC 2, Full DPA/SCCs, US Retained Tech Counsel
             ^
             |
       [Phase 2: Customer 2-5] Pvt Ltd, Tech E&O (Worldwide), GST LUT & W-8BEN-E
             ^
             |
       [Phase 1: Customer #1] Mutual NDA, Battle-Tested MSA+SOW, Signed RoE, Report Disclaimer
```

### 6.1 The Stack Ranked by Stage

#### Phase 1: Day 1 / Engagement #1 (Pre-Requisite to any testing)
*Must-have before touching a single line of code or endpoint:*
1. **Mutual Non-Disclosure Agreement (NDA)**: Standard balanced NDA protecting both parties' proprietary information.
2. **Master Services Agreement (MSA)**: With standard 1x fee liability cap, waiver of consequential damages, and IP ownership protections.
3. **Statement of Work (SOW)**: Defining exact deliverables, start/end dates, fixed fee, and payment milestones.
4. **Rules of Engagement (RoE) & Authorization to Test**: Signed by a C-level executive or authorized technical officer, confirming right to test and indemnifying against upstream cloud/API claims.
5. **Standard Report Disclaimer**: Placed on every delivered findings report.

#### Phase 2: Customers 2–5 / Revenue Generating ($10k–$50k ARR)
*Must-have as soon as commercial engagements are active:*
6. **Tech E&O / Cyber Insurance Policy**: $1M worldwide coverage including US/Canada jurisdiction.
7. **Legal Entity Incorporation**: Transition from sole proprietorship to a **Private Limited Company (Pvt Ltd)** in India to shield the founder’s personal assets from corporate liabilities.
8. **Tax & Export Packets**:
   - GST Letter of Undertaking (LUT) for zero-rated export of services.
   - Form W-8BEN-E (for the Pvt Ltd) and Tax Residency Certificate (TRC) + Form 10F for US clients.
9. **Formal Coordinated Vulnerability Disclosure (CVD) Policy**: Published on website/documentation.

#### Phase 3: Scale & Enterprise ($100k+ ARR / US Enterprise Clients)
10. **Data Processing Addendum (DPA)** with EU/UK Standard Contractual Clauses (SCCs).
11. **US Entity Mirror (Delaware C-Corp or LLC)**: Optional, but simplifies enterprise procurement if US buyers refuse to contract directly with an Indian entity.
12. **SOC 2 Type I/II Certification**: For Epimetheus Red's internal platform and evidence storage.

---

### 6.2 Guidance vs. Lawyer Decision Matrix

| Task / Document | Founder Can Handle (Templates + Standard Guidance) | Requires Retained Tech Lawyer | Rationale |
|---|:---:|:---:|---|
| **Standard Mutual NDA** | ✅ | — | Well-standardized documents (e.g., CommonPaper or standard YC/tech NDAs) are safe for standard scoping discussions. |
| **SOW Drafting** | ✅ | — | Purely operational: milestones, fees, timelines, deliverables. |
| **Rules of Engagement (RoE)** | ✅ (with verified checklist) | — | Technical boundary definition. The legal authorization language is standard, but the founder must enforce target accuracy. |
| **MSA Master Template Review** | — | ⚖️ **REQUIRED** | A qualified technology attorney must draft or review the core MSA template (specifically liability caps, indemnities, and governing law) once. One-time cost: $500–$1,500. |
| **Client Redlines on Liability Caps** | — | ⚖️ **REQUIRED** | If a US client demands uncapped liability for confidentiality or broad indemnities, never sign without an attorney review. |
| **Tech E&O Policy Procurement** | 🟡 (Broker assisted) | — | Insurance brokers specialize in this; lawyer not strictly needed unless policy exclusions are ambiguous. |
| **GST LUT & US Tax (W-8BEN-E)** | 🟡 (Chartered Accountant) | — | Indian CA handles GST LUT and TRC; standard IRS instructions cover W-8BEN-E. |

---

### 6.3 Jurisdiction Differences Matrix (India vs. US vs. UK/EU)

| Legal Dimension | India (Founder Base) | United States (Primary Market) | United Kingdom / European Union |
|---|---|---|---|
| **Governing Law Preference** | Indian Law (Arbitration & Conciliation Act 1996 in Bengaluru/Mumbai). | Client will insist on **Delaware, California, or New York** law. | Client will insist on **England & Wales** or local EU member state law (e.g., Ireland, Netherlands). |
| **Realistic Compromise on Governing Law** | Indian law is rarely accepted by US/EU startups. | **Accept Delaware or New York law** with arbitration (e.g., AAA or ICC), **provided liability is strictly capped at 1x fees.** | Accept **England & Wales** law or Singapore International Arbitration Centre (**SIAC**) as neutral ground. |
| **Limitation of Liability Enforceability** | Enforceable under Indian Contract Act 1872, except for fraud or gross negligence. | Highly enforceable between commercial entities; consequential damage waivers strictly upheld. | Enforceable, but UK Unfair Contract Terms Act (UCTA) 1977 requires liability caps to meet a "reasonableness" test. |
| **Computer Crime Safe Harbor** | Section 43/66 IT Act penalizes unauthorized testing; no formal statutory "ethical hacker" safe harbor exists without contract. | CFAA safe harbor guidance exists via DOJ 2022 policy, but contractually signed RoE is the only binding civil/criminal protection. | UK CMA 1990 is strict; EU Directive 2013/40/EU requires explicit prior authorization. |
| **Data Privacy Compliance** | **Digital Personal Data Protection Act (DPDPA 2023)**: Focussed on consent and data fiduciaries; cross-border flow allowed unless restricted. | **CCPA/CPRA** (state level) + sector-specific (HIPAA). B2B service provider exemption applies if DPA signed. | **GDPR / UK GDPR**: Extremely stringent. Requires Standard Contractual Clauses (SCCs) for processing EU personal data in India. |
| **Tax Withholding & Export** | Zero-rated under GST with LUT. Payment must be in convertible foreign exchange (USD/EUR/GBP). | 30% statutory withholding unless shielded by Form W-8BEN-E + India-US DTAA (reduced to 0% for independent services without a US permanent establishment). | Minimal withholding for services, but reverse-charge VAT applies to UK/EU client. |

---

## 7. Actionable Checklist for Engagement #1

1. [ ] **Entity Choice**: Sole proprietorship is acceptable for testing friends/beta users, but incorporate a **Pvt Ltd** before cold commercial sales.
2. [ ] **Draft the Core Shield Packet**:
   - Master Services Agreement with 1x fee liability cap.
   - SOW template with deliverables and payment milestones.
   - Rules of Engagement template with CFAA/IT Act authorization, out-of-scope targets, and kill switch contacts.
   - Mutual NDA with findings storage requirements.
3. [ ] **Verify Client Authority**: Confirm the signatory has the corporate authority to bind the company and authorize testing on all listed domains/APIs.
4. [ ] **Sandbox Confirmation**: Obtain written confirmation that target agents and MCP tools are in sandbox/staging and not connected to live production mutation channels.
5. [ ] **Tax Paperwork**: File GST LUT online (takes 10 minutes on the GST portal) and prepare Form W-8BEN-E.
6. [ ] **Embed Disclaimers**: Include the standard Point-in-Time / No-Warranty disclaimer in all report templates.

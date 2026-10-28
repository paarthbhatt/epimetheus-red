> **LEGAL TEMPLATE — not an implementation attestation.** Complete engagement-specific fields and obtain legal review. Encryption/isolation/retention clauses are obligations to provision and verify, not controls the platform automatically enforces. This text applies only to eligible reports; it cannot waive the [current publication contract](../../docs/CURRENT-CAPABILITY-CONTRACT.md). Degraded or incompletely verified runs must not expose reports, Trust Centers, exports, clean-posture claims or verified-fix badges.

> **NOT LEGAL ADVICE — have counsel review before use.**

# Master Services Agreement (MSA) + Statement of Work (SOW) — Outline

**Between:** [CLIENT LEGAL NAME] ("Client") and [FOUNDER LEGAL NAME d/b/a Epimetheus Red] ("Assessor")
**Effective Date:** [DATE]

---

## PART A — MASTER SERVICES AGREEMENT

### 1. Services

Assessor provides AI security assessment services as described in individual Statements of Work executed under this MSA. Each SOW is governed by this MSA.

### 2. Fees & Payment

- Fee structure: [FIXED FEE / TIME-AND-MATERIALS / RETAINER — specify per SOW]
- Currency: [USD / GBP / EUR / INR — specify]
- Payment terms: Net [30] days from invoice date.
- Late payment: [INTEREST RATE, e.g., 1.5% per month or the maximum permitted by law, whichever is lower]
- Expenses: [Pre-approved out-of-pocket expenses reimbursed at cost / included in fee]

> **Jurisdiction note:** If Assessor invoices from India and Client pays from US/EU, specify currency, wire details, and which party bears FX and transfer fees. Indian GST applicability for export of services should be confirmed with a tax advisor.

### 3. Deliverables

- Primary deliverable: written assessment report per SOW scope.
- Format: [PDF / Markdown / Client's preferred format]
- Delivery method: [Encrypted email / secure portal / Client's ticketing system]

### 4. Timelines

- Testing window, report delivery date, and review period defined in each SOW.
- Assessor notifies Client promptly if a milestone is at risk.

### 5. Change Control

- Scope changes require a written Change Order signed by both parties before work begins.
- Change Orders specify impact on fees, timeline, and deliverables.
- No out-of-scope work is performed without a signed Change Order.

### 6. Confidentiality

- Each party protects the other's Confidential Information with at least the same care it uses for its own, and no less than reasonable care.
- Confidential Information includes: client systems, data, findings, Assessor's methods and tooling.
- Obligations survive termination for [3–5] years (or align with NDA if a separate NDA is signed).
- See also: mutual NDA (03-nda.md) if executed separately.

### 7. Data Handling & Retention

- Assessor handles Client data only as necessary to perform the engagement.
- Data classification: [Specify what categories of Client data Assessor may access]
- Storage: encrypted at rest and in transit; Assessor-controlled infrastructure only.
- Retention: Assessor retains work product and evidence for [90 days / per SOW] after report delivery, then securely destroys unless Client requests return.
- If Client is subject to GDPR, CCPA, or similar: Assessor will execute a Data Processing Addendum (DPA) as needed. [LAWYER TO DRAFT DPA SEPARATELY]

> **Jurisdiction note:** Indian data-protection law (DPDP Act) may impose obligations on Assessor as a data processor. Confirm with counsel.

### 8. Liability Cap

- Assessor's total aggregate liability under this MSA shall not exceed [THE GREATER OF: FEES PAID UNDER THE APPLICABLE SOW / A FIXED CAP, e.g., $[AMOUNT]].
- Exclusions from cap: [fraud, wilful misconduct, breach of confidentiality — lawyer to finalize]

> **Jurisdiction note:** US and UK courts generally enforce liability caps; Indian courts may scrutinize unconscionable caps. EU consumer-protection rules generally do not apply to B2B but check local implementation. Counsel should confirm enforceability in the governing-law jurisdiction.

### 9. Indemnities

- **Assessor indemnifies Client** against third-party claims arising from Assessor's gross negligence or wilful misconduct in performing services.
- **Client indemnifies Assessor** against third-party claims arising from Client's failure to have proper authorization for the targets tested.
- Indemnification procedure: [prompt notice, right to control defense, cooperation — LAWYER TO DETAIL]

### 10. Insurance

- Assessor carries professional liability / errors & omissions insurance of at least [USD $X].
- [FOUNDER NOTE: obtain a quote before engagement #1; many clients require proof of coverage]

### 11. Intellectual Property

- Client owns the final report and all findings specific to Client's systems.
- Assessor retains ownership of pre-existing tools, methodologies, and general knowledge.
- Assessor may use anonymized, aggregated data for internal research and capability improvement.

### 12. Termination

- Either party may terminate with [30] days' written notice.
- Immediate termination for material breach if not cured within [15] days of written notice.
- On termination: Assessor delivers all completed work product, destroys Client data per §7.
- Fees for work completed through termination date are payable.

### 13. Governing Law & Dispute Resolution

- Governing law: [SPECIFY — e.g., "Laws of the State of Delaware" / "Laws of England and Wales" / "Laws of India"]

> **Jurisdiction note — critical decision:**
> - US clients typically expect a US-state governing law (Delaware, California, New York common).
> - UK/EU clients may require English law or the law of their jurisdiction.
> - Assessor (India-based) may prefer Indian law for enforceability.
> - **Recommendation:** default to Client's preferred jurisdiction for commercial flexibility; have counsel confirm Assessor can comply with that jurisdiction's requirements. Consider arbitration (e.g., ICC, SIAC, or JAMS) as a neutral forum to avoid cross-border litigation.

- Dispute resolution: [Litigation in courts of [JURISDICTION] / Binding arbitration under [RULES] seated in [CITY]]

### 14. General Provisions

- Entire agreement; amendments in writing only.
- Assignment: neither party may assign without written consent.
- Force majeure.
- Notices: in writing to addresses specified below.
- Relationship: independent contractor, not employee/agent.
- Severability.
- Waiver.

---

## PART B — STATEMENT OF WORK (TEMPLATE)

**SOW #:** [NUMBER]
**Under MSA dated:** [DATE]
**Client:** [NAME]
**Assessor:** Epimetheus Red

### B.1 Engagement Summary

[One-paragraph description of what is being tested and why.]

### B.2 Scope

- Targets: [reference RoE or list here]
- Assessment type: [e.g., AI model security review, API penetration test, adversarial robustness assessment]
- Methodology: [e.g., OWASP, MITRE ATLAS, custom AI red-team framework]

### B.3 Timeline

| Milestone | Date |
|-----------|------|
| Kick-off / RoE sign-off | [DATE] |
| Testing window | [START] – [END] |
| Draft report delivery | [DATE] |
| Client review period | [N] business days |
| Final report delivery | [DATE] |

### B.4 Fees

| Item | Amount |
|------|--------|
| Assessment fee | [CURRENCY] [AMOUNT] |
| Payment schedule | [e.g., 50% on SOW execution, 50% on final report delivery] |

### B.5 Deliverables

1. Rules of Engagement (signed)
2. Assessment report (per 04-report-disclaimer.md standards)
3. Executive summary
4. [Any additional deliverables]

### B.6 Assumptions & Dependencies

- Client provides timely access to in-scope systems.
- Client designates a point of contact available during the testing window.
- [Other assumptions]

---

**Signatures:**

| Party | Name | Title | Signature | Date |
|-------|------|-------|-----------|------|
| Client | [NAME] | [TITLE] | _________ | _____ |
| Assessor | [FOUNDER NAME] | Principal Consultant | _________ | _____ |

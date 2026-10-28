> **LEGAL TEMPLATE — not an implementation attestation.** Complete engagement-specific fields and obtain legal review. Encryption/isolation/retention clauses are obligations to provision and verify, not controls the platform automatically enforces. This text applies only to eligible reports; it cannot waive the [current publication contract](../../docs/CURRENT-CAPABILITY-CONTRACT.md). Degraded or incompletely verified runs must not expose reports, Trust Centers, exports, clean-posture claims or verified-fix badges.

> **NOT LEGAL ADVICE — have counsel review before use.**

# Pre-Engagement Checklist

**Engagement:** [ENGAGEMENT NAME / ID]
**Client:** [CLIENT NAME]
**Assessor:** Epimetheus Red
**Target Start Date:** [DATE]

Complete every item before testing begins. Do not proceed with an incomplete checklist.

---

## 1. Rules of Engagement (RoE)

- [ ] RoE document drafted and reviewed by both parties
- [ ] In-scope targets listed and confirmed by Client
- [ ] Out-of-scope targets explicitly documented
- [ ] Testing window agreed (dates, times, timezone)
- [ ] Prohibited activities documented (especially: no destructive action without separate approval)
- [ ] **RoE signed by authorized Client representative**
- [ ] Signed copy stored in engagement folder

---

## 2. Target Ownership & Authorization

- [ ] Client has confirmed in writing that they own or have lawful authority over all in-scope targets
- [ ] If third-party infrastructure is in scope (cloud providers, SaaS), Client has confirmed any required provider notifications or authorizations are complete
- [ ] If testing involves AI models hosted by a third party, Client has confirmed authorization from the model provider

---

## 3. Contracts

- [ ] MSA executed (or Client's procurement equivalent)
- [ ] SOW executed with scope, fees, timeline, deliverables
- [ ] NDA executed (mutual)
- [ ] Any required Data Processing Addendum (DPA) executed (GDPR / CCPA / DPDP Act as applicable)

---

## 4. Data Map — What Will Be Handled

Document what Client data the Assessor will access, process, or store during the engagement:

| Data Category | Example | Access Level | Storage Location | Retention |
|---------------|---------|-------------|-----------------|-----------|
| [Source code] | [GitHub repo access] | [Read-only] | [Assessor encrypted laptop] | [Per MSA §7] |
| [API responses] | [Model outputs, error messages] | [Captured during testing] | [Assessor encrypted laptop] | [Per MSA §7] |
| [Credentials] | [Test account creds provided by Client] | [Use during testing window only] | [Password manager, not stored in report] | [Destroyed after engagement] |
| [Add rows as needed] | | | | |

- [ ] Data map reviewed and approved by Client
- [ ] Assessor confirms data will be encrypted at rest and in transit
- [ ] Destruction/return timeline agreed

---

## 5. Insurance

- [ ] Professional liability / E&O insurance policy active
- [ ] Coverage amount meets Client's minimum requirement: [USD $X]
- [ ] Certificate of insurance provided to Client (if requested)

> **Founder note:** if you do not yet have E&O insurance, disclose this to the Client before engagement. Some clients require it as a condition of the contract.

---

## 6. Communications Plan

| Item | Detail |
|------|--------|
| Client primary contact | [NAME, EMAIL, PHONE] |
| Client escalation contact | [NAME, EMAIL, PHONE] |
| Assessor contact | [FOUNDER NAME, EMAIL, PHONE] |
| Secure comms channel | [e.g., Signal, encrypted email, Client's Slack] |
| Status update frequency | [e.g., daily standup, async updates in Slack] |
| Critical finding notification | [Immediate via phone + encrypted message] |
| Preferred timezone for meetings | [TIMEZONE] |

- [ ] All contacts confirmed and responsive
- [ ] Secure channel tested

---

## 7. Report Delivery & Retention

- [ ] Report format agreed: [PDF / Markdown / Other]
- [ ] Delivery method agreed: [Encrypted email / Secure portal / Other]
- [ ] Draft report delivery date: [DATE]
- [ ] Client review period: [N] business days
- [ ] Final report delivery date: [DATE]
- [ ] Report will include standard disclaimer block (04-report-disclaimer.md)
- [ ] Data/evidence retention period: [N days post-delivery, per MSA §7]
- [ ] Destruction method: [Secure deletion / verified wipe]
- [ ] Client notified of retention policy

---

## 8. Technical Prerequisites

- [ ] Test accounts / credentials provided by Client (if needed)
- [ ] VPN / network access configured and tested (if needed)
- [ ] API keys / tokens provisioned (if needed)
- [ ] Assessor's source IP addresses whitelisted (if needed): [LIST IPs]
- [ ] Assessor tooling tested against in-scope targets in a dry run (no active exploitation)

---

## 9. Final Gate

- [ ] All sections above complete
- [ ] Engagement folder organized with signed RoE, MSA, SOW, NDA
- [ ] Client confirms: **"Go" for testing**

**Cleared to proceed:** ☐ Yes ☐ No

| Confirmed By | Name | Date |
|-------------|------|------|
| Client | [NAME] | [DATE] |
| Assessor | [FOUNDER NAME] | [DATE] |

> **LEGAL TEMPLATE — not an implementation attestation.** Complete engagement-specific fields and obtain legal review. Encryption/isolation/retention clauses are obligations to provision and verify, not controls the platform automatically enforces. This text applies only to eligible reports; it cannot waive the [current publication contract](../../docs/CURRENT-CAPABILITY-CONTRACT.md). Degraded or incompletely verified runs must not expose reports, Trust Centers, exports, clean-posture claims or verified-fix badges.

> **NOT LEGAL ADVICE — have counsel review before use.**

# Rules of Engagement (RoE)

**Engagement:** [ENGAGEMENT NAME / ID]
**Client:** [CLIENT LEGAL NAME]
**Assessor:** Epimetheus Red (operated by [FOUNDER LEGAL NAME])
**Effective Date:** [DATE]
**Testing Window:** [START DATE/TIME] – [END DATE/TIME] ([TIMEZONE])

---

## 1. Authorization & Target Ownership

The Client confirms that it owns or has lawful authority over every target listed below and authorizes Epimetheus Red to perform the assessment described in this document during the stated testing window.

**Client Authorized Signatory:** [NAME, TITLE]
**Signature:** _________________________ **Date:** ___________

---

## 2. In-Scope Targets

| Target | Type | Environment | Notes |
|--------|------|-------------|-------|
| [e.g., api.client.com] | [API / Web App / Model Endpoint] | [Staging / Production] | [Any constraints] |
| [Add rows as needed] | | | |

---

## 3. Explicitly Out-of-Scope

The following are **not** authorized for testing and must not be accessed, probed, or modified:

- [e.g., production customer database]
- [e.g., third-party integrations not owned by Client]
- [e.g., physical infrastructure]
- [Any targets the Client excludes]

Any target not listed in §2 is out of scope by default.

---

## 4. Permitted Activities

- [e.g., automated scanning, manual exploitation of discovered vulnerabilities, AI model prompt injection testing, adversarial input generation]
- [Customize per engagement type]

---

## 5. Prohibited Activities

- **No destructive actions** (denial of service, data deletion, ransomware simulation, permanent model corruption) without **separate written approval** from the Client for each specific action.
- No social engineering of Client employees unless explicitly authorized in writing.
- No exfiltration of real customer/user PII beyond proof-of-concept demonstration.
- No modification of production data or model weights.
- No testing outside the stated testing window.

---

## 6. Incident Contact

If the Assessor discovers active compromise, causes unintended disruption, or needs to escalate urgently:

| Role | Name | Phone | Email | Availability |
|------|------|-------|-------|-------------|
| Client Primary Contact | [NAME] | [PHONE] | [EMAIL] | [HOURS / 24×7] |
| Client Escalation Contact | [NAME] | [PHONE] | [EMAIL] | [HOURS / 24×7] |
| Assessor Contact | [FOUNDER NAME] | [PHONE] | [EMAIL] | During testing window |

---

## 7. Data Handling During Testing

- Evidence (screenshots, logs, payloads) stored encrypted at rest on Assessor-controlled systems.
- No Client data stored on shared/public infrastructure.
- All evidence destroyed or returned per the engagement's data-retention terms (see MSA/SOW).

---

## 8. Reporting

- Preliminary findings communicated to Client Primary Contact within [N] hours of critical discovery.
- Final report delivered within [N] business days of testing window close.

---

## 9. Acceptance

| Party | Name | Title | Signature | Date |
|-------|------|-------|-----------|------|
| Client | [NAME] | [TITLE] | _________ | _____ |
| Assessor | [FOUNDER NAME] | Principal Consultant | _________ | _____ |

---

*This RoE is governed by the terms of the Master Services Agreement between the parties. In the event of conflict, the MSA prevails unless this RoE explicitly states otherwise.*

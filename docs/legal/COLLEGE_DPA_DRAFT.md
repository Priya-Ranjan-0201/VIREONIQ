# DRAFT — INSTITUTIONAL DATA PROCESSING AGREEMENT (COLLEGE PILOT)

> **LEGAL DISCLAIMER: DRAFT FOR COUNSEL REVIEW ONLY — NOT LEGAL ADVICE.**
> This document is an operational draft prepared for review by qualified Indian legal counsel prior to execution with any college or university. Nothing herein claims statutory compliance.

---

## 1. Parties & Purpose
- **Data Fiduciary / Institution:** `[College / University Legal Name]` ("Institution")
- **Data Processor / Platform:** `[VIREONIQ Legal Entity Name]` ("Processor")
- **Purpose:** Delivering career-preparation software (resume structure feedback, skill-gap analysis, rubric-based interview practice, and aggregate cohort readiness reporting) to consented students during the `[Pilot / Academic Year]` term.

## 2. Student Data Ownership & Aggregate-Only Default
1. **Student Ownership:** Each student retains ownership of their uploaded resumes, practice responses, and personal profile data.
2. **Aggregate-Only Institutional View:** By default, the Institution receives **de-identified, aggregate cohort analytics** (e.g., cohort completion rates, common skill gaps, NIRF/NAAC summary counts).
3. **Explicit Opt-In for Shortlists:** Individual student profiles, resumes, or scores are shared with the Institution's Placement Cell or visiting recruiters **only** where the student has given explicit, revocable consent.

## 3. Data Protection & Security Controls (Technical Draft)
- **Access & Transport:** TLS encryption in transit; HTTP-only `SameSite` session cookies; RBAC isolation between student, T&P officer, and admin views.
- **Third-Party AI Sub-Processors:** Before routing student text to external LLM APIs, Processor applies automated PII redaction (`PIIRedactor`) to strip emails, phone numbers, and government IDs, and configures enterprise zero-retention / no-training API settings where available (**human verification required before launch**).
- **Retention & Deletion:** Student accounts and uploaded files are deleted upon student self-service request (`DELETE /api/v1/auth/me`) or within `[30]` days after pilot/contract termination, excluding anonymized audit logs.

## 4. Open Questions for Legal Counsel
1. Confirm roles under India's **Digital Personal Data Protection Act, 2023 (DPDP Act)** and Rules (Institution vs. Processor as Data Fiduciary / Data Processor).
2. Confirm minimum age / verifiable parental consent requirements if any enrolled first-year or diploma student is under 18.
3. Confirm mandatory breach-notification timelines (e.g., CERT-In 6-hour incident reporting vs. DPDP Board notification).
4. Confirm indemnity, limitation of liability, and explicit **no employment / placement guarantee** clauses.

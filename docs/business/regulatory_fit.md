# R3: Regulatory Fit for Indian Colleges (NIRF, NAAC, AICTE)

> **Purpose:** Determine whether an auto-generated placement and skill-readiness report directly solves mandatory regulatory reporting pain for Indian engineering colleges.

---

## 1. Verified Reporting Requirements

### A. NIRF (National Institutional Ranking Framework) — Graduation Outcomes (GO)
Under NIRF's Engineering ranking framework (`nirfindia.org`), **Graduation Outcomes (GO)** requires 3 years of audited historical data per program (e.g., UG 4-year B.Tech):
1. **Sanctioned Intake vs. Actual Admissions**
2. **Students Graduating in Minimum Stipulated Time**
3. **Placement & Higher Studies Percentage (`GPH`)**: Number of graduating students placed vs. opted for higher studies.
4. **Median Salary (`GMS`)**: Exact **Median Salary** (in INR per annum) of placed graduates — explicitly chosen by NIRF over average salary to prevent distortion from isolated high packages.

### B. NAAC (National Assessment and Accreditation Council) — Criterion 5
Under NAAC's Revised Accreditation Framework (**Criterion 5: Student Support and Progression**):
1. **Percentage of Students Placed**: Documented institutional placement records through the T&P Cell.
2. **Progression to Higher Education**: Verified records of students admitted to M.Tech/MS/MBA/PhD (GATE, CAT, GRE, GMAT).
3. **Entrepreneurship**: Graduating students founding registered startups.
4. **DVV (Data Validation and Verification)**: NAAC requires verifiable documentary proof (offer/appointment letters, enrollment proofs) rather than marketing brochures.

### C. AICTE Mandatory Disclosures
- AICTE-approved technical institutions publish annual mandatory disclosures including intake, faculty, and placement summaries; exact portal schema fields vary by annual AICTE Approval Process Handbook (**verify latest handbook with pilot college T&P cell**).

---

## 2. Product Fit Assessment (Hypothesis to Validate in R1)
- **What VIREONIQ Can Auto-Generate (with Student Consent):**
  - Aggregate cohort placement & readiness summary structured to mirror NIRF GO fields (`Graduating Count`, `Placed Count`, `Higher Studies Count`, `Median Salary`, `Preparation Activity`).
  - Consent-gated proof tracker (students voluntarily upload anonymized/verified offer confirmation for NAAC DVV audit readiness).
  - **Honest Boundary:** VIREONIQ cannot certify or audit official university records; it exports structured, evidence-linked drafts that save T&P officers manual Excel reconciliation time.

---

## Sources
- [National Institutional Ranking Framework (NIRF)](https://www.nirfindia.org)
- [NIRF & NAAC Placement Data Overview](https://www.lineupx.com) (cross-checked against NIRF DCS template fields)

## Assumptions List
- **ASSUMPTION:** T&P officers spend significant manual effort compiling NIRF GO and NAAC Criterion 5 tables from scattered spreadsheets, making an auto-generated export a concrete buying trigger (to be confirmed in R1).

## What I Could Not Verify
- Exact current-year AICTE Approval Process Handbook table schema for placement disclosures (requires checking latest AICTE PDF with pilot college).
- Whether the pilot college already submits NIRF/NAAC data through an existing ERP.

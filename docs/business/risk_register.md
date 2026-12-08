# R6: Business, Legal, Operational & Technical Risk Register

| Risk ID | Risk Category | Description | Likelihood | Impact | Mitigation / Control | Owner |
| :--- | :--- | :--- | :---: | :---: | :--- | :--- |
| **BR-01** | **Data Breach / PII Exposure** | Unauthorized access to student resumes, phone numbers, or interview recordings. | Medium | Critical | Waves 1–2 security (HTTP-only cookies, RBAC, PII redaction choke point, encrypted storage, audit logs, aggregate-only college view by default). | Lead Eng |
| **BR-02** | **LLM Cost Spikes (Denial of Wallet)** | Heavy student usage or abuse drains API budget. | High | High | Per-user daily token caps, global daily spend cap with graceful degradation to deterministic scoring, provider kill switches (Wave 1.8). | Lead Eng |
| **BR-03** | **LLM Vendor Dependence** | Provider rate limits, price hikes, or data-retention policy changes. | Medium | Medium | Multi-provider orchestrator + deterministic non-LLM fallbacks for ATS/gap scoring; verify zero-retention Enterprise DPAs before public AI. | Founder / Eng |
| **BR-04** | **College Sales-Cycle Length** | Institutional procurement follows semester/budget cycles (3–9 months). | High | High | Start free/low-friction 1-college pilot (M1) during active placement season to build reference proof before academic budget cycles. | Founder |
| **BR-05** | **Student Mistrust** | Students distrust "AI scores" or fear college surveillance. | Medium | High | Student owns data (consent, export, delete); college sees **aggregates only** unless student opts in; every score shows basis & uncertainty. | Product / Founder |
| **BR-06** | **Privacy Regulation (DPDP / GDPR)** | Non-compliance with India's DPDP Act or GDPR (if foreign users). | Medium | High | Draft consent notices and college DPA reviewed by counsel (`docs/legal/`); age gate; self-service export & deletion; no worldwide launch until M3. | Counsel / Founder |
| **BR-07** | **Founder Student Status & University IP** | College/hostel/university IP rules claiming rights over student-built software. | Medium | Critical | **Check college/university IP policy in writing** before incorporating; keep personal/independent repo & hardware clean; sign co-founder IP assignment. | Founder / Counsel |
| **BR-08** | **False Placement Expectations** | Students or colleges interpret readiness estimates as job guarantees. | Medium | High | Never promise jobs; label all scores "Readiness estimate (heuristic)" with ranges; explicit disclaimers in Terms and UI. | Product / Counsel |

---

## Sources
- Internal risk synthesis aligned with `docs/COMPANY_BUILD_STRATEGY.md` §3 (R6) and `docs/MASTER_PLAN.md` §4.

## Assumptions List
- **ASSUMPTION:** Most Tier-2/Tier-3 college procurement cycles align with annual/semester budget approvals (to be verified in R1).

## What I Could Not Verify
- Specific IP ownership clauses in the founder's own college/university student handbook (founder must verify directly before incorporation).
- Counsel sign-off on DPDP Act applicability to student educational pilots.

# VIREONIQ — One-College Pilot Plan (Month 0 to Month 6)

> **Objective:** Prove with one real college batch (150–300 final/pre-final-year students) that VIREONIQ produces measurable preparation gains and saves Placement Cell staff hours, **without** promising job guarantees or leaking student data.

---

## 1. Timeline & Milestones

### Month 0–1: Preparation & Governance (Pre-Launch)
1. Complete **R1 Customer Discovery** (>= 30 students, >= 8 T&P officers).
2. Complete **Security Waves 0–2** from `docs/MASTER_PLAN.md` (no fake scores, safe uploads, no tokens in `localStorage`, PII redaction choke point, origin lock).
3. Obtain **written pilot agreement** with the college Placement Cell + counsel-reviewed Student Consent Notice and College DPA (`docs/legal/`).
4. Deploy single-VPS + Cloudflare stack for one college (`deploy/`).

### Month 1–3: Baseline & Active Pilot
1. Onboard **150–300 students** (explicit opt-in consent required).
2. **Record Pre-Pilot Baselines BEFORE use:**
   - Initial deterministic ATS/structure resume score.
   - Baseline mock-interview rubric score.
   - Baseline number of applications / preparation hours per week.
   - Baseline T&P officer weekly manual hours on resume/shortlist/reporting tasks.
3. Run 8–12 weeks of active usage (Resume ATS fixes, JD matching, Interview practice, T&P aggregate dashboard + NIRF/NAAC export).

### Month 3–6: Endline Measurement & Honest Report
1. Measure endline vs. baseline (and vs. a non-participating comparison group if available).
2. Track interviews and offers **only via voluntary, consented student self-report with proof**.
3. Publish [pilot_report_template.md](pilot_report_template.md) honestly — **including what failed or did not improve**.

---

## 2. Pre-Committed Pilot Success Criteria (Do Not Move Goalposts Later)
*(Exact numeric threshold `X` must be locked in `discovery.md` after R1 before Month 1 begins.)*

1. **Weekly Active Rate:** % of consented batch completing >= 1 practice/resume action per week.
2. **3x Practice Completion:** >= `X%` of enrolled students complete at least 3 rubric-scored mock interviews.
3. **Resume Quality Gain:** Median ATS/structure score delta from baseline to week 8.
4. **T&P Time Saved:** Self-reported hours/week saved by placement officers on shortlisting & reporting.
5. **NPS / Satisfaction:** Student NPS and Placement Officer NPS.
6. **Commercial Proof:** Signed LOI or paid invoice for the next academic year.

---

## Sources
- Strategy framework defined in `docs/COMPANY_BUILD_STRATEGY.md` §5.

## Assumptions List
- **ASSUMPTION:** A 150–300 student batch provides sufficient sample size to observe median score changes and real infra/LLM costs.

## What I Could Not Verify
- Numeric threshold `X%` and pilot college start date (must be set after R1 interviews and written college approval).

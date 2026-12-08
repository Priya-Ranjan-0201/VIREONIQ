# R4: Unit Economics Model & Assumptions (`unit_economics.csv`)

> **CRITICAL NOTICE:** All figures in [unit_economics.csv](unit_economics.csv) are **ASSUMPTIONS** using ranges, NOT measured production costs. Real per-student LLM and infrastructure costs must be measured during the **M1 1-College Pilot** before signing multi-year institutional contracts.

---

## 1. Cost & Revenue Range Model (INR)

| Parameter | Conservative (**ASSUMPTION**) | Base Case (**ASSUMPTION**) | Optimistic (**ASSUMPTION**) | How We Will Measure Real Value |
| :--- | :---: | :---: | :---: | :--- |
| **Annual Price / Student** | ₹150 | ₹300 | ₹500 | R5 Pricing Experiments with pilot college |
| **LLM Cost / Student / Yr** | ₹80 | ₹45 | ₹30 | Prometheus `vireoniq_llm_cost_usd_total` across M1 batch |
| **Infra Cost / Student / Yr** | ₹30 | ₹25 | ₹20 | Single VPS + R2 storage / active pilot students |
| **Support / Ops / Student / Yr** | ₹15 | ₹15 | ₹15 | Support hours logged during M1 pilot |
| **Gross Margin / Student / Yr** | **₹25 (16.7%)** | **₹215 (71.7%)** | **₹435 (87.0%)** | Recomputed post-pilot |
| **Fixed Monthly Overhead** | ₹25,000 | ₹25,000 | ₹25,000 | VPS + domain + founder basic tooling (excludes founder salary) |
| **Break-Even Students** | **~12,000** | **~1,395** | **~690** | `Fixed Annual Overhead (₹3,00,000) / Gross Margin per Student` |

---

## 2. CAC & Payback Hypothesis (B2B College Sales)
- **ASSUMPTION:** Direct founder-led college sales (in-person visits to T&P cells + pilot reference) keeps initial CAC low (travel + time), whereas enterprise field-sales later will raise CAC.
- **Target Payback:** < 12 months per college contract (to be validated in M2/M3).

---

## Sources
- [aiiqa — India EdTech Sector Analysis 2026](https://www.aiiqa.com/blogs/india-edtech-sector-analysis-2026/) (institutional B2B unit economics advantage over B2C).
- [Indian Startup Times — Superset FY25 Revenue](https://www.indianstartuptimes.com/?p=29614) (benchmark comparable for B2B college placement SaaS scale).

## Assumptions List
- **ASSUMPTION:** Every price, token cost, VPS cost, and break-even count above is an unmeasured assumption until M1 pilot telemetry is collected.
- **ASSUMPTION:** Capping per-user daily LLM tokens and routing deterministic ATS/gap checks away from LLMs keeps LLM cost <= ₹45/student/year.

## What I Could Not Verify
- Actual average tokens consumed per student per semester in real campus usage (0 pilot students onboarded yet).
- Real college procurement CAC and sales-cycle duration.

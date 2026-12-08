# VIREONIQ — FINAL MASTER PROMPT (single source of truth)

Replaces all earlier prompts (Antigravity, Online, Master, V2, Go-Live, Pre-launch Security). Keep only this file plus `VIREONIQ_FREE_DEPLOY_GUIDE.md` (human deploy steps).

## HOW TO USE
1. Commit this file to the repo as `docs/MASTER_PLAN.md` (one PR, no code).
2. Paste into Antigravity / any online agent ONLY the Kickoff below. The agent reads the plan from the repo (avoids input-size limits).

### KICKOFF (paste this)
```
You are the lead engineer on Priya-Ranjan-0201/VIREONIQ. Work online only (GitHub web/API, Actions as proof). Read docs/MASTER_PLAN.md fully and follow it exactly. Start at Wave 0. One branch and one PR per wave item. Never push to main. Stop after each PR and wait for me to merge. If any rule or gate cannot be met, stop and report instead of working around it.
```

---

## 1. RULES (apply to every task)
1. **Online only.** No local downloads. Branch `wave-N/<topic>`, one PR each, never touch `main`; the owner merges.
2. **Evidence over claims.** A gate passes only with a CI run, test, or file link. Never write "PASS" from reading code. Earlier agent reports (SECURITY_REPORT, LAUNCH_READINESS) were self-graded and partly wrong (see §2); treat them as claims to verify.
3. **Fail closed.** Missing secret, backend, or model in production → refuse to start or return a clear error. No silent mocks.
4. **Honest product.** No fabricated numbers. Every score shows basis, uncertainty, and "estimate, not a prediction". Never claim "unhackable", "compliant", "certified", or "bias-free". Legal text is DRAFT for counsel.
5. **CI never calls paid LLMs.** Use the fake provider; live evals and red-team run only in manual workflows with owner-supplied secrets.
6. **No new scope until §2 is closed.** Hidden features stay behind flags (§6).
7. **Small PRs, tests included, docs updated.** Delete dead code instead of adding to it.
8. **Secrets** never in the repo, logs, or PR text. If one is found, stop, report, and tell the owner to rotate it.
9. **Model Gate** (any ML/LLM-scored feature): baseline; leakage-safe entity/temporal split; confidence intervals; subgroup and competence checks; robustness (formatting changes, keyword stuffing); abstain when unsure; judge/label validation; model card in `docs/models/`; no untrusted pickle; tests; honest UI wording. No Model Gate pass → feature flag stays off.

## 2. VERIFIED CURRENT STATE OF `main` (checked 2026-12-08)
Done and confirmed: SlowAPI decorators (20 uses) + middleware; trusted-proxy IP module; Redis/Qdrant raise in production instead of mocking; HTTP-only auth cookies; PII redactor module; eval harness (splits, metrics, robustness, red-team, model_gate); baseline eval reports; data catalog; prod compose + nginx; CI with ruff, mypy, bandit, pytest+coverage, tsc, vitest, build; ~281 backend test functions (reports said 211: reconcile).

**Open defects (fix these first):**
| ID | Defect | Evidence |
|---|---|---|
| D1 | `python-jose` 3.5.0 (known advisory) and `passlib` 1.7.4 still pinned; 5 non-test imports of jose | requirements.txt |
| D2 | Fake-looking score remains: `placement_probability` with `overall * 0.8` fallback, still shown in UI | `services/gap_engine.py:126-128`, `GapAnalysisPage.tsx:150`, `gapApi.ts` |
| D3 | Resumes saved to local container dir `uploads/`; no storage abstraction, no encryption, no malware scan, no retention/delete job | `services/resume_service.py:12-21,109` |
| D4 | Auth store still persisted to localStorage (`vireoniq-auth`) although HTTP-only cookies exist | `frontend/src/store/authStore.ts` |
| D5 | 9 pages still contain hard-coded mock data; only 11 show a sample-data banner | frontend/src/pages |
| D6 | CSP allows `'unsafe-inline'` in `script-src` | `frontend/nginx.conf:12` |
| D7 | Security scans are non-blocking: pip-audit, npm audit, gitleaks, trivy use `continue-on-error` / `|| true` | ci.yml, security-scanners.yml |
| D8 | PII redactor used only in `llm/orchestrator.py` and `audit.py`; confirm every LLM/log/Sentry path | grep |
| D9 | Third-party `unslop/` skill folder (with its own LICENSE) vendored in repo root: clutter and license risk | `/unslop` |
| D10 | Docs inconsistent: README says HMAC-SHA256 credentials, readiness report says RS256 public-key endpoint; reports quote 211 tests vs 281 found; two reports disagree on rate limiter | docs/ |
| D11 | Known limitations: duplicate credentials router mount (`router.py` lines 33/77); overlapping services (career simulator, gap, resume parsing, credential, intervention, analytics); `judge0_mock`; simulated calendar sync; static parent digest; PlatformApiKey FK mismatch; SmartApplyTracker localStorage; SQLAlchemy 1.x annotations | KNOWN_LIMITATIONS.md |
| D12 | No trained or measured model exists beyond baselines; no real labeled eval set (only ~250 synthetic profiles) | docs/DATA_SOURCES.md, eval/ |
| D13 | License undecided; prod nginx publishes 80/443 directly (origin must accept only Cloudflare) | repo root, deploy/ |

## 3. WAVES (do in order; each item = one PR)

### Wave 0 — Housekeeping (low risk)
- 0.1 Remove `unslop/` (D9). Add `.gitignore` entries for uploads/secrets.
- 0.2 Reconcile docs (D10): one README truth table: credential signing scheme, test counts, rate-limit mechanism. Make `docs/MASTER_PLAN.md` the only plan; mark older plans superseded.
- 0.3 Remove the duplicate credentials router mount (D11) with a test that each route exists once.
- 0.4 Add `LICENSE` only after owner picks one (ask; default suggestion: Apache-2.0 for code, keep data files under their own licenses).

### Wave 1 — Security debt (blocks everything after)
- 1.1 Replace `python-jose` with `PyJWT[crypto]`; replace `passlib` with direct `argon2-cffi`. Keep RS256, dual-key rotation, and existing tokens valid during overlap. Add tests: alg-none rejected, wrong-key rejected, expired rejected, rotation works. *(Owner approval required: confirm in PR description.)*
- 1.2 Auth state (D4): persist nothing sensitive client-side; rely on HTTP-only SameSite cookie + CSRF protection for state-changing calls; add a test and a Playwright check that localStorage has no token.
- 1.3 CSP (D6): remove `'unsafe-inline'` from `script-src` (nonces or hashes); keep `frame-ancestors 'none'`, `object-src 'none'`, `base-uri 'self'`. Add HSTS at the edge. Test with Playwright console (no CSP violations).
- 1.4 Make scans blocking (D7): pip-audit, npm audit (high+), gitleaks, trivy (high/critical) fail CI; allow-list file with expiry dates and reasons for any accepted risk.
- 1.5 Upload pipeline (D3): storage interface (local-dev vs S3/R2-compatible), server-side type sniffing (magic bytes, not `content_type`), size cap, page cap, random object keys (no user filenames), encryption at rest, malware scan hook (ClamAV container optional), PDF/DOCX parsed in a resource-limited subprocess, retention + user-initiated delete + purge job, tests for polyglot, zip bomb, oversized, wrong extension.
- 1.6 Prompt-injection and hidden text: resume text goes to the LLM fenced as data; strip zero-width/white-on-white/tiny text before scoring; flag instead of obeying; red-team set (≥50 cases) incl. resume hidden instructions; output validation (schema, citations must exist in the source).
- 1.7 PII (D8): single `llm_call()` choke point for ALL LLM calls, logs, Sentry `before_send`, analytics; test that fails if any module imports an LLM SDK directly.
- 1.8 Abuse and cost: per-user and global daily LLM spend caps, per-IP limits on register/login/reset/upload, account lockout with backoff, email-verification required before LLM use, Turnstile on signup/login, kill switch tested.
- 1.9 Origin lock (D13): prod nginx accepts only Cloudflare IPs (or runs behind Cloudflare Tunnel with no public ports); DB/Redis/Qdrant never published; non-root containers, `read_only`, `cap_drop: [ALL]`, `no-new-privileges`, pinned image digests.
- 1.10 Security headers + CORS exact-origin allow-list, cookie flags (`Secure`, `HttpOnly`, `SameSite`), generic auth errors, admin routes MFA-only, audit-log tests.
- 1.11 Verify rate limiter uses Redis storage (not per-process memory) and keys on the real client IP via the trusted-proxy module; add a test with spoofed `X-Forwarded-For`.

### Wave 2 — Honesty and product truth
- 2.1 Remove `placement_probability` entirely (D2): replace with "Readiness estimate (heuristic)", a range, the evidence list, and what would change it. No `overall * 0.8` fallbacks anywhere (grep gate in CI).
- 2.2 Mock data (D5): every page either uses real API data, or is behind a flag, or shows a visible "Sample data" banner. Remove pages not on the Tier 1 list from navigation. CI check: no `MOCK_`/`DEMO_DATA` in non-flagged pages.
- 2.3 Three-valued evidence everywhere (`SUPPORTED / CONTRADICTED / UNKNOWN`); missing evidence is never scored negative.
- 2.4 Resolve D11: merge or delete overlapping services (one owner service per concept), delete `judge0_mock` from prod path, label simulated calendar/parent digest or remove them, fix FK mismatch with Alembic migration + test, move SmartApplyTracker off localStorage, finish SQLAlchemy 2 typing.
- 2.5 Copy review: no "guaranteed", "AI-certified", or "bias-free"; consent screens say what is stored, who processes it (LLM vendors), retention, and deletion path.

### Wave 3 — Quality and measurement (research-driven)
- 3.1 Real eval data: build a small, human-labeled, consented or public-licensed set (resumes ↔ JDs ↔ skills) with 2 annotators, report agreement (kappa), dedupe, and entity-level splits. Synthetic data stays labeled as synthetic.
- 3.2 Retrieval: BM25 + dense hybrid with reranker; report nDCG/MRR/recall with CIs against the existing baselines in `docs/evals/`; add multilingual (Hindi + at least 2 other Indian languages) and measure the drop.
- 3.3 Robustness: formatting-invariance (same resume in 5 layouts → score spread), keyword-stuffing resistance, matched-pair audit (name/gender/college swap) with reported gaps and a plain-language limit statement. Publish results; do not claim fairness.
- 3.4 LLM judge validation: agreement with humans on ≥100 items before using any judge for gating; position/verbosity bias checks.
- 3.5 RAG coach: citation integrity (every claim maps to a retrieved passage, verified by a check), abstain when retrieval is weak, refusal behavior tested.
- 3.6 Only if 3.1 data exists: train a small, interpretable ranker/calibrator (e.g., gradient boosting or logistic) with MLflow tracking, calibration curves, model card, safe export (ONNX/skops, no pickle), A/B shadow mode before it affects users. Training is optional and flagged; never block launch on it.
- 3.7 Observability: Prometheus metrics, SLOs, structured logs (redacted), Sentry, tracing, Locust load test with a written capacity number.

### Wave 4 — Deployment (see Free Deploy Guide for human steps)
- 4.1 `deploy/` runbook matches reality: one-command bring-up on a single small VPS, health checks, `rollback.sh`, `smoke_test.py` run post-deploy.
- 4.2 Backups: encrypted Postgres dumps off-box (R2), monthly restore test documented with timing; Mongo/Qdrant snapshot plan.
- 4.3 Staging environment mirrors prod; release by tag; migrations run with a rollback plan; zero default credentials; seed scripts refuse production.
- 4.4 Frontend on Cloudflare Pages with `VITE_API_URL` set to the API domain; API behind Cloudflare (proxy or Tunnel); WAF + rate rules; DNSSEC; SPF/DKIM/DMARC; `security.txt`; status page.
- 4.5 Incident runbook: key rotation, kill switches, breach notification steps, contact, on-call (owner), and a tabletop drill.

### Wave 5 — Staged launch
- Stage 1 Canary (owner + ≤10 testers, `INVITE_ONLY_SIGNUP=True`).
- Stage 2 Invite-only beta (≤200 users) once Launch Gates below pass and human tasks in `docs/LAUNCH_HUMAN_TASKS.md` for this stage are done.
- Stage 3 Public beta only after: independent security test or a documented self-test with fixes, legal review done, spend caps live, support inbox staffed.
- Each stage needs a written go/no-go note with evidence links and a rollback trigger (error rate, cost, abuse, any data incident).

## 4. LAUNCH GATES (single list; each needs an evidence link)
**Security** G1 no secrets in repo/history (gitleaks blocking) · G2 deps clean or time-boxed exceptions · G3 JWT/password libs replaced, tests · G4 no token in localStorage · G5 strict CSP without `unsafe-inline` · G6 rate limits verified with spoofed-IP test · G7 uploads safe (sniff, scan, encrypt, delete) · G8 prompt-injection red-team passes · G9 PII choke point enforced by test · G10 origin locked to edge · G11 backups restored in a drill · G12 admin MFA + audit log · G13 kill switches work.
**Honesty** G14 no fabricated scores (grep gate) · G15 every page real or labeled sample · G16 copy review done · G17 uncertainty and basis shown on every score.
**Quality** G18 eval numbers with CIs published · G19 robustness and matched-pair results published · G20 citation integrity ≥ target set by owner · G21 load test meets stated capacity · G22 CI green on main, blocking scanners.
**Legal/Ops (human)** G23 privacy policy/terms reviewed by counsel; DPDP (India), GDPR/EU AI Act position documented · G24 grievance/DPO contact and deletion flow work · G25 LLM vendor DPAs and data-retention settings confirmed · G26 support + incident contact live · G27 minimum age stated and enforced; no minors features until counsel approves.

## 5. OWNER DECISIONS (agent must ask once, then record in `docs/DECISIONS.md`)
License · approve JWT/password library swap · minimum age/minors · compute target (VPS size/provider) · LLM provider and monthly spend cap · launch tiers · whether to pursue Wave 3.6 training.

## 6. FEATURE TIERS
- **Tier 1 (public beta):** resume parse + ATS check, JD match, interview practice, honest readiness estimate, RAG coach with citations.
- **Tier 2 (invite-only):** career simulator, gap analysis detail, credentials, parent/mentor sharing (after G27).
- **Tier 3 (flag OFF, not in nav):** recruiter tools, psychometrics, community/employer reviews, developer platform, earn-to-learn/P2P, anything with unfixed D5/D11.

## 7. WHAT THE OWNER MUST DO (the agent cannot)
Merge PRs · supply secrets (never in chat) · buy domain and set DNS · open provider accounts · counsel review · LLM vendor settings · decide §5 · run the pre-live checklist in the Deploy Guide.

## 8. REPORTING FORMAT (end of every PR)
`What changed` · `Evidence (CI run / test names / file links)` · `Gates touched (pass/fail/not yet)` · `Risks and what I did not verify` · `Next item`. If anything is unverified, say so plainly.

## 9. NON-GOALS
No claim of being unhackable; no hiring-decision automation; no scraping of personal data; no unverified legal assertions; no free-tier hosting of real user PII at scale (use the small paid VPS path in the Deploy Guide).

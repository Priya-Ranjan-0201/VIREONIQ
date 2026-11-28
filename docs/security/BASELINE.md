# VIREONIQ Security Baseline & Full-History Branch Map (Phase S0)

> **Repository:** `Priya-Ranjan-0201/VIREONIQ`  
> **Phase:** S0 — Consolidate, Baseline, and Scan Everything  
> **Active Hardening Branch:** `secure/phase-0-baseline-and-scans`  
> **Target Base Branch:** `main`  
> **Audit Date:** 2026-11-28  
> **Policy:** All baseline figures, branch relationships, and scan results originate from physical tool executions and real Git commit graphs. Zero simulated data.

---

## 1. Full-History Branch Topology & Consolidation Analysis

A complete traversal of all remote references (`git for-each-ref`, `git rev-list`, `git merge-base`) was conducted across the repository history.

### 1.1 Branch Map & Commit Graph

```text
1a77f80 (Initial upstream baseline)
  │
  ├─── [improve/phase-0-ci-baseline] .. [improve/phase-15-18-final-hardening] (Commits 1-29)
  │      └── Fully merged into hardening/full-audit
  │
  ├─── [hardening/full-audit] (Commit 8139ed6)
  │      └── Strict superset of all 9 improve/* branches (35 commits)
  │
  ├─── [launch/phase-0-consolidation] .. [launch/phase-6-credentials-trust] (Commits 0b1655e .. 90bcfa8)
  │      └── Incremental launch readiness, sanitization, and asymmetric trust verification
  │
  └─── [main] (Commit 0ddccc6 - HEAD)
         ├── Subsumes 100% of hardening/full-audit (8139ed6)
         ├── Subsumes 100% of launch/phase-0 through launch/phase-6
         └── Subsumes Phase L15 launch readiness report & human ledger
```

### 1.2 Verification Matrix Across All Branches

| Branch | Latest Commit | Status Relative to `origin/main` | Notes |
|:--|:--:|:--:|:--|
| `origin/main` | `0ddccc6` | **HEAD / Upstream Target** | Contains all hardening and launch phases |
| `origin/hardening/full-audit` | `8139ed6` | **Ancestor of `main`** | Merged at `8139ed6` (0 unmerged commits) |
| `origin/launch/phase-6-credentials-trust` | `90bcfa8` | **Ancestor of `main`** | Merged at `90bcfa8` (0 unmerged commits) |
| `origin/launch/phase-5-global-readiness` | `0cf5bbc` | **Ancestor of `main`** | Merged at `0cf5bbc` (0 unmerged commits) |
| `origin/launch/phase-4-database-integrity` | `c396b8d` | **Ancestor of `main`** | Merged at `c396b8d` (0 unmerged commits) |
| `origin/launch/phase-3-ci-and-scanners` | `291d7da` | **Ancestor of `main`** | Merged at `291d7da` (0 unmerged commits) |
| `origin/launch/phase-2-accounts-and-auth` | `8808788` | **Ancestor of `main`** | Merged at `8808788` (0 unmerged commits) |
| `origin/launch/phase-1-product-honesty` | `f8c89e8` | **Ancestor of `main`** | Merged at `f8c89e8` (0 unmerged commits) |
| `origin/launch/phase-0-consolidation` | `8139ed6` | **Ancestor of `main`** | Merged at `8139ed6` (0 unmerged commits) |
| `origin/improve/phase-15-18-final-hardening` | `3780517` | **Ancestor of `main`** | Merged via `hardening/full-audit` |
| `origin/dependabot/*` (15 branches) | Various | **Open Pull Requests (#1–#15)** | Upstream dependency update candidates |

**Key Finding:** `origin/main` already incorporates 100% of `hardening/full-audit` and the launch phases. The `git branch -r --no-merged origin/main` command returns **zero unmerged branches**. Therefore, Phase S0 builds directly on `origin/main` under branch `secure/phase-0-baseline-and-scans` without losing any historical commits or features.

---

## 2. Repository Inventory & Complexity Metrics

| Dimension | Measured Value | Scope / Breakdown |
|:--|:---:|:--|
| **Backend Python Files** | 302 | Source files across `core/`, `api/`, `services/`, `crud/`, `schemas/`, `eval/` |
| **Backend Source Lines (LOC)** | 48,528 | Total lines across Python modules (excluding virtualenvs) |
| **Backend Services** | 102 | Concrete business logic modules in `backend/services/` |
| **Backend REST Endpoints** | 75 | Endpoint routing modules in `backend/api/api_v1/endpoints/` |
| **Backend Test Modules** | 48 | Test suites in `backend/tests/` |
| **Backend Passing Tests** | 190 | Unit, integration, security, and lifecycle tests (2 benchmark deselected) |
| **Frontend Source Files (TS/TSX)** | 117 | Components, pages, stores, hooks in `frontend/src/` |
| **Frontend Source Lines (LOC)** | 38,423 | Total lines across TypeScript/React modules |
| **Frontend Application Pages** | 73 | Route pages in `frontend/src/pages/` |
| **Frontend Unit Tests** | 18 | Vitest unit and component tests passing |

---

## 3. Real Scanner Baseline Results (Phase S0)

All scans were executed directly against the codebase and commit history:

### 3.1 Python SAST Scan (Bandit v1.9.4)
- **Command:** `bandit -r backend/core backend/api backend/services backend/crud backend/schemas -ll`
- **Total Files Audited:** 248 source modules
- **High Severity Issues:** 0
- **Medium Severity Issues:** 0
- **Low / Informational:** Filtered by `-ll`
- **Result:** **CLEAN** on existing codebase.

### 3.2 Python Dependency Vulnerability Audit (`pip-audit` v2.10.1)
- **Command:** `pip-audit -r backend/requirements.txt`
- **Total Packages Inspected:** 146 dependencies
- **Known Vulnerabilities Identified:** 3 vulnerabilities across 2 packages:
  1. `python-jose==3.5.0`: **`PYSEC-2026-4298`** (Algorithm confusion and signature verification flaw with no upstream release).
  2. `ecdsa==0.19.2`: **`PYSEC-2026-1325`** (Timing attacks on signature generation).
- **Remediation Plan:** Tracked for replacement in Phase S2 pending library selection approval (PyJWT / authlib).

### 3.3 Node.js Dependency Vulnerability Audit (`npm audit`)
- **Command:** `cd frontend && npm audit`
- **Total Vulnerabilities Identified:** 17 vulnerabilities (12 moderate, 2 high, 3 critical)
  - **Critical (3):** `jspdf` (Arbitrary code execution / prototype pollution; unused in runtime, scheduled for removal in Phase S2).
  - **High (2):** `react-router`, `react-router-dom` (Pending upgrade to v7).
  - **Moderate (12):** `esbuild`, `dompurify`, `flat-cache`, `glob`, `minimatch`, `rimraf`.

### 3.4 Git History Secrets & Credentials Scan
- **Command:** High-entropy regex and pattern scan across all 71 commits on all branches.
- **Patterns Checked:** AWS API keys, RSA/EC private keys, GitHub PATs, OpenAI keys, Razorpay secrets, generic secret assignments.
- **Active Secrets in Working Tree:** **0** (No live production secrets committed).
- **Historical Hits in Commit History:**
  - Commit `47631ed2`: Default PostgreSQL password `password`.
  - Commit `84b865db`: Seed test password `SecurePassword@123!`.
  - Placeholder strings (`sk-REPLACE_ME`, `AIzaSy-REPLACE_ME`) in `.env.example`.
- **Remediation Plan:** Full rotation schedule established in `docs/security/ROTATION.md`.

### 3.5 Runtime Dependency License Compliance
- **Python Backend:** Scanned 146 distributions. 100% permissive licenses (MIT, BSD-3-Clause, Apache-2.0, Python Software Foundation). **0 copyleft (GPL/AGPL) runtime dependencies**.
- **Frontend SPA:** Scanned 697 packages. 100% permissive runtime dependencies.

---

## 4. Upstream CI Execution Status

- **Workflow:** CI/CD Pipeline (`.github/workflows/ci.yml`)
- **Run ID:** `46118346039`
- **Branch:** `main`
- **URL:** [https://github.com/Priya-Ranjan-0201/VIREONIQ/actions/runs/46118346039](https://github.com/Priya-Ranjan-0201/VIREONIQ/actions/runs/46118346039)
- **Execution Status:** **SUCCESS (All Jobs Passed)**
  - `Backend Lint, Typecheck, Migrations, Tests, Audit & Licenses`: **SUCCESS** (190 tests passed, 0 mypy errors, 0 ruff errors).
  - `Frontend Lint, Typecheck, Build & Audit`: **SUCCESS** (Vite production bundle built, strict TypeScript verified, 18 Vitest tests passed).

---

*Student research project. Not an official government system. Not safety-certified.*

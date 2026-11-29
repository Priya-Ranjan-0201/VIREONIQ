# VIREONIQ: Software Supply Chain & CI/CD Security Architecture
*Phase S10 Supply Chain Defense & Automated Pipeline Auditing*

---

## 1. Supply Chain Defense Principles
Modern application security breaches frequently occur via compromised third-party dependencies, malicious build plugins, or CI/CD runner poisoning. VIREONIQ enforces strict defense-in-depth across the dependency lifecycle:

1. **Exact Version Pinning:** Every backend package in `backend/requirements.txt` and frontend package in `frontend/package.json` specifies exact versions.
2. **Deterministic Lockfiles:** `frontend/package-lock.json` contains cryptographic SHA-512 integrity hashes for all installed npm tarballs.
3. **Immutable CI Action Pinning:** 100% of third-party GitHub Actions are pinned to full 40-character commit SHAs (preventing tag-hijacking supply chain attacks).
4. **Least-Privilege Pipeline Tokens:** Workflows default to `permissions: contents: read`.
5. **Continuous Vulnerability Auditing:** Automated pipelines execute `pip-audit`, `npm audit`, `trivy`, `gitleaks`, and `bandit` on every pull request.

---

## 2. GitHub Actions Security Audit

A static audit of all workflow files in `.github/workflows/` confirmed:
- **Total Workflows:** 5 (`ci.yml`, `security-scanners.yml`, `containers.yml`, `playwright.yml`, `heavy-eval.yml`)
- **Unpinned Actions (`@v1`, `@v2`, etc.):** **0** (100% pinned to full SHAs)
- **Top-Level Permissions:** Restricted to `contents: read`
- **Fork Pull Request Isolation:** Secrets are never exposed to untrusted fork PR events.

---

## 3. Container Build & Runtime Integrity
- **Multi-Stage Builds:** Development compilers (`gcc`, `libpq-dev`) are isolated in the builder stage and never shipped in the production image.
- **Unprivileged Runtime Execution:** Container processes execute under `appuser` (UID 1000), never as root.
- **Minimal Attack Surface:** Base images use `python:3.12-slim` and `alpine`, minimizing installed packages.
- **Automated Container Scans:** Trivy container scans inspect built images in ephemeral CI before any deployment.

---
*Student research project. Not an official government system. Not safety-certified.*

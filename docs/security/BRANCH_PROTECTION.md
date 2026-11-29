# VIREONIQ: GitHub Branch Protection & Repository Hardening Runbook
*Phase S10 CI/CD & Supply Chain Security Specification*

---

## 1. Overview & Policy Objective
In compliance with Rule A2.2 and Rule A2.6, no code may ever be pushed directly to the `main` branch. All production changes must land through peer-reviewed pull requests with passing CI verification.

---

## 2. Recommended Branch Protection Rules for `main`

Navigate to: **GitHub Repo Settings → Branches → Add Branch Protection Rule**  
**Branch name pattern:** `main`

| Setting | Recommended Value | Security Justification |
| :--- | :--- | :--- |
| **Require a pull request before merging** | **Checked** | Prevents direct, unreviewed code pushes to production. |
| **Require approvals** | **1 minimum** (2 recommended for production) | Enforces human oversight on every code change. |
| **Dismiss stale pull request approvals when new commits are pushed** | **Checked** | Re-triggers review requirement if an author pushes additional changes after an initial approval. |
| **Require review from Code Owners** | **Checked** (via `.github/CODEOWNERS`) | Ensures critical security and DB migrations are reviewed by domain leads. |
| **Require status checks to pass before merging** | **Checked** | Blocks merge until all automated test and scanner suites are green. |
| **Required Status Checks:** | • `Backend Lint, Typecheck, Tests` (ci.yml)<br>• `Frontend Lint, Build & Tests` (ci.yml)<br>• `Trivy Vulnerability Scan` (security-scanners.yml)<br>• `Gitleaks Secrets Scan` (security-scanners.yml)<br>• `Bandit SAST Scan` (security-scanners.yml) | Defense-in-depth gatekeeping. |
| **Require branches to be up to date before merging** | **Checked** | Guarantees test results reflect integration with current `main` HEAD. |
| **Require conversation resolution before merging** | **Checked** | Ensures all review comments and security questions are explicitly answered. |
| **Require signed commits** | **Checked** | Cryptographically verifies author identity using GPG or SSH keys. |
| **Require linear history** | **Checked** (Squash or Rebase only) | Preserves clean, auditable, bisectable git history. |
| **Do not allow bypassing the above settings** | **Checked** (Enforce for Admins) | Prevents repository administrators from accidentally pushing unreviewed code. |
| **Restrict who can push to matching branches** | **Checked** (No direct pushers) | Only GitHub Actions CI merge automation may push to `main`. |
| **Allow force pushes** | **Unchecked / Disabled** | Prevents rewriting public commit history. |
| **Allow deletions** | **Unchecked / Disabled** | Prevents accidental deletion of the `main` branch. |

---

## 3. GitHub Actions Workflow Permissions

All workflows in `.github/workflows/` enforce the principle of least privilege:
```yaml
permissions:
  contents: read
```
- Individual jobs declare higher permissions (e.g. `pull-requests: write` or `security-events: write`) only when strictly necessary.
- Fork pull requests are isolated (`pull_request` trigger does not expose repository secrets).
- Third-party GitHub Actions are pinned to immutable 40-character commit SHAs.

---
*Student research project. Not an official government system. Not safety-certified.*

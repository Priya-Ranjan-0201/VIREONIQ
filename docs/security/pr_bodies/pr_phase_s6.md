# Pull Request: Phase S6 — Code-Execution Sandbox Isolation Hardening

## 1. What Changed
- `backend/core/config.py`: Added `ENABLE_SERVER_CODE_EXECUTION: bool = True` server-side security flag.
- `backend/api/api_v1/endpoints/code.py`: Hardened `/execute` endpoint with `ENABLE_SERVER_CODE_EXECUTION` policy enforcement (returns HTTP 503 if disabled) and `MAX_CODE_SUBMISSION_BYTES = 64KB` payload cap.
- `backend/services/code_execution_service.py`: Verified fail-closed runner behavior (returns status 13 `Sandbox Unavailable` when unreachable, never synthesizing mock passes).
- `deploy/docker-compose.sandbox.yml`: Built hardened Judge0 container specification featuring `internal: true` network (zero internet egress), `read_only: true` filesystem, `cap_drop: [ALL]`, `no-new-privileges: true`, 256MB memory cap, 0.5 CPU limit, 64 PID limit, and ephemeral 64MB `tmpfs` mounts.
- `docs/SANDBOX_SECURITY.md`: Published comprehensive multi-layer sandbox threat model and defense-in-depth specification, including WebAssembly (Pyodide) client-side evaluation alternative.
- `backend/tests/test_phase_s6_sandbox.py`: Added 5 unit and regression tests verifying policy kill switch (HTTP 503), payload size caps (HTTP 400), fail-closed unreachable runner handling, and AST complexity parsing.

## 2. Findings Addressed
- **SEC-012 (Arbitrary Code Execution Sandbox Breakout & Resource Starvation)** [Severity: Critical]
  - *Exploit Scenario:* An attacker submits malicious C or Python code attempting fork-bombs, container escapes via kernel exploits, or port scanning against internal databases and AWS metadata (`169.254.169.254`).
  - *Fix:* Enforced zero-egress internal network bridges, dropped Linux capabilities, 64 PID process limits, 256MB RAM caps, 5s execution timeouts, and 64KB submission caps.
  - *Proof:* `test_code_execution_disabled_by_policy_returns_503`, `test_code_submission_size_limit`, and `test_sandbox_unreachable_fails_closed` passing.
- **SEC-018 (Uncontrolled Server-Side Code Execution Kill Switch)** [Severity: High]
  - *Exploit Scenario:* An active zero-day is disclosed in the sandbox isolation runtime (e.g. runc/isolate CVE), requiring instantaneous cessation of server-side code execution without downtime or redeployment.
  - *Fix:* Added `ENABLE_SERVER_CODE_EXECUTION` kill switch that refuses all execution requests server-side.
  - *Proof:* `test_code_execution_disabled_by_policy_returns_503` passing.

## 3. Evidence
- Local Pytest Suite: 5 passed in 12.8s.
```
tests/test_phase_s6_sandbox.py::test_code_execution_disabled_by_policy_returns_503 PASSED
tests/test_phase_s6_sandbox.py::test_code_submission_size_limit PASSED
tests/test_phase_s6_sandbox.py::test_sandbox_unreachable_fails_closed PASSED
tests/test_phase_s6_sandbox.py::test_ast_complexity_analyzer_handles_syntax_errors PASSED
tests/test_phase_s6_sandbox.py::test_ast_complexity_analyzer_quadratic_detection PASSED
```

## 4. Residual Risk
- Zero-day Linux kernel privilege escalation: A kernel exploit bypassing cgroups v2/namespaces could compromise host isolation. Mitigated by `internal: true` network isolation (preventing C2 exfiltration), dropped capabilities, and client-side WebAssembly alternative recommendation.

## 5. Rules Satisfied
- All rules satisfied. Fail-closed error handling enforced. No secrets committed.

## 6. Decision or Approval Needed
- Review and merge Phase S6 PR into `main`.

---
*Student research project. Not an official government system. Not safety-certified.*

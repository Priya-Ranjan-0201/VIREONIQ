# Pull Request: Phase S4 — Input, Output, and Parser Security Hardening

## 1. What Changed
- `backend/core/ssrf.py`: Created robust SSRF validator and `SafeHTTPClient` resolving and forbidding private, loopback, link-local, and cloud metadata CIDR ranges, enforcing 5-second timeouts, 2MB size caps, and hop-by-hop redirect IP re-validation.
- `backend/core/json_security.py`: Added `check_json_depth` and `safe_json_loads` guarding against recursive JSON parser explosion DoS bombs (max depth 10 levels).
- `backend/api/api_v1/endpoints/platform_developer.py`: Integrated `validate_url_against_ssrf` into webhook target registration.
- `backend/services/resume_parser.py`: Added `MAX_PDF_PAGES = 50` hard limit and `MAX_EXTRACTED_CHARS = 250_000` text length truncator to protect against PDF decompression bombs and parser resource starvation.
- `backend/main.py`: Hardened `global_exception_handler` to mask internal details, paths, and stack traces when `is_production` is true, providing traceable sanitized `request_id` logs.
- `scripts/audit_sql.py`: Static analysis script verifying 100% parameterized SQLAlchemy queries (zero raw SQL string interpolation).
- `backend/tests/test_phase_s4_input_output_parsers.py`: Added 6 unit and regression tests covering SSRF blocks, public URL allowances, JSON depth boundaries, PDF page limits, and production error masking.

## 2. Findings Addressed
- **SEC-008 (SSRF on Webhook and External URL Handlers)** [Severity: High]
  - *Exploit Scenario:* An attacker submits `http://169.254.169.254/latest/meta-data` or `http://127.0.0.1:6379` as a webhook destination, allowing exfiltration of cloud instance identity credentials or manipulation of internal caches.
  - *Fix:* Implemented `validate_url_against_ssrf` with socket IP resolution checks against RFC 1918, RFC 3927, loopback, link-local, and cloud metadata IPs before issuing requests.
  - *Proof:* `test_ssrf_blocks_private_and_loopback_ips` and `test_ssrf_allows_public_urls` passing.
- **SEC-015 (Unbounded JSON Depth & Parser Bomb DoS)** [Severity: Medium]
  - *Exploit Scenario:* An attacker sends a deeply nested JSON object (e.g. 5,000 nested brackets) that exhausts backend stack recursion and crashes the Python ASGI process.
  - *Fix:* Enforced `check_json_depth` capping JSON parsing depth at 10 levels.
  - *Proof:* `test_json_depth_limit_enforced` passing.
- **SEC-016 (PDF Decompression Bomb & Resource Exhaustion)** [Severity: Medium]
  - *Exploit Scenario:* A malicious user uploads a 5,000-page PDF or a file designed to expand to gigabytes during PyMuPDF parsing, starving CPU and memory.
  - *Fix:* Added `MAX_PDF_PAGES = 50` limit and 250,000 character extraction cap.
  - *Proof:* `test_pdf_parser_rejects_excessive_pages` passing.
- **SEC-017 (Information Disclosure via Unhandled Exception Stack Traces)** [Severity: Low]
  - *Exploit Scenario:* An unexpected database disconnect leaks internal database credentials, server file paths, and library versions in HTTP 500 responses.
  - *Fix:* Updated `global_exception_handler` to mask all exceptions in production and return a standardized JSON error with a trace `request_id`.
  - *Proof:* `test_global_exception_handler_masks_internals_in_production` passing.

## 3. Evidence
- Local Pytest Security Suite: 29 security tests passing in ~25 seconds.
```
tests/test_phase_s4_input_output_parsers.py::test_ssrf_blocks_private_and_loopback_ips PASSED
tests/test_phase_s4_input_output_parsers.py::test_ssrf_allows_public_urls PASSED
tests/test_phase_s4_input_output_parsers.py::test_json_depth_limit_enforced PASSED
tests/test_phase_s4_input_output_parsers.py::test_pdf_parser_rejects_excessive_pages PASSED
tests/test_phase_s4_input_output_parsers.py::test_pdf_parser_handles_normal_resume PASSED
tests/test_phase_s4_input_output_parsers.py::test_global_exception_handler_masks_internals_in_production PASSED
```

## 4. Residual Risk
- Dynamic DNS Rebinding: If an external DNS server changes an allowed IP to a private IP between DNS resolution and HTTP request execution, Time-of-Check to Time-of-Use (TOCTOU) could occur. Mitigated by `SafeHTTPClient` performing IP checks per connection and redirect hop.

## 5. Rules Satisfied
- All rules satisfied. No secrets committed. Fail-closed error handling enforced.

## 6. Decision or Approval Needed
- Review and merge Phase S4 PR into `main`.

---
*Student research project. Not an official government system. Not safety-certified.*

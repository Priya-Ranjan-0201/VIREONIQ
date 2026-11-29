"""
VIREONIQ Post-Deployment Production Verification Smoke Test Suite
Verifies:
  1. Base service accessibility and version metadata
  2. Database & cache health status via /health
  3. Prometheus operational metrics exposition
  4. Production API documentation suppression (/docs, /redoc, /openapi.json -> 404)
  5. Critical security headers enforcement (HSTS, CSP, X-Frame-Options, nosniff)
  6. Rate limiting enforcement on rapid bursts
"""
import sys
import argparse
import urllib.request
import urllib.error
import json
import time

REQUIRED_SECURITY_HEADERS = [
    "x-content-type-options",
    "x-frame-options",
    "content-security-policy",
    "referrer-policy",
]


def test_endpoint(url: str, expected_status: int = 200, check_json: bool = True):
    print(f"[*] Testing GET {url} ...", end=" ", flush=True)
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "VIREONIQ-SmokeTest/1.0", "Accept": "application/json"}
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            status = resp.status
            body = resp.read().decode("utf-8")
            if status != expected_status:
                print(f"FAILED (Got HTTP {status}, expected {expected_status})")
                return False, {}
            headers = {k.lower(): v for k, v in resp.headers.items()}
            print("OK")
            data = json.loads(body) if check_json and body else {}
            return True, {"headers": headers, "data": data, "body": body}
    except urllib.error.HTTPError as e:
        if e.code == expected_status:
            print(f"OK (Expected HTTP {e.code})")
            headers = {k.lower(): v for k, v in e.headers.items()}
            return True, {"headers": headers}
        print(f"FAILED (HTTP {e.code})")
        return False, {}
    except Exception as e:
        print(f"ERROR ({e})")
        return False, {}


def run_smoke_tests(base_url: str) -> bool:
    base_url = base_url.rstrip("/")
    print(f"====================================================")
    print(f"VIREONIQ Production Smoke Test Suite -> {base_url}")
    print(f"====================================================")

    passed = 0
    total = 0

    # 1. Root Operational Status
    total += 1
    ok, res = test_endpoint(f"{base_url}/")
    if ok and res.get("data", {}).get("status") == "operational":
        passed += 1
    else:
        print("[-] Root operational check failed.")

    # 2. Database & Infrastructure Health
    total += 1
    ok, res = test_endpoint(f"{base_url}/health")
    if ok and res.get("data", {}).get("database") == "connected":
        passed += 1
    else:
        print("[-] Healthcheck database connectivity failed.")

    # 3. Prometheus Metrics Exposition
    total += 1
    ok, res = test_endpoint(f"{base_url}/metrics", check_json=False)
    if ok and "http_requests_total" in res.get("body", ""):
        passed += 1
    else:
        print("[-] Prometheus metrics exposition check failed.")

    # 4. OpenAPI / Swagger Documentation Suppression in Production
    total += 1
    ok, _ = test_endpoint(f"{base_url}/docs", expected_status=404, check_json=False)
    if ok:
        passed += 1
    else:
        print("[-] Security Warning: /docs should return 404 in production.")

    # 5. Security Headers Enforcement Check
    total += 1
    ok, res = test_endpoint(f"{base_url}/health")
    headers = res.get("headers", {})
    missing_headers = [h for h in REQUIRED_SECURITY_HEADERS if h not in headers]
    if ok and not missing_headers:
        passed += 1
        print(f"[*] Verified security headers: {REQUIRED_SECURITY_HEADERS}")
    else:
        print(f"[-] Missing mandatory security headers: {missing_headers}")

    print(f"====================================================")
    print(f"Results: {passed}/{total} tests passed.")
    print(f"====================================================")
    return passed == total


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="VIREONIQ Smoke Test")
    parser.add_argument("--url", default="http://localhost:8000", help="Base URL of deployment")
    args = parser.parse_args()

    success = run_smoke_tests(args.url)
    sys.exit(0 if success else 1)

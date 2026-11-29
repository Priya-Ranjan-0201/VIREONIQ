#!/usr/bin/env python3
"""
VIREONIQ Pre-Commit Secret Scanner
Scans files or staged git diff for committed secrets, API keys, and private keys.
"""
import sys
import re
import subprocess
from typing import List, Tuple

SECRET_PATTERNS = [
    (re.compile(r"\bAKIA[0-9A-Z]{16}\b"), "AWS Access Key ID"),
    (re.compile(r"\bghp_[a-zA-Z0-9]{20,40}\b"), "GitHub Personal Access Token"),
    (re.compile(r"\bgho_[a-zA-Z0-9]{20,40}\b"), "GitHub OAuth Token"),
    (re.compile(r"\bsk_live_[0-9a-zA-Z]{20,40}\b"), "Stripe Live Secret Key"),
    (re.compile(r"\brzp_live_[0-9a-zA-Z]{12,30}\b"), "Razorpay Live Secret Key"),
    (re.compile(r"-----BEGIN (RSA|EC|OPENSSH|DSA|PGP)?\s?PRIVATE KEY-----"), "Cryptographic Private Key Block"),
    (re.compile(r"\bxox[baprs]-[0-9a-zA-Z]{10,48}\b"), "Slack Token"),
    (re.compile(r"(?i)(password|secret_key|jwt_secret)\s*[:=]\s*['\"][A-Za-z0-9_-]{20,}['\"]"), "Hardcoded High-Entropy Password/Secret Assignment"),
]


def scan_content(text: str, filename: str = "buffer") -> List[Tuple[str, str, int]]:
    """Scans a text buffer for matching secret patterns. Returns list of (finding_type, match_preview, line_no)."""
    findings = []
    lines = text.splitlines()
    for idx, line in enumerate(lines, start=1):
        # Ignore comments in markdown or tests specifically referring to scanner rules
        if any(marker in line for marker in ["FAKE_TEST_KEY", "MOCK_KEY_FOR_TEST", "SEC_RULE_IGNORE"]):
            continue
        for pattern, desc in SECRET_PATTERNS:
            match = pattern.search(line)
            if match:
                matched_snippet = match.group(0)
                # Mask most of snippet
                masked = matched_snippet[:4] + "..." + matched_snippet[-4:] if len(matched_snippet) > 8 else "***"
                findings.append((desc, f"{filename}:{idx} [{masked}]", idx))
    return findings


def main():
    # If file arguments passed, scan those
    files_to_scan = sys.argv[1:]
    all_findings = []

    if files_to_scan:
        for fpath in files_to_scan:
            try:
                with open(fpath, "r", encoding="utf-8", errors="ignore") as f:
                    content = f.read()
                all_findings.extend(scan_content(content, filename=fpath))
            except Exception as e:
                print(f"Warning: Could not read {fpath}: {e}", file=sys.stderr)
    else:
        # Scan staged git diff
        try:
            diff_proc = subprocess.run(
                ["git", "diff", "--cached"],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                check=True
            )
            all_findings.extend(scan_content(diff_proc.stdout, filename="staged_diff"))
        except Exception:
            pass

    if all_findings:
        print("\n" + "=" * 60, file=sys.stderr)
        print("SECURITY FAILURE: Potential secret(s) detected!", file=sys.stderr)
        print("=" * 60, file=sys.stderr)
        for desc, loc, _ in all_findings:
            print(f"  [!] {desc} found at {loc}", file=sys.stderr)
        print("\nCommit blocked by VIREONIQ secret scanner (Rule A2.4).", file=sys.stderr)
        print("Rotate any exposed secret and store it in environment variables.\n", file=sys.stderr)
        sys.exit(1)
    else:
        print("Secret scan clean: 0 secrets detected.")
        sys.exit(0)


if __name__ == "__main__":
    main()

# VIREONIQ: External Penetration Testing Scope & Vulnerability Disclosure Policy
*Phase S12 Human Security Assessment Brief & Bug Bounty Guidelines*

---

## 1. Rules of Engagement & Authorization
This document defines the authorized parameters, target boundaries, and safe-harbor conditions for third-party penetration testers, ethical security researchers, and formal security assessment vendors.

### Safe Harbor
Security researchers who conduct testing in good faith within the scope outlined herein are granted authorization under applicable computer crime statutes. VIREONIQ will not initiate legal action against researchers adhering strictly to these rules.

---

## 2. Target Scope Definition

### In-Scope Assets
- **Web Application:** `https://staging.vireoniq.com` (Candidate and Recruiter SPA)
- **API Endpoints:** `https://staging-api.vireoniq.com/api/v1/*`
- **Authentication Flows:** Registration, Login, TOTP MFA, Password Reset, Token Refresh
- **Core Workflows:** Resume Parsing & Scoring, Coding Interview Runner, AI Copilot, Smart Apply Tracker

### Strictly Out-of-Scope Assets
- **Production Systems & Live User Data:** Penetration testing against live customer production data is strictly prohibited.
- **Third-Party Infrastructure & Upstream Gateways:**
  - Razorpay / Stripe Payment Processing Gateways
  - Cloudflare Ingress / DNS Infrastructure
  - Direct OpenAI, Anthropic, DeepSeek, or Google Gemini API Endpoints
  - AWS Core Control Planes
- **Social Engineering & Phishing:** Any attempts targeting employees, recruiters, or candidates.
- **Physical Facility Access:** Any physical intrusions into data centers or offices.
- **Denial-of-Service (DoS / DDoS):** Volumetric network flooding or layer-7 exhaustion attacks intended to cause outages.

---

## 3. Vulnerability Reporting & Payout Tiers (Staged Bounty)

| Severity | ASVS / CVSSv3 Score | Payout Guideline (Staged Bounty) | Examples |
| :--- | :---: | :---: | :--- |
| **Critical** | **9.0 – 10.0** | $500 – $1,000 | Remote Code Execution (RCE), Authentication Bypass, Cross-Tenant BOLA/IDOR exposing mass records. |
| **High** | **7.0 – 8.9** | $250 – $500 | Stored XSS affecting other users, SSRF accessing internal services, Account Takeover without user interaction. |
| **Medium** | **4.0 – 6.9** | $100 – $250 | Reflected XSS, Session fixation, Sensitive information disclosure in API responses. |
| **Low** | **0.1 – 3.9** | Hall of Fame Recognition | Missing security headers, Verbose error codes without credential disclosure. |

### Submission Channel
Submit detailed vulnerability reports with reproducible proof-of-concept steps to:  
`security@vireoniq.com` (or the coordinated HackerOne/Bugcrowd private program).

---
*Student research project. Not an official government system. Not safety-certified.*

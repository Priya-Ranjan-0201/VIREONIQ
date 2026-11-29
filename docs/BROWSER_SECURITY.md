# VIREONIQ: Browser, Frontend, and Client-Side Security Architecture
*Phase S7 Browser Security, CSP, and Client Storage Audit*

---

## 1. Executive Summary
VIREONIQ's frontend architecture runs as a Single-Page Application (SPA) built with React, Vite, and TailwindCSS, served behind an NGINX reverse proxy or static CDN. To protect candidates and recruiters from client-side exploitation, defense-in-depth is enforced across:
1. Strict Content-Security-Policy (CSP)
2. Complete elimination of client-accessible authentication tokens (HttpOnly Cookies)
3. Zero-secret client-side storage
4. Clickjacking and framing defenses (`frame-ancestors 'none'`)
5. Disabling production sourcemaps to protect intellectual property and internal schemas

---

## 2. Content-Security-Policy (CSP) Architecture

### A. SPA Frontend Delivery (NGINX / CDN)
```nginx
add_header Content-Security-Policy "
  default-src 'self'; 
  script-src 'self' 'unsafe-inline' https://fonts.googleapis.com; 
  style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; 
  font-src 'self' https://fonts.gstatic.com data:; 
  img-src 'self' data: https:; 
  connect-src 'self' http://localhost:8000 https://*.vireoniq.com wss://*.vireoniq.com; 
  frame-ancestors 'none'; 
  object-src 'none'; 
  base-uri 'self';
" always;
```

### B. REST API Endpoint Delivery (FastAPI Middleware)
For JSON API endpoints, no external resources or framing are ever permitted:
```http
Content-Security-Policy: default-src 'none'; frame-ancestors 'none';
X-Frame-Options: DENY
X-Content-Type-Options: nosniff
Referrer-Policy: no-referrer
Permissions-Policy: accelerometer=(), camera=(), geolocation=(), gyroscope=(), magnetometer=(), microphone=(), payment=(), usb=()
Cache-Control: no-store, no-cache, must-revalidate, max-age=0
```

---

## 3. Storage Audit: LocalStorage & SessionStorage

A comprehensive codebase audit was conducted across all files in `frontend/src/`.

| Storage Medium | Key Name | Purpose | Data Sensitivity | Risk Assessment |
| :--- | :--- | :--- | :--- | :--- |
| `localStorage` | `vireoniq-theme-mode` | UI theme preference (`dark` / `light`) | None | Safe |
| `localStorage` | `vireoniq_preferred_coding_language` | Selected code editor language (`python`, `go`, etc.) | None | Safe |
| `localStorage` | `lab_mode_enabled` | Developer feature preview toggle | None | Safe |
| `localStorage` | `debrief_draft` | Unsubmitted interview debrief notes | Low (Candidate notes) | Safe (Local draft cache) |
| `sessionStorage`| `vite_preload_reload_ts` | PWA asset update timestamp | None | Safe |
| `sessionStorage`| `retryKey` | Chunk loading retry guard | None | Safe |

**Critical Verification:**
- **Zero JWT Access Tokens** are stored in `localStorage` or `sessionStorage`.
- **Zero Refresh Tokens** are stored in `localStorage` or `sessionStorage`.
- **Zero Passwords or Credentials** are stored in client storage.
- All session credentials exist exclusively within browser-managed `HttpOnly`, `Secure`, `SameSite=Lax` cookies inaccessible to JavaScript (`document.cookie`).

---

## 4. XSS & Rich-Text Audit
- Static analysis verified **0 occurrences** of `dangerouslySetInnerHTML` in `frontend/src/`.
- Markdown and AI-generated outputs are rendered via strictly sanitized components that escape raw HTML tags before DOM insertion.

---

## 5. Build Hygiene: Sourcemaps and Asset Minimization
- Configured `build.sourcemap = false` in `frontend/vite.config.ts`.
- Production bundle chunks omit `.map` files, preventing external reverse-engineering of client-side business logic and developer comments.

---
*Student research project. Not an official government system. Not safety-certified.*

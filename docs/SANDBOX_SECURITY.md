# VIREONIQ: Code Execution Sandbox Security Architecture
*Phase S6 Isolation Specification & Threat Analysis*

---

## 1. Threat Model for Code Execution

Allowing candidates to submit and execute arbitrary source code in multi-language environments introduces severe attack vectors:
1. **Host Compromise & Privilege Escalation:** Attempting container breakout through Linux kernel vulnerabilities or Docker daemon exploits.
2. **Denial-of-Service & Resource Starvation:** Submitting fork bombs (`:(){ :|:& };:`), infinite CPU allocation loops, or allocating gigabytes of virtual memory.
3. **Internal Network Pivoting & Cloud Metadata Abuse:** Using sandboxed code to probe internal subnets, Redis caches, Postgres databases, or AWS EC2 metadata (`169.254.169.254`).
4. **Crypto-Mining & C2 Exfiltration:** Establishing outbound TCP/UDP reverse shells to download unauthorized binaries or mine cryptocurrency.

---

## 2. Multi-Layer Defense in Depth

```
[Candidate Browser] 
       │
       ▼ (HTTPS with 64KB Limit)
[VIREONIQ API: /api/v1/code/execute]
       │
       ├─► [Flag Check: ENABLE_SERVER_CODE_EXECUTION == True]
       ├─► [Payload Cap: len(code) <= 64KB]
       │
       ▼ (Internal gRPC/REST)
[Judge0 Sandbox Cluster] (deploy/docker-compose.sandbox.yml)
       ├── Network: internal: true (ZERO Internet Egress)
       ├── Execution Engine: isolate sandbox (cgroups v2)
       ├── Security Profiles: cap_drop: [ALL], no-new-privileges: true
       ├── Resource Boundaries: 0.5 CPU, 256MB RAM, 64 PIDs, 5s Wall Time
       └── Storage: read_only: true root, ephemeral tmpfs /box
```

### Layer 1: Application Ingestion Boundary
- **Size Cap:** Enforces `MAX_CODE_SUBMISSION_BYTES = 64 * 1024` (64KB) prior to dispatch.
- **Server-Side Kill Switch:** Governed by `settings.ENABLE_SERVER_CODE_EXECUTION`. When set to `False`, endpoints return `HTTP 503 Service Unavailable` without contacting runners.
- **Fail-Closed Runner Mode:** If remote runners are unreachable or misconfigured in production, execution fails closed with status `13 (Sandbox Unavailable)`, never synthesizing false test passes.

### Layer 2: Network Isolation
- All runner containers reside on an isolated Docker bridge (`sandbox_isolated`) with `internal: true`.
- Zero routing to external gateways prevents reverse shells, data exfiltration, and cloud metadata tampering.

### Layer 3: Kernel & OS Confinement
- **cgroups v2:** Hard memory limit of 256MB and 0.5 CPU cores per job.
- **Process Cap:** `pids_limit: 64` terminates any fork-bomb attempt before host scheduler degradation.
- **Privilege Stripping:** All Linux capabilities dropped (`cap_drop: [ALL]`), `no-new-privileges: true` set to prevent `setuid` exploits.
- **Ephemeral Storage:** Root filesystem mounted strictly read-only (`read_only: true`). Job artifacts live on an ephemeral 64MB `tmpfs` volume discarded upon termination.

---

## 3. Client-Side WebAssembly (Wasm) Alternative

For organizations requiring zero-server-risk assessment modes:
- VIREONIQ supports client-side execution using Pyodide (Python compiled to WebAssembly) and Web Workers.
- In Wasm mode, code executes directly inside the candidate's browser sandbox, entirely offloading server CPU and eliminating backend infrastructure risk.

---
*Student research project. Not an official government system. Not safety-certified.*

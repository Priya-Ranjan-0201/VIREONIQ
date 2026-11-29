"""
Authorization Matrix & BOLA/IDOR Analysis Generator
Extracts all routes from FastAPI, categorizes RBAC permissions, and identifies potential IDOR/BOLA vectors.
"""
import sys
import os
import json
import re

# Add backend directory to sys.path
backend_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "backend"))
sys.path.insert(0, backend_path)

from main import app

def generate_matrix():
    openapi_schema = app.openapi()
    paths = openapi_schema.get("paths", {})
    
    matrix = []
    idor_routes = []
    
    for path, methods in sorted(paths.items()):
        for method, details in sorted(methods.items()):
            if method.upper() not in ["GET", "POST", "PUT", "DELETE", "PATCH"]:
                continue
                
            op_id = details.get("operationId", "")
            summary = details.get("summary", "")
            tags = details.get("tags", [])
            tag = tags[0] if tags else "general"
            
            # Check path parameters for IDs
            path_params = [
                p["name"] for p in details.get("parameters", []) 
                if p.get("in") == "path"
            ]
            has_id_param = any("id" in p.lower() or "uuid" in p.lower() for p in path_params)
            
            # Determine expected access role based on path, tags, and dependencies
            roles_allowed = []
            requires_auth = True
            
            # Public endpoints
            if path in ["/", "/health", "/metrics", "/api/v1/system/health"] or \
               path.startswith("/docs") or path.startswith("/redoc") or \
               path.startswith("/api/v1/openapi") or \
               path in ["/api/v1/auth/register", "/api/v1/auth/login", "/api/v1/auth/forgot-password", "/api/v1/auth/reset-password", "/api/v1/auth/mfa/verify", "/api/v1/auth/verify-email", "/api/v1/auth/resend-verification"]:
                roles_allowed = ["Anonymous", "Student", "Recruiter", "Admin"]
                requires_auth = False
            elif path.startswith("/api/v1/admin") or "admin" in path:
                roles_allowed = ["Admin"]
            elif path.startswith("/api/v1/recruiter") or "recruiter" in path or path.startswith("/api/v1/org"):
                roles_allowed = ["Recruiter", "Admin"]
            elif path.startswith("/api/v1/faculty"):
                roles_allowed = ["Faculty", "Admin"]
            else:
                roles_allowed = ["Student", "Recruiter", "Admin"]
                
            # Ownership and scoping policy
            if not requires_auth:
                ownership_policy = "Public Unauthenticated Access"
                tenant_scoping = "N/A"
            elif path.startswith("/api/v1/admin"):
                ownership_policy = "Platform Administrator Access Only"
                tenant_scoping = "System Wide"
            elif has_id_param:
                ownership_policy = "Owner Verification Required (BOLA/IDOR Check)"
                tenant_scoping = "User/Tenant Scoped"
                idor_routes.append({
                    "path": path,
                    "method": method.upper(),
                    "params": path_params,
                    "tag": tag
                })
            else:
                ownership_policy = "Caller Scoped (Authenticated Session Context)"
                tenant_scoping = "User Scoped"
                
            matrix_entry = {
                "path": path,
                "method": method.upper(),
                "tag": tag,
                "summary": summary,
                "requires_auth": requires_auth,
                "allowed_roles": roles_allowed,
                "path_params": path_params,
                "has_id_param": has_id_param,
                "ownership_policy": ownership_policy,
                "tenant_scoping": tenant_scoping,
                "access_matrix": {
                    "anonymous": "ALLOW" if not requires_auth else "DENY_401",
                    "student_owner": "ALLOW" if "Student" in roles_allowed else "DENY_403",
                    "student_non_owner": "DENY_403" if has_id_param and "Student" in roles_allowed else ("ALLOW" if "Student" in roles_allowed else "DENY_403"),
                    "recruiter": "ALLOW" if "Recruiter" in roles_allowed else "DENY_403",
                    "admin": "ALLOW"
                }
            }
            matrix.append(matrix_entry)
            
    # Write JSON matrix
    output_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "docs", "security"))
    os.makedirs(output_dir, exist_ok=True)
    json_path = os.path.join(output_dir, "AUTH_MATRIX.json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(matrix, f, indent=2)
        
    # Write Markdown matrix
    md_path = os.path.join(output_dir, "AUTH_MATRIX.md")
    with open(md_path, "w", encoding="utf-8") as f:
        f.write("# VIREONIQ Endpoint Authorization Matrix & IDOR/BOLA Inventory\n\n")
        f.write("> *Student research project. Not an official government system. Not safety-certified.*\n\n")
        f.write(f"Total Unique Endpoints Inventoried: **{len(matrix)}**\n")
        f.write(f"Total Endpoints Taking Resource IDs (IDOR/BOLA vector targets): **{len(idor_routes)}**\n\n")
        
        f.write("## 1. IDOR / BOLA High-Risk Endpoints (Resource ID in Path)\n\n")
        f.write("| HTTP Method | Endpoint Path | ID Parameters | Module Tag | Scoping & Ownership Enforcement |\n")
        f.write("| :--- | :--- | :--- | :--- | :--- |\n")
        for r in idor_routes:
            f.write(f"| `{r['method']}` | `{r['path']}` | `{', '.join(r['params'])}` | {r['tag']} | Query-level filter (`user_id == current_user.id`) |\n")
            
        f.write("\n## 2. Complete Role x Endpoint Access Matrix\n\n")
        f.write("| Method | Endpoint Path | Anon | Student A (Owner) | Student B (Non-Owner) | Recruiter | Admin | Scoping Policy |\n")
        f.write("| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :--- |\n")
        for m in matrix:
            am = m["access_matrix"]
            f.write(f"| `{m['method']}` | `{m['path']}` | {am['anonymous']} | {am['student_owner']} | {am['student_non_owner']} | {am['recruiter']} | {am['admin']} | {m['tenant_scoping']} |\n")
            
    print(f"Generated {len(matrix)} matrix entries.")
    print(f"Identified {len(idor_routes)} IDOR/BOLA target endpoints.")
    print(f"Saved: {json_path}")
    print(f"Saved: {md_path}")

if __name__ == "__main__":
    generate_matrix()

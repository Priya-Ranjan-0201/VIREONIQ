import os
import re

def audit_sql():
    suspicious = []
    fstring_pattern = re.compile(r'(execute|text)\s*\(\s*f["\']', re.IGNORECASE)
    format_pattern = re.compile(r'(execute|text)\s*\([^\)]*\%', re.IGNORECASE)
    concat_pattern = re.compile(r'(execute|text)\s*\([^\)]*\+', re.IGNORECASE)
    
    for root, dirs, files in os.walk("backend"):
        dirs[:] = [d for d in dirs if d not in [".venv", "__pycache__", "venv", ".pytest_cache", "node_modules", "alembic"]]
        for f in files:
            if f.endswith(".py"):
                p = os.path.join(root, f)
                with open(p, "r", encoding="utf-8", errors="ignore") as fp:
                    lines = fp.readlines()
                    for idx, line in enumerate(lines):
                        if fstring_pattern.search(line) or format_pattern.search(line) or concat_pattern.search(line):
                            suspicious.append((p, idx + 1, line.strip()))
                            
    print(f"Total dynamic/unsafe SQL patterns found: {len(suspicious)}")
    for p, lineno, line in suspicious:
        print(f"{p}:{lineno} -> {line}")

if __name__ == "__main__":
    audit_sql()

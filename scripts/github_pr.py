import sys
import subprocess
import urllib.request
import json

def get_token():
    p = subprocess.Popen('git credential fill', stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, shell=True)
    stdout, _ = p.communicate('protocol=https\nhost=github.com\n\n')
    for line in stdout.splitlines():
        if line.startswith('password='):
            return line.split('=', 1)[1].strip()
    return None

def create_pr(head, title, body, base='main', repo='Priya-Ranjan-0201/VIREONIQ'):
    token = get_token()
    if not token:
        print("ERROR: Git token not found.")
        sys.exit(1)
    
    url = f"https://api.github.com/repos/{repo}/pulls"
    data = {
        "title": title,
        "head": head,
        "base": base,
        "body": body
    }
    
    req = urllib.request.Request(
        url,
        data=json.dumps(data).encode("utf-8"),
        headers={
            "Authorization": f"token {token}",
            "Accept": "application/vnd.github.v3+json",
            "Content-Type": "application/json",
            "User-Agent": "Antigravity-Security-Gauntlet"
        }
    )
    
    try:
        with urllib.request.urlopen(req) as resp:
            res = json.loads(resp.read().decode("utf-8"))
            print(f"SUCCESS: PR #{res.get('number')} created at: {res.get('html_url')}")
            return res
    except urllib.error.HTTPError as e:
        err_msg = e.read().decode("utf-8")
        print(f"HTTPError {e.code}: {err_msg}")
        sys.exit(1)
    except Exception as e:
        print(f"Exception: {e}")
        sys.exit(1)

if __name__ == "__main__":
    if len(sys.argv) < 4:
        print("Usage: python scripts/github_pr.py <head_branch> <title_file_or_title> <body_file>")
        sys.exit(1)
    
    head_branch = sys.argv[1]
    title = sys.argv[2]
    body_path = sys.argv[3]
    with open(body_path, "r", encoding="utf-8") as f:
        body = f.read()
    
    create_pr(head_branch, title, body)

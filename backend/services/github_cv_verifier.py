"""Verify CV claims (skills, languages, and projects) against a candidate's public GitHub profile."""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional

import httpx

_RESERVED_GH_PATHS = {
    "orgs", "topics", "explore", "features", "settings", "marketplace",
    "sponsors", "about", "pricing", "login", "signup", "join", "trending",
}


def extract_github_username(github_url: Optional[str], cv_text: str) -> Optional[str]:
    """Strictly extract a GitHub username from explicit input or CV text (SSRF-safe)."""
    for candidate in (github_url or "", cv_text or ""):
        match = re.search(r"(?:https?://)?(?:www\.)?github\.com/([a-zA-Z0-9-]{1,39})(?:[/?#|\s]|$)", candidate, re.I)
        if match:
            uname = match.group(1).strip("-")
            if uname and uname.lower() not in _RESERVED_GH_PATHS:
                return uname
        # Also allow bare username if explicitly typed in the GitHub input box
        if candidate == (github_url or "") and re.fullmatch(r"[a-zA-Z0-9-]{1,39}", candidate.strip()):
            return candidate.strip()
    return None


async def verify_cv_with_github(
    cv_text: str,
    detected_skills: List[str],
    github_url: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Fetch public GitHub profile + repositories for the candidate's username and
    cross-verify skills and projects mentioned in the CV.
    """
    username = extract_github_username(github_url, cv_text)
    if not username:
        return {
            "status": "not_provided",
            "message": "No GitHub profile URL found in your CV or input field. Add https://github.com/<username> to verify your projects and tech stack.",
        }

    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "VIREONIQ-ATS-Verifier/1.0",
    }

    try:
        async with httpx.AsyncClient(timeout=6.0, headers=headers) as client:
            user_resp = await client.get(f"https://api.github.com/users/{username}")
            if user_resp.status_code == 404:
                return {
                    "status": "not_found",
                    "username": username,
                    "message": f"GitHub user '{username}' was not found (404). Check the username spelling in your CV.",
                }
            if user_resp.status_code != 200:
                return {
                    "status": "unavailable",
                    "username": username,
                    "message": f"GitHub API returned HTTP {user_resp.status_code}. Try again shortly.",
                }
            user_data = user_resp.json()

            repos_resp = await client.get(
                f"https://api.github.com/users/{username}/repos",
                params={"per_page": 100, "sort": "updated"},
            )
            repos_data = repos_resp.json() if repos_resp.status_code == 200 and isinstance(repos_resp.json(), list) else []
    except Exception as exc:
        return {
            "status": "unavailable",
            "username": username,
            "message": f"Could not reach GitHub API ({type(exc).__name__}).",
        }

    return analyze_github_against_cv(username, user_data, repos_data, cv_text, detected_skills)


def analyze_github_against_cv(
    username: str,
    user_data: Dict[str, Any],
    repos_data: List[Dict[str, Any]],
    cv_text: str,
    detected_skills: List[str],
) -> Dict[str, Any]:
    """Pure, deterministic cross-verification of CV text/skills against GitHub user & repo payloads."""
    cv_lower = (cv_text or "").lower()
    non_fork_repos = [r for r in repos_data if not r.get("fork")]
    all_repos = non_fork_repos if non_fork_repos else repos_data

    github_corpus_parts: List[str] = []
    repo_languages: set[str] = set()
    scored_repos: List[tuple[int, Dict[str, Any]]] = []

    for repo in all_repos:
        name = str(repo.get("name") or "")
        desc = str(repo.get("description") or "")
        lang = str(repo.get("language") or "")
        topics = [str(t) for t in (repo.get("topics") or [])]
        stars = int(repo.get("stargazers_count") or 0)
        html_url = str(repo.get("html_url") or f"https://github.com/{username}/{name}")

        if lang:
            repo_languages.add(lang)
        blob = f"{name} {desc} {lang} {' '.join(topics)}".lower()
        github_corpus_parts.append(blob)

        # Score relevance to CV
        overlap = 0
        name_tokens = [t for t in re.split(r"[-_\s]+", name.lower()) if len(t) >= 3]
        for tok in name_tokens:
            if tok in cv_lower:
                overlap += 3
        if lang and lang.lower() in cv_lower:
            overlap += 1
        for t in topics:
            if t.lower() in cv_lower:
                overlap += 2

        scored_repos.append((
            overlap * 10 + min(stars, 20),
            {
                "name": name,
                "url": html_url,
                "language": lang or "Mixed",
                "stars": stars,
                "description": desc[:140] if desc else "No repository description on GitHub.",
                "cv_matched": overlap >= 3,
            },
        ))

    github_corpus = " ".join(github_corpus_parts)
    scored_repos.sort(key=lambda x: x[0], reverse=True)
    top_repos = [item for _, item in scored_repos[:5]]

    verified_skills: List[str] = []
    unverified_skills: List[str] = []
    for skill in detected_skills:
        sl = skill.lower()
        if sl in github_corpus or (sl == "rest api" and "api" in github_corpus) or (sl == "ci/cd" and ("actions" in github_corpus or "workflow" in github_corpus)):
            verified_skills.append(skill)
        else:
            unverified_skills.append(skill)

    extra_github_skills = [
        lang for lang in sorted(repo_languages)
        if lang.lower() not in cv_lower
    ]

    profile_url = str(user_data.get("html_url") or f"https://github.com/{username}")
    public_repos_count = int(user_data.get("public_repos") or len(repos_data))
    followers = int(user_data.get("followers") or 0)

    # Build ready-to-paste verified project lines from real repos
    suggested_project_lines: List[str] = []
    for r in top_repos[:3]:
        lang_tag = f" ({r['language']})" if r["language"] and r["language"] != "Mixed" else ""
        desc_part = r["description"] if r["description"] != "No repository description on GitHub." else f"Built {r['name']} repository"
        suggested_project_lines.append(
            f"- {r['name']}{lang_tag} | {r['url']}\n  {desc_part.rstrip('.')}. [Add measurable metric: e.g., users, latency, or test coverage]"
        )

    return {
        "status": "verified",
        "username": username,
        "profile_url": profile_url,
        "public_repos": public_repos_count,
        "followers": followers,
        "verified_skills": verified_skills,
        "unverified_skills": unverified_skills,
        "extra_github_skills": extra_github_skills,
        "top_repos": top_repos,
        "suggested_project_block": (
            f"VERIFIED GITHUB PROJECTS ({profile_url} — {public_repos_count} public repos)\n"
            + "\n".join(suggested_project_lines)
        ) if suggested_project_lines else "",
    }

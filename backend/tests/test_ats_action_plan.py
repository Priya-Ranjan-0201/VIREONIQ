"""Tests for detailed ATS remediation action plan, section checks, and honest score basis."""

from services.resume_scorer import compute_ats_compatibility_score


def test_sparse_resume_returns_detailed_action_plan_and_section_checks() -> None:
    res = compute_ats_compatibility_score(
        cv_text="B.Tech Computer Science student looking for software engineering role.",
        candidate_skills=[],
    )
    assert res["score"] >= 35
    assert "section_checks" in res
    assert len(res["section_checks"]) == 6
    assert any(not s["present"] and s["name"] == "Experience / Internships" for s in res["section_checks"])

    assert "action_plan" in res
    assert len(res["action_plan"]) >= 4
    first = res["action_plan"][0]
    for key in ("priority", "title", "potential_gain", "why_it_matters", "exact_fix", "template_snippet"):
        assert first.get(key), f"Missing {key} in action_plan item"
    assert "Not a hiring prediction" in res["score_basis"]


def test_strong_resume_reaches_high_score_with_minimal_action_items() -> None:
    strong_cv = """
    Summary: Backend Software Engineer focused on distributed Python and PostgreSQL systems.
    Experience: Engineered FastAPI microservices and Redis caching, reducing p95 latency by 45% across 10M+ requests.
    Automated CI/CD pipelines with Docker and Kubernetes, cutting deployment failures by 60%.
    Projects: Built open-source semantic search engine using Python, Qdrant, and TypeScript with 92% recall.
    Technical Skills: Python, TypeScript, FastAPI, React, PostgreSQL, Redis, Docker, Kubernetes, AWS, Git, Linux.
    Education: B.Tech Computer Science, CGPA: 8.7.
    Certifications: AWS Certified Developer.
    """ + (" Scaled microservices and optimized SQL queries by 30%." * 20)

    res = compute_ats_compatibility_score(cv_text=strong_cv, candidate_skills=["Python", "FastAPI", "PostgreSQL"])
    assert res["score"] >= 85
    assert res["metrics_found"] >= 3
    assert res["action_verbs_found"] >= 4
    assert len(res["action_plan"]) == 0

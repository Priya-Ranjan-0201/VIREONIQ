"""Tests for detailed ATS remediation action plan, section checks, and honest score basis."""

from services.resume_scorer import compute_ats_compatibility_score


def test_sparse_resume_has_no_floor_and_returns_parser_and_action_plan() -> None:
    res = compute_ats_compatibility_score(
        cv_text="B.Tech Computer Science student looking for software engineering role.",
        candidate_skills=[],
    )
    assert res["score"] < 35
    assert "parser_checks" in res
    assert len(res["parser_checks"]) == 5
    assert "section_checks" in res
    assert len(res["section_checks"]) == 5
    assert any(not s["present"] and s["name"] == "Experience / Internships" for s in res["section_checks"])

    assert "action_plan" in res
    assert len(res["action_plan"]) >= 5
    first = res["action_plan"][0]
    for key in ("priority", "title", "potential_gain", "why_it_matters", "exact_fix", "template_snippet"):
        assert first.get(key), f"Missing {key} in action_plan item"
    assert "not a hiring prediction" in res["score_basis"].lower()


def test_jd_keyword_matching_and_no_jd_cap() -> None:
    cv = (
        "Jane Doe | jane@example.com | +91-9876543210 | github.com/janedoe\n"
        "Summary: Backend developer.\n"
        "Experience: Engineered Python and FastAPI APIs (2024 - 2025), cutting latency by 30% for 5000+ users.\n"
        "Projects: Built PostgreSQL service with Docker.\n"
        "Skills: Python, FastAPI, PostgreSQL, Docker\n"
        "Education: B.Tech CS (2021 - 2025)\n"
    )
    no_jd = compute_ats_compatibility_score(cv_text=cv)
    assert no_jd["has_jd"] is False
    assert no_jd["categories"]["JD / Skill Alignment"] <= 67

    with_jd = compute_ats_compatibility_score(
        cv_text=cv,
        job_description="Looking for Python, FastAPI, PostgreSQL, Kubernetes, and Redis experience.",
    )
    assert with_jd["has_jd"] is True
    assert "Python" in with_jd["matched_target_keywords"]
    assert "Kubernetes" in with_jd["missing_target_keywords"]
    assert "Redis" in with_jd["missing_target_keywords"]


def test_strong_resume_reaches_high_score_with_minimal_action_items() -> None:
    strong_cv = """
    Priya Ranjan | priya@example.com | +91-9876543210 | github.com/priya | linkedin.com/in/priya
    Summary: Backend Software Engineer focused on distributed Python and PostgreSQL systems.
    Experience:
    - Engineered FastAPI microservices and Redis caching (May 2024 - Dec 2024), reducing p95 latency by 45% across 10M+ requests.
    - Automated CI/CD pipelines with Docker and Kubernetes, cutting deployment failures by 60% and saving 12 hours weekly.
    - Architected async task queues serving 50000+ users with 99.95% uptime.
    Projects:
    - Built open-source semantic search engine using Python, Qdrant, and TypeScript with 92% recall across 100k+ records.
    - Implemented SQL query optimizer and deployed monitoring, improving throughput by 3x.
    Technical Skills: Python, TypeScript, FastAPI, React, PostgreSQL, Redis, Docker, Kubernetes, AWS, Git, Linux.
    Education: B.Tech Computer Science (2021 - 2025), CGPA: 8.7.
    """ + (" Developed and optimized scalable backend modules." * 25)

    res = compute_ats_compatibility_score(
        cv_text=strong_cv,
        candidate_skills=["Python", "FastAPI", "PostgreSQL", "Docker", "Redis"],
    )
    assert res["score"] >= 85
    assert res["metrics_found"] >= 6
    assert res["action_verbs_found"] >= 7
    assert len(res["action_plan"]) == 0


def test_docx_parse_extracts_real_words_not_zip_xml_metadata() -> None:
    import io
    import docx
    from services.resume_parser import parse_document_isolated

    doc = docx.Document()
    doc.add_paragraph("Priya Ranjan | priya@example.com | +91-9876543210")
    doc.add_paragraph("Experience: Engineered FastAPI APIs reducing latency by 40%.")
    buf = io.BytesIO()
    doc.save(buf)
    raw_bytes = buf.getvalue()

    extracted = parse_document_isolated(
        raw_bytes,
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    )
    assert "Priya Ranjan" in extracted
    assert "FastAPI" in extracted
    assert "_rels" not in extracted
    assert "fontTable" not in extracted


def test_senior_hr_mechanics_audit_flags_spelling_commas_and_tone() -> None:
    messy_cv = (
        "Priya Ranjan | priya@example.com | +91-9876543210 | github.com/priya\n"
        "Summary: I am responsible for backend developement using Python,FastAPI ,Docker.\n"
        "Experience: Worked on microservices (05/2024 - 08/2024) and May 2023 - Aug 2023.\n"
        "Education: B.Tech CS (2021 - 2025)\n"
    )
    res = compute_ats_compatibility_score(cv_text=messy_cv)
    review = res["executive_review"]
    assert review["verdict"]
    assert len(review["six_second_scan"]) == 4
    cats = {m["category"] for m in review["mechanics_issues"]}
    assert "Spelling & Typos" in cats
    assert "Comma & Punctuation" in cats
    assert "Executive Tone" in cats
    assert "Passive Phrasing" in cats
    assert "Date Alignment" in cats


def test_github_cv_verifier_cross_checks_skills_and_repos() -> None:
    from services.github_cv_verifier import analyze_github_against_cv, extract_github_username

    assert extract_github_username("https://github.com/Priya-Ranjan-0201", "") == "Priya-Ranjan-0201"
    assert extract_github_username("", "Portfolio: github.com/Priya-Ranjan-0201/VIREONIQ") == "Priya-Ranjan-0201"
    assert extract_github_username("https://evil.com/user", "") is None

    res = analyze_github_against_cv(
        username="Priya-Ranjan-0201",
        user_data={"html_url": "https://github.com/Priya-Ranjan-0201", "public_repos": 12, "followers": 5},
        repos_data=[
            {
                "name": "VIREONIQ",
                "html_url": "https://github.com/Priya-Ranjan-0201/VIREONIQ",
                "language": "Python",
                "topics": ["fastapi", "react"],
                "description": "AI career platform with PostgreSQL",
                "stargazers_count": 3,
                "fork": False,
            }
        ],
        cv_text="Built VIREONIQ with Python, FastAPI, PostgreSQL, and Kubernetes.",
        detected_skills=["Python", "FastAPI", "PostgreSQL", "Kubernetes"],
    )
    assert res["status"] == "verified"
    assert "Python" in res["verified_skills"]
    assert "FastAPI" in res["verified_skills"]
    assert "Kubernetes" in res["unverified_skills"]
    assert "https://github.com/Priya-Ranjan-0201/VIREONIQ" in res["suggested_project_block"]

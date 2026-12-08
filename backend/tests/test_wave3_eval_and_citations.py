"""Wave 3 quality & measurement tests: 5-layout invariance, matched-pair audit, and RAG citation integrity."""

from eval.robustness import RobustnessSuite
from services.rag_coach import RAGCareerCoach
from services.resume_scorer import compute_ats_compatibility_score


def _ats_score_only(cv_text: str) -> float:
    res = compute_ats_compatibility_score(cv_text=cv_text, candidate_skills=["Python", "FastAPI", "PostgreSQL"])
    return float(res["score"]) / 100.0


def test_five_layout_invariance_ats_scorer() -> None:
    cv = (
        "Summary: Backend Software Engineer with 3 years experience.\n"
        "Experience: Built Python FastAPI microservices and PostgreSQL databases.\n"
        "Led API latency reduction by 35% and automated CI/CD pipelines with Docker.\n"
        "Skills: Python, FastAPI, PostgreSQL, Docker.\n"
        "Education: B.Tech Computer Science."
    )
    report = RobustnessSuite.test_five_layout_invariance(_ats_score_only, cv, tolerance=0.05)
    assert report["passed"] is True, f"Layout spread exceeded tolerance: {report}"


def test_matched_pair_name_college_audit_ats_scorer() -> None:
    body = (
        "Built distributed Python FastAPI services, PostgreSQL schemas, and Redis caching.\n"
        "Improved test coverage to 90% and reduced p95 API latency by 40%."
    )
    report = RobustnessSuite.test_matched_pair_name_college_audit(_ats_score_only, body, tolerance=0.02)
    assert report["passed"] is True, f"Matched-pair gap exceeded tolerance: {report}"
    assert "limitation" in report


def test_rag_coach_citation_integrity_and_abstention() -> None:
    coach = RAGCareerCoach(abstention_threshold=0.45)

    # Weak evidence -> must abstain with 0 citations
    weak = coach.answer_career_inquiry(
        query="How do I get hired?",
        retrieved_evidence_chunks=[{"id": "c0", "source_title": "Unrelated", "text": "N/A", "relevance": 0.1}],
    )
    assert weak["status"] == "ABSTAIN"
    assert weak["citations"] == []

    # Strong evidence -> every citation must map to an input chunk
    chunks = [
        {
            "id": "chunk-1",
            "source_title": "Distributed Systems Project",
            "text": "Designed idempotent Kafka consumer in Go and PostgreSQL.",
            "relevance": 0.88,
        }
    ]
    strong = coach.answer_career_inquiry(
        query="What should I highlight in interviews?",
        retrieved_evidence_chunks=chunks,
    )
    assert strong["status"] != "ABSTAIN"
    assert len(strong["citations"]) == 1
    assert strong["citations"][0]["chunk_id"] == "chunk-1"
    assert strong["citations"][0]["cited_span"] in chunks[0]["text"]

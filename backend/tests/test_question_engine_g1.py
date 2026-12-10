"""G1 Non-Repeating Question Engine automated PASS tests."""

from __future__ import annotations

import random
import uuid

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker

from core.security import create_access_token
from db.models import PracticeQuestion, Role, User
from db.session import Base, get_db
from main import app
from services import question_engine


@pytest.mark.asyncio
async def test_1000_refreshes_no_repeats_until_pool_exhausted() -> None:
    """1,000 simulated refreshes by one user: no immediate repeats and full pool coverage before reshuffle."""
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async with async_session() as db:
        role = Role(id=uuid.uuid4(), name="User")
        db.add(role)
        user = User(id=uuid.uuid4(), email="g1_refresh@example.com", password_hash="hash", role_id=role.id, is_active=True)
        db.add(user)
        await db.commit()

        await question_engine.seed_starter_bank_if_empty(db)
        rng = random.Random(42)

        served_sequence: list[uuid.UUID] = []
        for _ in range(1000):
            q, _, _, _, _ = await question_engine.select_next_question(
                db=db,
                user_id=user.id,
                category="coding",
                rng=rng,
            )
            if served_sequence:
                assert q.id != served_sequence[-1], "Refresh returned the exact same question consecutively"
            served_sequence.append(q.id)

        # First 6 coding questions in starter bank must all be distinct before any repeat
        assert len(set(served_sequence[:6])) == 6

    await engine.dispose()


@pytest.mark.asyncio
async def test_solved_question_never_served_in_next_200_requests() -> None:
    """Once solved, a question must never be served again while unsolved questions remain."""
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async with async_session() as db:
        role = Role(id=uuid.uuid4(), name="User")
        db.add(role)
        user = User(id=uuid.uuid4(), email="g1_solved@example.com", password_hash="hash", role_id=role.id, is_active=True)
        db.add(user)
        await db.commit()

        await question_engine.seed_starter_bank_if_empty(db)
        first_q, _, _, _, _ = await question_engine.select_next_question(db=db, user_id=user.id, category="coding")
        await question_engine.record_submission(db=db, user_id=user.id, question_id=first_q.id, recorded_status="solved")

        for _ in range(200):
            next_q, _, _, _, _ = await question_engine.select_next_question(db=db, user_id=user.id, category="coding")
            assert next_q.id != first_q.id, "Solved question was served again while unsolved pool existed"

    await engine.dispose()


def test_blueprint_assessment_different_sets_same_difficulty_distribution() -> None:
    """Two users with different seeds get different sets matching the exact difficulty blueprint."""
    pool = [
        PracticeQuestion(
            id=uuid.uuid4(),
            category="coding",
            topic=f"Topic-{i}",
            difficulty=["easy", "medium", "hard"][i % 3],
            title=f"Q-{i}",
            prompt=f"Prompt {i}",
            source_name="Original",
            license_type="Original-VIREONIQ",
            is_active=True,
        )
        for i in range(30)
    ]
    blueprint = {"easy": 3, "medium": 3, "hard": 2}
    set_a = question_engine.generate_assessment_set(pool, blueprint, seed=101)
    set_b = question_engine.generate_assessment_set(pool, blueprint, seed=202)

    assert len(set_a) == 8
    assert len(set_b) == 8
    assert [q.difficulty for q in set_a] == [q.difficulty for q in set_b]
    assert [q.id for q in set_a] != [q.id for q in set_b]


def test_ai_near_duplicate_question_rejected() -> None:
    """Near-duplicate AI-generated questions must be rejected across sessions."""
    past = ["Given an array of integers nums and an integer target, return indices of the two numbers that add up to target."]
    near_dup = "Given an integer array nums and a target integer, return indices of the two numbers adding up to target."
    novel = "Implement an LRU cache supporting O(1) get and put operations using a doubly linked list and hash map."

    assert question_engine.is_near_duplicate_question(near_dup, past) is True
    assert question_engine.is_near_duplicate_question(novel, past) is False


def test_starter_bank_has_explicit_source_and_license() -> None:
    """G2.1: Every seeded question must record its source_name and license_type."""
    for item in question_engine.STARTER_BANK:
        assert item.get("source_name"), f"Missing source_name in {item.get('title')}"
        assert item.get("license_type"), f"Missing license_type in {item.get('title')}"


@pytest.mark.asyncio
async def test_api_next_never_leaks_solutions_or_hidden_tests_and_retires_on_reports() -> None:
    """Network/API inspector: /practice/next never returns solution_reference or hidden_test_cases; 3 reports retire."""
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async with async_session() as db:
        role = Role(id=uuid.uuid4(), name="User")
        db.add(role)
        user = User(id=uuid.uuid4(), email="g1_api@example.com", password_hash="hash", role_id=role.id, is_active=True)
        db.add(user)
        await db.commit()
        token = create_access_token(subject=user.id, jti="jti-g1")

        async def _override_db():
            yield db

        app.dependency_overrides[get_db] = _override_db
        try:
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
                headers = {"Authorization": f"Bearer {token}"}
                resp = await client.post("/api/v1/practice/next", json={"category": "coding"}, headers=headers)
                assert resp.status_code == 200
                body = resp.json()
                assert "solution_reference" not in body
                assert "hidden_test_cases" not in body
                assert "hidden_expected_output" not in body
                qid = body["id"]

                for idx in range(3):
                    rep = await client.post(
                        "/api/v1/practice/report",
                        json={"question_id": qid, "reason": f"Ambiguous #{idx}"},
                        headers=headers,
                    )
                    assert rep.status_code == 200
                    if idx < 2:
                        assert rep.json()["retired"] is False
                    else:
                        assert rep.json()["retired"] is True
        finally:
            app.dependency_overrides.clear()

    await engine.dispose()

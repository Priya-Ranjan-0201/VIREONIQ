"""Tests for Wave 2.2 (zero mock college stats) and G2.8 placement-cell workflows."""

import io
import uuid

import pytest
from fastapi import UploadFile
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker
from starlette.datastructures import Headers

from api.api_v1.endpoints import college
from db.models import Role, User
from db.session import Base


@pytest.mark.asyncio
async def test_college_dashboard_returns_real_aggregates_no_mock_names() -> None:
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async with async_session() as db:
        role = Role(id=uuid.uuid4(), name="Admin")
        db.add(role)
        user = User(id=uuid.uuid4(), email="tpo@college.edu", password_hash="hash", role_id=role.id, is_active=True)
        db.add(user)
        await db.commit()

        data = await college.get_college_admin_dashboard(db=db, current_user=user)
        assert data["total_enrolled_students"] == 1
        assert data["aggregate_only"] is True
        assert "top_performing_students" not in data
        assert "Priyansh" not in str(data)

    await engine.dispose()


@pytest.mark.asyncio
async def test_csv_import_sanitizes_formula_injection_and_counts_branches() -> None:
    csv_body = (
        "email,branch,graduation_year,cgpa\n"
        "s1@college.edu,CSE,2026,8.4\n"
        "s2@college.edu,=CMD|'/C calc'!A0,2026,7.9\n"
        "invalid_row,ECE,2026,7.5\n"
    ).encode("utf-8")
    upload = UploadFile(
        file=io.BytesIO(csv_body),
        filename="cohort.csv",
        headers=Headers({"content-type": "text/csv"}),
    )
    fake_user = User(id=uuid.uuid4(), email="tpo@college.edu", password_hash="hash", is_active=True)
    res = await college.import_student_cohort_csv(file=upload, current_user=fake_user)
    assert res["imported_count"] == 2
    assert res["skipped_count"] == 1
    assert res["formula_injection_sanitized"] is True
    assert "'=CMD|'/C calc'!A0" in res["branches"]

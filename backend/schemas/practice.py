"""Pydantic schemas for G1 non-repeating Question Engine (strictly excludes solutions & hidden tests)."""

from __future__ import annotations

import uuid
from typing import Dict, List, Optional
from pydantic import BaseModel, Field


class PracticeNextRequest(BaseModel):
    category: Optional[str] = Field(default="coding", description="coding | aptitude | hr | cs_core | branch | all")
    weak_topics: List[str] = Field(default_factory=list)
    resume_attempt: bool = False
    exclude_question_id: Optional[uuid.UUID] = None


class PracticeQuestionOut(BaseModel):
    id: uuid.UUID
    category: str
    topic: str
    difficulty: str
    title: str
    prompt: str
    starter_codes: Dict[str, str] = Field(default_factory=dict)
    source_name: str
    license_type: str
    variant_seed: Optional[int] = None
    pool_exhausted_reshuffled: bool = False
    resumed: bool = False


class PracticeSubmitRequest(BaseModel):
    question_id: uuid.UUID
    status: str = Field(..., pattern="^(attempted|solved|skipped)$")
    submitted_answer: Optional[str] = None


class PracticeSubmitResponse(BaseModel):
    question_id: uuid.UUID
    recorded_status: str
    passed: bool
    feedback: str


class PracticeReportRequest(BaseModel):
    question_id: uuid.UUID
    reason: str = Field(..., min_length=3, max_length=100)
    details: Optional[str] = Field(default=None, max_length=1000)


class PracticeReportResponse(BaseModel):
    question_id: uuid.UUID
    report_count: int
    retired: bool


class PracticeFeedbackRequest(BaseModel):
    question_id: uuid.UUID
    rating: int = Field(..., ge=1, le=5)

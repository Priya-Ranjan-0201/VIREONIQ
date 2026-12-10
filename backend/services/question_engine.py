"""G1 Non-Repeating Question Engine: server-driven rotation, topic spacing, deduplication, and leak protection."""

from __future__ import annotations

import hashlib
import random
import re
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Sequence, Tuple

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from db.models import (
    PracticeQuestion,
    PracticeQuestionReport,
    PracticeQuestionVariant,
    UserQuestionHistory,
)

RETIRE_REPORT_THRESHOLD = 3
SIMILARITY_REJECT_THRESHOLD = 0.75

# Curated starter bank with explicit source and license per item (no proprietary/scraped questions)
STARTER_BANK: List[Dict[str, Any]] = [
    {
        "category": "coding",
        "topic": "Arrays & Hashing",
        "difficulty": "easy",
        "title": "Two Sum",
        "prompt": "Given an integer array nums and an integer target, return indices of two numbers that add up to target.",
        "starter_codes": {
            "python": "def two_sum(nums: list[int], target: int) -> list[int]:\n    pass\n",
            "javascript": "function twoSum(nums, target) {\n  return [];\n}\n",
        },
        "solution_reference": "Use a hash map from value to index for O(n) lookup.",
        "hidden_test_cases": [{"input": {"nums": [2, 7, 11, 15], "target": 9}, "output": [0, 1]}],
        "source_name": "VIREONIQ Original Curated Bank",
        "license_type": "Original-VIREONIQ",
    },
    {
        "category": "coding",
        "topic": "Sliding Window",
        "difficulty": "medium",
        "title": "Longest Substring Without Repeating Characters",
        "prompt": "Given a string s, find the length of the longest substring without repeating characters.",
        "starter_codes": {
            "python": "def length_of_longest_substring(s: str) -> int:\n    pass\n",
            "javascript": "function lengthOfLongestSubstring(s) {\n  return 0;\n}\n",
        },
        "solution_reference": "Track last seen character index with a sliding window.",
        "hidden_test_cases": [{"input": {"s": "abcabcbb"}, "output": 3}],
        "source_name": "VIREONIQ Original Curated Bank",
        "license_type": "Original-VIREONIQ",
    },
    {
        "category": "coding",
        "topic": "Dynamic Programming",
        "difficulty": "medium",
        "title": "Coin Change Minimum Coins",
        "prompt": "Given coin denominations and a target amount, compute the fewest coins needed or -1 if impossible.",
        "starter_codes": {
            "python": "def coin_change(coins: list[int], amount: int) -> int:\n    pass\n",
            "javascript": "function coinChange(coins, amount) {\n  return -1;\n}\n",
        },
        "solution_reference": "Bottom-up 1D DP array of size amount + 1.",
        "hidden_test_cases": [{"input": {"coins": [1, 2, 5], "amount": 11}, "output": 3}],
        "source_name": "VIREONIQ Original Curated Bank",
        "license_type": "Original-VIREONIQ",
    },
    {
        "category": "coding",
        "topic": "Graphs",
        "difficulty": "hard",
        "title": "Course Schedule Topological Check",
        "prompt": "Given num_courses and prerequisite pairs, return True if all courses can be finished without cycles.",
        "starter_codes": {
            "python": "def can_finish(num_courses: int, prerequisites: list[list[int]]) -> bool:\n    pass\n",
            "javascript": "function canFinish(numCourses, prerequisites) {\n  return false;\n}\n",
        },
        "solution_reference": "Kahn's BFS topological sort with in-degree counts.",
        "hidden_test_cases": [{"input": {"num_courses": 2, "prerequisites": [[1, 0], [0, 1]]}, "output": False}],
        "source_name": "VIREONIQ Original Curated Bank",
        "license_type": "Original-VIREONIQ",
    },
    {
        "category": "coding",
        "topic": "Trees",
        "difficulty": "easy",
        "title": "Maximum Depth of Binary Tree",
        "prompt": "Given the root of a binary tree, return its maximum depth.",
        "starter_codes": {
            "python": "def max_depth(root) -> int:\n    pass\n",
            "javascript": "function maxDepth(root) {\n  return 0;\n}\n",
        },
        "solution_reference": "1 + max(max_depth(left), max_depth(right)).",
        "hidden_test_cases": [{"input": {"root": [3, 9, 20, None, None, 15, 7]}, "output": 3}],
        "source_name": "VIREONIQ Original Curated Bank",
        "license_type": "Original-VIREONIQ",
    },
    {
        "category": "coding",
        "topic": "Stacks & Queues",
        "difficulty": "easy",
        "title": "Valid Parentheses",
        "prompt": "Determine if an input string containing (), {}, and [] brackets is valid and properly closed.",
        "starter_codes": {
            "python": "def is_valid_brackets(s: str) -> bool:\n    pass\n",
            "javascript": "function isValidBrackets(s) {\n  return false;\n}\n",
        },
        "solution_reference": "Push opening brackets to a stack and match closing brackets.",
        "hidden_test_cases": [{"input": {"s": "({[]})"}, "output": True}],
        "source_name": "VIREONIQ Original Curated Bank",
        "license_type": "Original-VIREONIQ",
    },
    {
        "category": "aptitude",
        "topic": "Time & Work",
        "difficulty": "easy",
        "title": "Parametrized Pipe & Work Rate",
        "prompt": "A worker completes a task in {a} hours and another in {b} hours. How long together (rounded to 2 decimals)?",
        "starter_codes": {},
        "is_parametrized": True,
        "solution_reference": "(a * b) / (a + b)",
        "hidden_test_cases": [],
        "source_name": "VIREONIQ Parametrized Aptitude Bank",
        "license_type": "Original-VIREONIQ",
    },
    {
        "category": "cs_core",
        "topic": "Operating Systems",
        "difficulty": "medium",
        "title": "Deadlock Necessary Conditions",
        "prompt": "Explain the four Coffman conditions for deadlock and how breaking circular wait prevents it in production.",
        "starter_codes": {},
        "solution_reference": "Mutual exclusion, hold and wait, no preemption, circular wait.",
        "hidden_test_cases": [],
        "source_name": "VIREONIQ CS Core Bank",
        "license_type": "CC-BY-4.0",
    },
    {
        "category": "hr",
        "topic": "Behavioural STAR",
        "difficulty": "medium",
        "title": "Production Incident Ownership",
        "prompt": "Describe a time a project or deployment failed under your responsibility. What did you do and what changed afterward?",
        "starter_codes": {},
        "solution_reference": "Look for ownership, root-cause fix, and concrete prevention.",
        "hidden_test_cases": [],
        "source_name": "VIREONIQ Behavioural Rubric Bank",
        "license_type": "Original-VIREONIQ",
    },
]


def normalize_question_text(text: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9\s]", " ", text.lower())).strip()


def hash_question_text(text: str) -> str:
    return hashlib.sha256(normalize_question_text(text).encode("utf-8")).hexdigest()


def is_near_duplicate_question(
    candidate_text: str,
    past_texts: Sequence[str],
    threshold: float = SIMILARITY_REJECT_THRESHOLD,
) -> bool:
    """Reject AI-generated questions matching a past question by normalized hash or token Jaccard >= threshold."""
    cand_norm = normalize_question_text(candidate_text)
    if not cand_norm:
        return True
    cand_hash = hashlib.sha256(cand_norm.encode("utf-8")).hexdigest()
    cand_tokens = set(cand_norm.split())

    for prev in past_texts:
        prev_norm = normalize_question_text(prev)
        if not prev_norm:
            continue
        if hashlib.sha256(prev_norm.encode("utf-8")).hexdigest() == cand_hash:
            return True
        prev_tokens = set(prev_norm.split())
        union = cand_tokens | prev_tokens
        if union and (len(cand_tokens & prev_tokens) / len(union)) >= threshold:
            return True
    return False


async def seed_starter_bank_if_empty(db: AsyncSession) -> int:
    existing = (await db.execute(select(PracticeQuestion.id).limit(1))).first()
    if existing:
        return 0
    for item in STARTER_BANK:
        db.add(
            PracticeQuestion(
                category=item["category"],
                topic=item["topic"],
                difficulty=item["difficulty"],
                title=item["title"],
                prompt=item["prompt"],
                starter_codes=item.get("starter_codes", {}),
                solution_reference=item.get("solution_reference"),
                hidden_test_cases=item.get("hidden_test_cases", []),
                is_parametrized=bool(item.get("is_parametrized", False)),
                source_name=item["source_name"],
                license_type=item["license_type"],
                review_status="approved",
                is_active=True,
            )
        )
    await db.commit()
    return len(STARTER_BANK)


def _render_parametrized_prompt(
    question: PracticeQuestion, rng: random.Random
) -> Tuple[str, Optional[int], Optional[str]]:
    if not question.is_parametrized:
        return question.prompt, None, None
    seed = rng.randint(1000, 999999)
    local_rng = random.Random(seed)
    a = local_rng.randint(4, 18)
    b = local_rng.randint(6, 24)
    rendered = question.prompt.format(a=a, b=b)
    expected = f"{round((a * b) / (a + b), 2)}"
    return rendered, seed, expected


async def select_next_question(
    db: AsyncSession,
    user_id: uuid.UUID,
    category: Optional[str] = "coding",
    weak_topics: Optional[List[str]] = None,
    resume_attempt: bool = False,
    exclude_question_id: Optional[uuid.UUID] = None,
    rng: Optional[random.Random] = None,
) -> Tuple[PracticeQuestion, str, Optional[int], bool, bool]:
    """
    Server-driven question selector:
    - Never serves solved questions until pool is exhausted.
    - Never repeats last served question on refresh unless resume_attempt=True.
    - Avoids serving the same topic 3x in a row when alternatives exist.
    """
    await seed_starter_bank_if_empty(db)
    rand = rng or random.Random()

    q_stmt = select(PracticeQuestion).where(
        PracticeQuestion.is_active.is_(True),
        PracticeQuestion.review_status == "approved",
    )
    if category and category != "all":
        q_stmt = q_stmt.where(PracticeQuestion.category == category)
    pool = list((await db.execute(q_stmt)).scalars().all())
    if not pool:
        pool = list(
            (
                await db.execute(
                    select(PracticeQuestion).where(
                        PracticeQuestion.is_active.is_(True),
                        PracticeQuestion.review_status == "approved",
                    )
                )
            )
            .scalars()
            .all()
        )
    if not pool:
        raise ValueError("No active practice questions available.")

    hist_stmt = (
        select(UserQuestionHistory)
        .where(UserQuestionHistory.user_id == user_id)
        .order_by(UserQuestionHistory.served_at.desc(), UserQuestionHistory.id.desc())
    )
    history = list((await db.execute(hist_stmt)).scalars().all())

    q_by_id = {q.id: q for q in pool}
    solved_ids = {h.question_id for h in history if h.status == "solved"}
    seen_ids = {h.question_id for h in history}
    last_served_id = history[0].question_id if history else None

    if resume_attempt and history and history[0].status in {"served", "attempted"} and history[0].question_id in q_by_id:
        chosen = q_by_id[history[0].question_id]
        rendered, vseed, expected = _render_parametrized_prompt(chosen, rand)
        return chosen, rendered, vseed, False, True

    # Recent 2 topics for 3-in-a-row spacing guard
    recent_topics: List[str] = []
    for h in history[:2]:
        if h.question_id in q_by_id:
            recent_topics.append(q_by_id[h.question_id].topic)
    blocked_topic = recent_topics[0] if len(recent_topics) == 2 and recent_topics[0] == recent_topics[1] else None

    # Priority 1: Unseen questions (excluding explicit exclude_question_id / last_served_id)
    unseen = [
        q
        for q in pool
        if q.id not in seen_ids and q.id != exclude_question_id and q.id != last_served_id
    ]
    pool_exhausted_reshuffled = False

    if unseen:
        candidates = unseen
    else:
        # Priority 2: Seen-but-unsolved questions (excluding immediate last served if >1 exist)
        unsolved = [
            q
            for q in pool
            if q.id not in solved_ids and q.id != exclude_question_id and q.id != last_served_id
        ]
        if unsolved:
            candidates = unsolved
        else:
            # Pool exhausted: reshuffle oldest-served first, avoiding immediate repeat if pool > 1
            pool_exhausted_reshuffled = True
            last_served_order: Dict[uuid.UUID, datetime] = {}
            for h in history:
                if h.question_id not in last_served_order and h.served_at:
                    last_served_order[h.question_id] = h.served_at
            candidates = [q for q in pool if len(pool) == 1 or (q.id != last_served_id and q.id != exclude_question_id)]
            candidates.sort(key=lambda q: last_served_order.get(q.id, datetime.min.replace(tzinfo=timezone.utc)))
            candidates = candidates[: max(1, len(candidates) // 2)]

    if blocked_topic:
        spaced = [q for q in candidates if q.topic != blocked_topic]
        if spaced:
            candidates = spaced

    weak_set = {t.lower() for t in (weak_topics or [])}
    weights = [3.0 if q.topic.lower() in weak_set else 1.0 for q in candidates]
    chosen = rand.choices(candidates, weights=weights, k=1)[0]

    rendered, vseed, expected = _render_parametrized_prompt(chosen, rand)
    if vseed is not None:
        db.add(
            PracticeQuestionVariant(
                question_id=chosen.id,
                param_seed=vseed,
                rendered_prompt=rendered,
                hidden_expected_output=expected,
            )
        )

    db.add(
        UserQuestionHistory(
            user_id=user_id,
            question_id=chosen.id,
            status="served",
            attempts=1,
            question_hash=hash_question_text(rendered),
            served_at=datetime.now(timezone.utc),
        )
    )
    await db.commit()
    return chosen, rendered, vseed, pool_exhausted_reshuffled, False


def generate_assessment_set(
    pool: Sequence[PracticeQuestion],
    blueprint: Dict[str, int],
    seed: int,
) -> List[PracticeQuestion]:
    """Selects a deterministic, per-student randomized question set matching the difficulty blueprint."""
    rng = random.Random(seed)
    selected: List[PracticeQuestion] = []
    for difficulty, count in blueprint.items():
        bucket = [q for q in pool if q.difficulty == difficulty and q.is_active]
        rng.shuffle(bucket)
        selected.extend(bucket[:count])
    return selected


async def record_submission(
    db: AsyncSession,
    user_id: uuid.UUID,
    question_id: uuid.UUID,
    recorded_status: str,
) -> Tuple[bool, str]:
    db.add(
        UserQuestionHistory(
            user_id=user_id,
            question_id=question_id,
            status=recorded_status,
            attempts=1,
            served_at=datetime.now(timezone.utc),
        )
    )
    await db.commit()
    if recorded_status == "solved":
        return True, "Marked solved; this question will not repeat until your eligible pool is exhausted."
    return False, f"Recorded attempt status: {recorded_status}."


async def report_question(
    db: AsyncSession,
    user_id: uuid.UUID,
    question_id: uuid.UUID,
    reason: str,
    details: Optional[str] = None,
) -> Tuple[int, bool]:
    question = await db.get(PracticeQuestion, question_id)
    if not question:
        raise ValueError("Question not found.")
    db.add(
        PracticeQuestionReport(
            question_id=question_id,
            user_id=user_id,
            reason=reason,
            details=details,
        )
    )
    question.report_count = int(question.report_count or 0) + 1
    retired = False
    if question.report_count >= RETIRE_REPORT_THRESHOLD:
        question.review_status = "retired"
        question.is_active = False
        retired = True
    await db.commit()
    return question.report_count, retired

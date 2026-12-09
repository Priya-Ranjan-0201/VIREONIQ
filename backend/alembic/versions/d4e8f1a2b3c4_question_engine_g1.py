"""question_engine_g1

Revision ID: d4e8f1a2b3c4
Revises: c33791fed5a9
Create Date: 2026-12-09 12:45:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = 'd4e8f1a2b3c4'
down_revision: Union[str, None] = 'c33791fed5a9'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    json_type = sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), 'postgresql')

    op.create_table(
        'practice_questions',
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('category', sa.String(length=40), nullable=False),
        sa.Column('topic', sa.String(length=80), nullable=False),
        sa.Column('difficulty', sa.String(length=20), nullable=False),
        sa.Column('title', sa.String(length=200), nullable=False),
        sa.Column('prompt', sa.Text(), nullable=False),
        sa.Column('starter_codes', json_type, nullable=True),
        sa.Column('solution_reference', sa.Text(), nullable=True),
        sa.Column('hidden_test_cases', json_type, nullable=True),
        sa.Column('is_parametrized', sa.Boolean(), nullable=True),
        sa.Column('source_name', sa.String(length=120), nullable=False),
        sa.Column('license_type', sa.String(length=80), nullable=False),
        sa.Column('review_status', sa.String(length=30), nullable=False),
        sa.Column('report_count', sa.Integer(), nullable=False),
        sa.Column('is_active', sa.Boolean(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_practice_questions_category'), 'practice_questions', ['category'], unique=False)
    op.create_index(op.f('ix_practice_questions_topic'), 'practice_questions', ['topic'], unique=False)
    op.create_index(op.f('ix_practice_questions_difficulty'), 'practice_questions', ['difficulty'], unique=False)
    op.create_index(op.f('ix_practice_questions_is_active'), 'practice_questions', ['is_active'], unique=False)

    op.create_table(
        'practice_question_variants',
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('question_id', sa.UUID(), nullable=False),
        sa.Column('param_seed', sa.Integer(), nullable=False),
        sa.Column('rendered_prompt', sa.Text(), nullable=False),
        sa.Column('hidden_expected_output', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.ForeignKeyConstraint(['question_id'], ['practice_questions.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_practice_question_variants_question_id'), 'practice_question_variants', ['question_id'], unique=False)

    op.create_table(
        'user_question_history',
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('user_id', sa.UUID(), nullable=False),
        sa.Column('question_id', sa.UUID(), nullable=False),
        sa.Column('status', sa.String(length=20), nullable=False),
        sa.Column('attempts', sa.Integer(), nullable=False),
        sa.Column('question_hash', sa.String(length=64), nullable=True),
        sa.Column('quality_rating', sa.Integer(), nullable=True),
        sa.Column('served_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.ForeignKeyConstraint(['question_id'], ['practice_questions.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_user_question_history_user_id'), 'user_question_history', ['user_id'], unique=False)
    op.create_index(op.f('ix_user_question_history_question_id'), 'user_question_history', ['question_id'], unique=False)
    op.create_index(op.f('ix_user_question_history_status'), 'user_question_history', ['status'], unique=False)
    op.create_index(op.f('ix_user_question_history_question_hash'), 'user_question_history', ['question_hash'], unique=False)
    op.create_index(op.f('ix_user_question_history_served_at'), 'user_question_history', ['served_at'], unique=False)

    op.create_table(
        'practice_question_reports',
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('question_id', sa.UUID(), nullable=False),
        sa.Column('user_id', sa.UUID(), nullable=False),
        sa.Column('reason', sa.String(length=100), nullable=False),
        sa.Column('details', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.ForeignKeyConstraint(['question_id'], ['practice_questions.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_practice_question_reports_question_id'), 'practice_question_reports', ['question_id'], unique=False)
    op.create_index(op.f('ix_practice_question_reports_user_id'), 'practice_question_reports', ['user_id'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_practice_question_reports_user_id'), table_name='practice_question_reports')
    op.drop_index(op.f('ix_practice_question_reports_question_id'), table_name='practice_question_reports')
    op.drop_table('practice_question_reports')

    op.drop_index(op.f('ix_user_question_history_served_at'), table_name='user_question_history')
    op.drop_index(op.f('ix_user_question_history_question_hash'), table_name='user_question_history')
    op.drop_index(op.f('ix_user_question_history_status'), table_name='user_question_history')
    op.drop_index(op.f('ix_user_question_history_question_id'), table_name='user_question_history')
    op.drop_index(op.f('ix_user_question_history_user_id'), table_name='user_question_history')
    op.drop_table('user_question_history')

    op.drop_index(op.f('ix_practice_question_variants_question_id'), table_name='practice_question_variants')
    op.drop_table('practice_question_variants')

    op.drop_index(op.f('ix_practice_questions_is_active'), table_name='practice_questions')
    op.drop_index(op.f('ix_practice_questions_difficulty'), table_name='practice_questions')
    op.drop_index(op.f('ix_practice_questions_topic'), table_name='practice_questions')
    op.drop_index(op.f('ix_practice_questions_category'), table_name='practice_questions')
    op.drop_table('practice_questions')

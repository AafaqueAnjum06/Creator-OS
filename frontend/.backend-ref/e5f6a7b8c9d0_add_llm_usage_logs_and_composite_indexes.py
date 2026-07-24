"""add llm_usage_logs table and composite indexes

Revision ID: e5f6a7b8c9d0
Revises: d4e5f6a7b8c9
Create Date: 2026-06-21 12:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'e5f6a7b8c9d0'
down_revision: Union[str, Sequence[str], None] = 'd4e5f6a7b8c9'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Create llm_usage_logs table
    op.create_table(
        'llm_usage_logs',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.Integer(), sa.ForeignKey('users.id'), nullable=True),
        sa.Column('provider', sa.String(), nullable=False),
        sa.Column('model', sa.String(), nullable=False),
        sa.Column('task_type', sa.String(), nullable=False),
        sa.Column('tokens_input', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('tokens_output', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('latency_ms', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('success', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('error', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint('id'),
    )

    op.create_index(
        'ix_llm_usage_logs_user_id',
        'llm_usage_logs',
        ['user_id'],
        if_not_exists=True,
    )
    op.create_index(
        'ix_llm_usage_logs_created_at',
        'llm_usage_logs',
        ['created_at'],
        if_not_exists=True,
    )

    # Add composite indexes for query performance
    op.create_index(
        'ix_creator_analysis_runs_user_id_created_at',
        'creator_analysis_runs',
        ['user_id', 'created_at'],
        if_not_exists=True,
    )
    op.create_index(
        'ix_background_jobs_user_id_status',
        'background_jobs',
        ['user_id', 'status'],
        if_not_exists=True,
    )
    op.create_index(
        'ix_llm_usage_logs_user_id_created_at',
        'llm_usage_logs',
        ['user_id', 'created_at'],
        if_not_exists=True,
    )


def downgrade() -> None:
    op.drop_index('ix_llm_usage_logs_user_id_created_at', table_name='llm_usage_logs')
    op.drop_index('ix_background_jobs_user_id_status', table_name='background_jobs')
    op.drop_index('ix_creator_analysis_runs_user_id_created_at', table_name='creator_analysis_runs')
    op.drop_index('ix_llm_usage_logs_created_at', table_name='llm_usage_logs')
    op.drop_index('ix_llm_usage_logs_user_id', table_name='llm_usage_logs')
    op.drop_table('llm_usage_logs')

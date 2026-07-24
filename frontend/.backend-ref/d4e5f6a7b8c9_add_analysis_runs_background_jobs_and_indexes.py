"""add analysis runs, background jobs, and indexes

Revision ID: d4e5f6a7b8c9
Revises: c3d4e5f6a7b8
Create Date: 2026-06-21 10:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'd4e5f6a7b8c9'
down_revision: Union[str, Sequence[str], None] = 'c3d4e5f6a7b8'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # creator_analysis_runs
    op.create_table(
        'creator_analysis_runs',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.Integer(), sa.ForeignKey('users.id'), nullable=False),
        sa.Column('provider', sa.String(), nullable=False),
        sa.Column('model', sa.String(), nullable=False),
        sa.Column('analysis_type', sa.String(), nullable=False, server_default='full'),
        sa.Column('videos_analyzed', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('insights_count', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('recommendations_count', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('summary', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(
        'ix_creator_analysis_runs_user_id',
        'creator_analysis_runs',
        ['user_id'],
        if_not_exists=True,
    )

    # background_jobs
    op.create_table(
        'background_jobs',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.Integer(), sa.ForeignKey('users.id'), nullable=False),
        sa.Column('job_type', sa.String(), nullable=False),
        sa.Column('status', sa.String(), nullable=False, server_default='pending'),
        sa.Column('progress', sa.Float(), nullable=False, server_default='0.0'),
        sa.Column('error', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('completed_at', sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(
        'ix_background_jobs_user_id',
        'background_jobs',
        ['user_id'],
        if_not_exists=True,
    )

    # last_analysis_hash on creator_features
    op.add_column(
        'creator_features',
        sa.Column('last_analysis_hash', sa.String(), nullable=True),
    )

    # additional indexes for performance
    op.create_index(
        'ix_videos_youtube_video_id',
        'videos',
        ['youtube_video_id'],
        if_not_exists=True,
    )
    op.create_index(
        'ix_creator_features_user_id',
        'creator_features',
        ['user_id'],
        if_not_exists=True,
    )
    op.create_index(
        'ix_ai_insights_created_at',
        'ai_insights',
        ['created_at'],
        if_not_exists=True,
    )
    op.create_index(
        'ix_recommendations_created_at',
        'recommendations',
        ['created_at'],
        if_not_exists=True,
    )


def downgrade() -> None:
    op.drop_column('creator_features', 'last_analysis_hash')
    op.drop_index('ix_recommendations_created_at', table_name='recommendations')
    op.drop_index('ix_ai_insights_created_at', table_name='ai_insights')
    op.drop_index('ix_creator_features_user_id', table_name='creator_features')
    op.drop_index('ix_videos_youtube_video_id', table_name='videos')

    op.drop_table('background_jobs')
    op.drop_table('creator_analysis_runs')

"""create creator intelligence tables

Revision ID: b2c3d4e5f6a7
Revises: ae27f7314e95
Create Date: 2026-06-20 10:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSON


# revision identifiers, used by Alembic.
revision: str = 'b2c3d4e5f6a7'
down_revision: Union[str, Sequence[str], None] = 'ae27f7314e95'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table('creator_features',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('niche', sa.String(), nullable=True),
        sa.Column('avg_views', sa.BigInteger(), nullable=False, server_default='0'),
        sa.Column('median_views', sa.BigInteger(), nullable=False, server_default='0'),
        sa.Column('avg_ctr', sa.Float(), nullable=False, server_default='0'),
        sa.Column('avg_retention', sa.Float(), nullable=False, server_default='0'),
        sa.Column('avg_video_duration', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('best_topics', JSON(), nullable=False, server_default='[]'),
        sa.Column('worst_topics', JSON(), nullable=False, server_default='[]'),
        sa.Column('best_upload_days', JSON(), nullable=False, server_default='[]'),
        sa.Column('best_upload_time', sa.String(), nullable=True),
        sa.Column('content_style', sa.String(), nullable=True),
        sa.Column('growth_pattern', sa.String(), nullable=True),
        sa.Column('audience_behavior', JSON(), nullable=False, server_default='{}'),
        sa.Column('updated_at', sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('user_id'),
    )
    op.create_index(
        op.f('ix_creator_features_user_id'),
        'creator_features',
        ['user_id'],
        unique=True,
    )

    op.create_table('ai_insights',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('type', sa.String(), nullable=False),
        sa.Column('title', sa.String(), nullable=False),
        sa.Column('description', sa.Text(), nullable=False),
        sa.Column('priority', sa.String(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(
        op.f('ix_ai_insights_user_id'),
        'ai_insights',
        ['user_id'],
        unique=False,
    )

    op.create_table('recommendations',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('recommendation_type', sa.String(), nullable=False),
        sa.Column('content', sa.Text(), nullable=False),
        sa.Column('confidence', sa.Float(), nullable=False, server_default='0'),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(
        op.f('ix_recommendations_user_id'),
        'recommendations',
        ['user_id'],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(
        op.f('ix_recommendations_user_id'),
        table_name='recommendations',
    )
    op.drop_table('recommendations')

    op.drop_index(
        op.f('ix_ai_insights_user_id'),
        table_name='ai_insights',
    )
    op.drop_table('ai_insights')

    op.drop_index(
        op.f('ix_creator_features_user_id'),
        table_name='creator_features',
    )
    op.drop_table('creator_features')

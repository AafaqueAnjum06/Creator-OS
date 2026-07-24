"""add snapshot_source and confidence_score columns to video_analytics_snapshots

Revision ID: a1b1c1d1e1f1
Revises: f6a7b8c9d0e1
Create Date: 2026-06-26 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'a1b1c1d1e1f1'
down_revision: Union[str, Sequence[str], None] = 'f6a7b8c9d0e1'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        'video_analytics_snapshots',
        sa.Column('snapshot_source', sa.String(32), nullable=False, server_default='SYNCED')
    )
    op.add_column(
        'video_analytics_snapshots',
        sa.Column('confidence_score', sa.Float(), nullable=False, server_default='1.0')
    )


def downgrade() -> None:
    op.drop_column('video_analytics_snapshots', 'confidence_score')
    op.drop_column('video_analytics_snapshots', 'snapshot_source')

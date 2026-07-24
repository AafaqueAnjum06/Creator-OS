"""Add video_intelligence table

Revision ID: l0f1g2h3i4j5
Revises: k0e1f2g3h4i5
Create Date: 2026-06-30 06:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "l0f1g2h3i4j5"
down_revision: Union[str, Sequence[str], None] = "k0e1f2g3h4i5"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "video_intelligence",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("video_id", sa.Integer(), sa.ForeignKey("videos.id", ondelete="CASCADE"), nullable=False, unique=True, index=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("channel_id", sa.Integer(), sa.ForeignKey("channels.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("topic", sa.String(length=255), nullable=True),
        sa.Column("sub_topics", sa.JSON(), nullable=True),
        sa.Column("content_format", sa.String(length=100), nullable=True),
        sa.Column("target_audience", sa.String(length=255), nullable=True),
        sa.Column("difficulty_level", sa.String(length=50), nullable=True),
        sa.Column("hook_type", sa.String(length=100), nullable=True),
        sa.Column("structure_pattern", sa.JSON(), nullable=True),
        sa.Column("style", sa.String(length=100), nullable=True),
        sa.Column("emotional_trigger", sa.String(length=100), nullable=True),
        sa.Column("keywords", sa.JSON(), nullable=True),
        sa.Column("ai_summary", sa.Text(), nullable=True),
        sa.Column("ai_reasoning", sa.Text(), nullable=True),
        sa.Column("performance_context", sa.String(length=50), nullable=True),
        sa.Column("confidence_score", sa.Float(), nullable=False, server_default=sa.text("0.0")),
        sa.Column("extraction_version", sa.String(length=20), nullable=False, server_default="1.0"),
        sa.Column("content_hash", sa.String(length=64), nullable=True, index=True),
        sa.Column("extracted_at", sa.DateTime(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )


def downgrade() -> None:
    op.drop_table("video_intelligence")

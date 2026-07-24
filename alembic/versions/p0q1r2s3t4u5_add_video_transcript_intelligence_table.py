"""Add video_transcript_intelligence table

Revision ID: p0q1r2s3t4u5
Revises: o0p1q2r3s4t5
Create Date: 2026-06-30 11:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "p0q1r2s3t4u5"
down_revision: Union[str, Sequence[str], None] = "o0p1q2r3s4t5"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "video_transcript_intelligence",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("video_id", sa.Integer(), sa.ForeignKey("videos.id", ondelete="CASCADE"), nullable=False, unique=True, index=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("channel_id", sa.Integer(), sa.ForeignKey("channels.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("hook_analysis", sa.JSON(), nullable=True),
        sa.Column("structure_analysis", sa.JSON(), nullable=True),
        sa.Column("teaching_style", sa.String(length=50), nullable=True),
        sa.Column("complexity_level", sa.String(length=50), nullable=True),
        sa.Column("cta_analysis", sa.JSON(), nullable=True),
        sa.Column("key_concepts", sa.JSON(), nullable=True),
        sa.Column("summary", sa.Text(), nullable=True),
        sa.Column("confidence_score", sa.Float(), nullable=False, server_default=sa.text("0.0")),
        sa.Column("extraction_version", sa.String(length=20), nullable=False, server_default=sa.text("'1.0'")),
        sa.Column("transcript_hash", sa.String(length=64), nullable=True, index=True),
        sa.Column("extracted_at", sa.DateTime(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )


def downgrade() -> None:
    op.drop_table("video_transcript_intelligence")

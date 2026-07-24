"""Add creator_experiments table

Revision ID: q0p1r2s3t4u5
Revises: p0q1r2s3t4u5
Create Date: 2026-06-30 12:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "q0p1r2s3t4u5"
down_revision: Union[str, Sequence[str], None] = "p0q1r2s3t4u5"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "creator_experiments",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("creator_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("video_id", sa.Integer(), sa.ForeignKey("videos.id", ondelete="SET NULL"), nullable=True, index=True),
        sa.Column("experiment_type", sa.String(length=64), nullable=False),
        sa.Column("hypothesis", sa.Text(), nullable=False),
        sa.Column("expected_outcome", sa.JSON(), nullable=True),
        sa.Column("actual_outcome", sa.JSON(), nullable=True),
        sa.Column("status", sa.String(length=32), nullable=False, server_default=sa.text("'planned'")),
        sa.Column("validation", sa.String(length=32), nullable=True),
        sa.Column("confidence_score", sa.Float(), nullable=False, server_default=sa.text("0.0")),
        sa.Column("learning_summary", sa.Text(), nullable=True),
        sa.Column("evaluated_at", sa.DateTime(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_experiment_creator_status",
        "creator_experiments",
        ["creator_id", "status"],
    )
    op.create_index(
        "ix_experiment_creator_type",
        "creator_experiments",
        ["creator_id", "experiment_type"],
    )
    op.create_index(
        "ix_experiment_creator_video",
        "creator_experiments",
        ["creator_id", "video_id"],
    )


def downgrade() -> None:
    op.drop_index("ix_experiment_creator_video", table_name="creator_experiments")
    op.drop_index("ix_experiment_creator_type", table_name="creator_experiments")
    op.drop_index("ix_experiment_creator_status", table_name="creator_experiments")
    op.drop_table("creator_experiments")

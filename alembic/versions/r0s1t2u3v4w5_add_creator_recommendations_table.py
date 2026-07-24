"""Add creator_recommendations table

Revision ID: r0s1t2u3v4w5
Revises: q0p1r2s3t4u5
Create Date: 2026-06-30 18:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "r0s1t2u3v4w5"
down_revision: Union[str, Sequence[str], None] = "q0p1r2s3t4u5"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "creator_recommendations",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("creator_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("source_knowledge_ids", sa.JSON(), nullable=True),
        sa.Column("recommendation_type", sa.String(length=64), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("reasoning", sa.Text(), nullable=True),
        sa.Column("expected_outcome", sa.JSON(), nullable=True),
        sa.Column("confidence_score", sa.Float(), nullable=False, server_default=sa.text("0.0")),
        sa.Column("status", sa.String(length=32), nullable=False, server_default=sa.text("'generated'")),
        sa.Column("experiment_id", sa.Integer(), sa.ForeignKey("creator_experiments.id", ondelete="SET NULL"), nullable=True, index=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_recommendation_creator_status",
        "creator_recommendations",
        ["creator_id", "status"],
    )
    op.create_index(
        "ix_recommendation_creator_type",
        "creator_recommendations",
        ["creator_id", "recommendation_type"],
    )


def downgrade() -> None:
    op.drop_index("ix_recommendation_creator_type", table_name="creator_recommendations")
    op.drop_index("ix_recommendation_creator_status", table_name="creator_recommendations")
    op.drop_table("creator_recommendations")

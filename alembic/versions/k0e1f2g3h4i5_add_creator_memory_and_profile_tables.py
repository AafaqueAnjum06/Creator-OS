"""Add creator_memories and creator_profiles tables

Revision ID: k0e1f2g3h4i5
Revises: j0d1e2f3g4h5
Create Date: 2026-06-29 20:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "k0e1f2g3h4i5"
down_revision: Union[str, Sequence[str], None] = "j0d1e2f3g4h5"


def upgrade() -> None:
    op.create_table(
        "creator_memories",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("memory_type", sa.String(length=64), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("importance_score", sa.Float(), nullable=False, server_default=sa.text("0.5")),
        sa.Column("source", sa.String(length=64), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_creator_memories_user_type",
        "creator_memories",
        ["user_id", "memory_type"],
    )
    op.create_index(
        "ix_creator_memories_user_importance",
        "creator_memories",
        ["user_id", "importance_score"],
    )

    op.create_table(
        "creator_profiles",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True, index=True),
        sa.Column("summary", sa.Text(), nullable=True),
        sa.Column("strengths", sa.Text(), nullable=True),
        sa.Column("weaknesses", sa.Text(), nullable=True),
        sa.Column("opportunities", sa.Text(), nullable=True),
        sa.Column("risks", sa.Text(), nullable=True),
        sa.Column("generated_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )


def downgrade() -> None:
    op.drop_table("creator_profiles")
    op.drop_index("ix_creator_memories_user_importance", table_name="creator_memories")
    op.drop_index("ix_creator_memories_user_type", table_name="creator_memories")
    op.drop_table("creator_memories")

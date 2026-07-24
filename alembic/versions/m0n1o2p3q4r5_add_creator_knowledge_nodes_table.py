"""Add creator_knowledge_nodes table

Revision ID: m0n1o2p3q4r5
Revises: l0f1g2h3i4j5
Create Date: 2026-06-30 08:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "m0n1o2p3q4r5"
down_revision: Union[str, Sequence[str], None] = "l0f1g2h3i4j5"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "creator_knowledge_nodes",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("creator_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("knowledge_type", sa.String(length=64), nullable=False),
        sa.Column("claim", sa.Text(), nullable=False),
        sa.Column("conditions", sa.JSON(), nullable=True),
        sa.Column("evidence_count", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("supporting_video_ids", sa.JSON(), nullable=True),
        sa.Column("impact_score", sa.Float(), nullable=False, server_default=sa.text("0.0")),
        sa.Column("confidence_score", sa.Float(), nullable=False, server_default=sa.text("0.0")),
        sa.Column("validation_count", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("last_validated_at", sa.DateTime(), nullable=True),
        sa.Column("first_detected_at", sa.DateTime(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_knowledge_creator_type",
        "creator_knowledge_nodes",
        ["creator_id", "knowledge_type"],
    )
    op.create_index(
        "ix_knowledge_creator_confidence",
        "creator_knowledge_nodes",
        ["creator_id", "confidence_score"],
    )


def downgrade() -> None:
    op.drop_index("ix_knowledge_creator_confidence")
    op.drop_index("ix_knowledge_creator_type")
    op.drop_table("creator_knowledge_nodes")

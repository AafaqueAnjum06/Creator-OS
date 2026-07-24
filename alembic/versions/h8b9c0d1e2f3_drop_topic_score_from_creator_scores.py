"""Drop topic_score from creator_scores

Revision ID: h8b9c0d1e2f3
Revises: g7a8b9c0d1e2
Create Date: 2026-06-29 13:00:00.000000

"""

from alembic import op
import sqlalchemy as sa


revision: str = "h8b9c0d1e2f3"
down_revision: str = "g7a8b9c0d1e2"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    op.drop_column("creator_scores", "topic_score")


def downgrade() -> None:
    op.add_column(
        "creator_scores",
        sa.Column("topic_score", sa.Float(), nullable=False, server_default="0.0"),
    )

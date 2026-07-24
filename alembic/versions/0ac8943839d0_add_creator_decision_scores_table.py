"""add creator_decision_scores table

Revision ID: 0ac8943839d0
Revises: 5ba2635e5f8a
Create Date: 2026-07-06 15:48:00.237472

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '0ac8943839d0'
down_revision: Union[str, Sequence[str], None] = '5ba2635e5f8a'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "creator_decision_scores",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("creator_id", sa.Integer(), nullable=False),
        sa.Column("scores", postgresql.JSON, nullable=False, server_default=sa.text("'{}'")),
        sa.Column("computed_at", sa.DateTime(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(), nullable=False, server_default=sa.text("now()")),
        sa.ForeignKeyConstraint(
            ["creator_id"], ["users.id"], ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("creator_id"),
    )
    op.create_index(
        "ix_creator_decision_scores_creator_id",
        "creator_decision_scores", ["creator_id"],
    )


def downgrade() -> None:
    op.drop_index("ix_creator_decision_scores_creator_id")
    op.drop_table("creator_decision_scores")

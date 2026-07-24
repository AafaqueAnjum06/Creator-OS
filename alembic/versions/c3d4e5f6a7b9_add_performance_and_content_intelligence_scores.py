"""add performance_score and content_intelligence_score to creator_scores

Revision ID: c3d4e5f6a7b9
Revises: b2c3d4e5f6a8
Create Date: 2026-06-28 13:00:00.000000

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "c3d4e5f6a7b9"
down_revision: Union[str, Sequence[str], None] = "b2c3d4e5f6a8"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "creator_scores",
        sa.Column("performance_score", sa.Float(), nullable=False, server_default="0.0"),
    )
    op.add_column(
        "creator_scores",
        sa.Column(
            "content_intelligence_score", sa.Float(), nullable=False, server_default="0.0"
        ),
    )


def downgrade() -> None:
    op.drop_column("creator_scores", "content_intelligence_score")
    op.drop_column("creator_scores", "performance_score")

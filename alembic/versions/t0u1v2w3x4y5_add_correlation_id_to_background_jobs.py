"""Add correlation_id column to background_jobs

Revision ID: t0u1v2w3x4y5
Revises: s0t1u2v3w4x5
Create Date: 2026-07-18 17:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "t0u1v2w3x4y5"
down_revision: Union[str, Sequence[str], None] = "s0t1u2v3w4x5"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "background_jobs",
        sa.Column("correlation_id", sa.String(64), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("background_jobs", "correlation_id")

"""Add sync_history table and last_intelligence_updated_at

Revision ID: i9c0d1e2f3g4
Revises: 0f7ef28e6c54
Create Date: 2026-06-29 14:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "i9c0d1e2f3g4"
down_revision: Union[str, Sequence[str], None] = "0f7ef28e6c54"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "channels",
        sa.Column(
            "last_intelligence_updated_at",
            sa.DateTime(),
            nullable=True,
        ),
    )

    op.create_table(
        "sync_history",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False, index=True),
        sa.Column("channel_id", sa.Integer(), sa.ForeignKey("channels.id"), nullable=False, index=True),
        sa.Column("sync_type", sa.String(), nullable=False),
        sa.Column("status", sa.String(), nullable=False),
        sa.Column("started_at", sa.DateTime(), nullable=False),
        sa.Column("completed_at", sa.DateTime(), nullable=True),
        sa.Column("duration_seconds", sa.BigInteger(), nullable=True),
        sa.Column("videos_created", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("videos_updated", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("analytics_updated", sa.Boolean(), nullable=False, server_default="0"),
        sa.Column("snapshots_created", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("recommendations_generated", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("insights_generated", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("smart_sync_report", sa.Text(), nullable=True),
    )


def downgrade() -> None:
    op.drop_table("sync_history")
    op.drop_column("channels", "last_intelligence_updated_at")

"""add competitive_profiles table

Revision ID: e1f2g3h4i5j6
Revises: d3d2699dbe9d
Create Date: 2026-07-08 03:15:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "e1f2g3h4i5j6"
down_revision: Union[str, Sequence[str], None] = "d3d2699dbe9d"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "competitive_profiles",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("creator_id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("niche", sa.String(128), nullable=False),
        sa.Column("avg_views", sa.Float(), nullable=False, server_default=sa.text("0.0")),
        sa.Column("avg_ctr", sa.Float(), nullable=False, server_default=sa.text("0.0")),
        sa.Column("avg_retention", sa.Float(), nullable=False, server_default=sa.text("0.0")),
        sa.Column("upload_frequency", sa.Float(), nullable=False, server_default=sa.text("0.0")),
        sa.Column("total_subs", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("total_videos", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("total_views", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("topics", postgresql.JSON, nullable=False, server_default=sa.text("'[]'")),
        sa.Column("formats", postgresql.JSON, nullable=False, server_default=sa.text("'[]'")),
        sa.Column("hook_styles", postgresql.JSON, nullable=False, server_default=sa.text("'[]'")),
        sa.Column("computed_at", sa.DateTime(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["creator_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_competitive_profile_creator", "competitive_profiles", ["creator_id"])


def downgrade() -> None:
    op.drop_table("competitive_profiles")

"""add_memory_hash_to_creator_memories

Revision ID: a3b4c5d6e7f8
Revises: 52b6aabfe572
Create Date: 2026-07-01 14:00:00.000000

"""

import hashlib
import re
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "a3b4c5d6e7f8"
down_revision: Union[str, Sequence[str], None] = "52b6aabfe572"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _normalize_text(text: str) -> str:
    text = (text or "").lower().strip()
    text = re.sub(r"\s+", " ", text)
    text = re.sub(r"[^\w\s]", "", text)
    return text.strip()


def _compute_hash(content: str, memory_type: str) -> str:
    normalized = _normalize_text(content) + memory_type
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def upgrade() -> None:
    op.add_column(
        "creator_memories",
        sa.Column("memory_hash", sa.String(length=64), nullable=True),
    )

    connection = op.get_bind()
    memories = connection.execute(
        sa.text("SELECT id, content, memory_type FROM creator_memories WHERE memory_hash IS NULL")
    ).fetchall()

    for row in memories:
        h = _compute_hash(row.content, row.memory_type)
        connection.execute(
            sa.text("UPDATE creator_memories SET memory_hash = :hash WHERE id = :id"),
            {"hash": h, "id": row.id},
        )

    op.alter_column(
        "creator_memories", "memory_hash",
        existing_type=sa.String(length=64),
        nullable=False,
    )

    op.create_index(
        "ix_creator_memories_user_hash",
        "creator_memories",
        ["user_id", "memory_hash"],
    )


def downgrade() -> None:
    op.drop_index("ix_creator_memories_user_hash", table_name="creator_memories")
    op.drop_column("creator_memories", "memory_hash")

"""Add content_hash to recommendations with unique constraint

Revision ID: g7a8b9c0d1e2
Revises: f6a7b8c9d0e1
Create Date: 2026-06-29 12:00:00.000000

"""

import hashlib

from alembic import op
import sqlalchemy as sa


revision: str = "g7a8b9c0d1e2"
down_revision: str = "f6a7b8c9d0e1"
branch_labels: str | None = None
depends_on: str | None = None


def _compute_hash(recommendation_type: str, content: str) -> str:
    return hashlib.sha256(
        f"{recommendation_type}:{content}".encode()
    ).hexdigest()


def upgrade() -> None:
    op.add_column(
        "recommendations",
        sa.Column("content_hash", sa.String(64), nullable=True),
    )

    connection = op.get_bind()
    meta = sa.MetaData()
    meta.reflect(only=("recommendations",), bind=connection)
    recommendations_table = sa.Table("recommendations", meta)

    rows = connection.execute(
        sa.select(
            recommendations_table.c.id,
            recommendations_table.c.recommendation_type,
            recommendations_table.c.content,
        )
    ).fetchall()

    for row in rows:
        h = _compute_hash(row.recommendation_type, row.content)
        connection.execute(
            sa.update(recommendations_table)
            .where(recommendations_table.c.id == row.id)
            .values(content_hash=h)
        )

    op.alter_column(
        "recommendations",
        "content_hash",
        nullable=False,
    )

    op.create_unique_constraint(
        "uq_recommendation_user_content_hash",
        "recommendations",
        ["user_id", "content_hash"],
    )


def downgrade() -> None:
    op.drop_constraint(
        "uq_recommendation_user_content_hash",
        "recommendations",
        type_="unique",
    )
    op.drop_column("recommendations", "content_hash")

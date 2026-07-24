"""add unique constraint on recommendation_id + user_id for recommendation_feedback

Revision ID: e5f6a7b8c9d1
Revises: d4e5f6a7b8c0
Create Date: 2026-06-28 15:00:00.000000

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "e5f6a7b8c9d1"
down_revision: Union[str, Sequence[str], None] = "d4e5f6a7b8c0"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    conn = op.get_bind()

    duplicates = conn.execute(
        sa.text(
            """
            SELECT recommendation_id, user_id, COUNT(*) as cnt
            FROM recommendation_feedback
            GROUP BY recommendation_id, user_id
            HAVING COUNT(*) > 1
            """
        )
    ).fetchall()

    for rec_id, uid, _ in duplicates:
        rows = conn.execute(
            sa.text(
                """
                SELECT id FROM recommendation_feedback
                WHERE recommendation_id = :rec_id AND user_id = :uid
                ORDER BY created_at DESC
                """,
            ),
            {"rec_id": rec_id, "uid": uid},
        ).fetchall()

        delete_ids = [r[0] for r in rows[1:]]
        for did in delete_ids:
            conn.execute(
                sa.text("DELETE FROM recommendation_feedback WHERE id = :did"),
                {"did": did},
            )

    op.create_unique_constraint(
        "uq_rec_feedback_rec_user",
        "recommendation_feedback",
        ["recommendation_id", "user_id"],
    )


def downgrade() -> None:
    op.drop_constraint(
        "uq_rec_feedback_rec_user",
        "recommendation_feedback",
        type_="unique",
    )

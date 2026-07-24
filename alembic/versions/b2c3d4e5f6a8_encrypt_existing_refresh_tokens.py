"""encrypt existing refresh tokens at rest

Revision ID: b2c3d4e5f6a8
Revises: a1b1c1d1e1f1
Create Date: 2026-06-28 12:00:00.000000

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

from app.utils.encryption import encrypt_token, decrypt_token


revision: str = "b2c3d4e5f6a8"
down_revision: Union[str, Sequence[str], None] = "a1b1c1d1e1f1"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    conn = op.get_bind()
    users = conn.execute(
        sa.text(
            "SELECT id, google_refresh_token FROM users WHERE google_refresh_token IS NOT NULL"
        )
    ).fetchall()

    for user_id, raw_token in users:
        if not raw_token:
            continue

        try:
            decrypt_token(raw_token)
        except Exception:
            encrypted = encrypt_token(raw_token)
            conn.execute(
                sa.text(
                    "UPDATE users SET google_refresh_token = :token WHERE id = :uid"
                ),
                {"token": encrypted, "uid": user_id},
            )


def downgrade() -> None:
    conn = op.get_bind()
    users = conn.execute(
        sa.text(
            "SELECT id, google_refresh_token FROM users WHERE google_refresh_token IS NOT NULL"
        )
    ).fetchall()

    for user_id, raw_token in users:
        if not raw_token:
            continue

        try:
            plaintext = decrypt_token(raw_token)
            conn.execute(
                sa.text(
                    "UPDATE users SET google_refresh_token = :token WHERE id = :uid"
                ),
                {"token": plaintext, "uid": user_id},
            )
        except Exception:
            pass

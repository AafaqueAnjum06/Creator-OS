"""add token_blacklist table

Revision ID: ae27f7314e95
Revises: a1b2c3d4e5f6
Create Date: 2026-06-19 12:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'ae27f7314e95'
down_revision: Union[str, Sequence[str], None] = 'a1b2c3d4e5f6'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table('token_blacklist',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('jti', sa.String(), nullable=False),
        sa.Column('expires_at', sa.DateTime(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('jti'),
    )
    op.create_index(
        op.f('ix_token_blacklist_jti'),
        'token_blacklist',
        ['jti'],
        unique=True,
    )


def downgrade() -> None:
    op.drop_index(
        op.f('ix_token_blacklist_jti'),
        table_name='token_blacklist',
    )
    op.drop_table('token_blacklist')

"""add_is_demo_to_channels

Revision ID: 52b6aabfe572
Revises: r0s1t2u3v4w5
Create Date: 2026-06-30 19:08:42.087137

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '52b6aabfe572'
down_revision: Union[str, Sequence[str], None] = 'r0s1t2u3v4w5'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('channels', sa.Column('is_demo', sa.Boolean(), nullable=False, server_default=sa.text('false')))
    op.alter_column('channels', 'is_demo', server_default=None)


def downgrade() -> None:
    op.drop_column('channels', 'is_demo')

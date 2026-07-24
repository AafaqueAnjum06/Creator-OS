"""merge_heads

Revision ID: 5ba2635e5f8a
Revises: a3b4c5d6e7f8, s0t1u2v3w4x5
Create Date: 2026-07-06 15:47:45.730253

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '5ba2635e5f8a'
down_revision: Union[str, Sequence[str], None] = ('a3b4c5d6e7f8', 's0t1u2v3w4x5')
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    pass


def downgrade() -> None:
    """Downgrade schema."""
    pass

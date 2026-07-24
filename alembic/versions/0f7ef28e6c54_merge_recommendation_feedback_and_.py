"""merge recommendation_feedback and content_hash branches

Revision ID: 0f7ef28e6c54
Revises: e5f6a7b8c9d1, h8b9c0d1e2f3
Create Date: 2026-06-29 14:31:58.075711

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '0f7ef28e6c54'
down_revision: Union[str, Sequence[str], None] = ('e5f6a7b8c9d1', 'h8b9c0d1e2f3')
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    pass


def downgrade() -> None:
    """Downgrade schema."""
    pass

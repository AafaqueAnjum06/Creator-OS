"""add unique constraint to knowledge_graph_edges to prevent duplicate edges

Revision ID: d5e6f7a8b9c2
Revises: d4e5f6a7b8c1
Create Date: 2026-07-18 11:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "d5e6f7a8b9c2"
down_revision: Union[str, Sequence[str], None] = "d4e5f6a7b8c1"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("""
        DELETE FROM knowledge_graph_edges
        WHERE id NOT IN (
            SELECT MIN(id)
            FROM knowledge_graph_edges
            GROUP BY creator_id, source_type, source_id,
                     target_type, target_id, relationship_type
        )
    """)
    op.drop_index("ix_kg_edges_creator_source_target", table_name="knowledge_graph_edges")
    op.create_unique_constraint(
        "uq_kg_edges_creator_source_target",
        "knowledge_graph_edges",
        ["creator_id", "source_type", "source_id",
         "target_type", "target_id", "relationship_type"],
    )


def downgrade() -> None:
    op.drop_constraint("uq_kg_edges_creator_source_target", "knowledge_graph_edges", type_="unique")
    op.create_index(
        "ix_kg_edges_creator_source_target",
        "knowledge_graph_edges",
        ["creator_id", "source_type", "source_id",
         "target_type", "target_id", "relationship_type"],
    )

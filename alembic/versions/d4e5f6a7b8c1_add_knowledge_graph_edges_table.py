"""add knowledge_graph_edges table for persisted graph relationships

Revision ID: d4e5f6a7b8c1
Revises: e1f2g3h4i5j6
Create Date: 2026-07-18 10:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "d4e5f6a7b8c1"
down_revision: Union[str, Sequence[str], None] = "e1f2g3h4i5j6"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "knowledge_graph_edges",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("creator_id", sa.Integer(), nullable=False),
        sa.Column("source_node_id", sa.Integer(), nullable=True),
        sa.Column("source_type", sa.String(64), nullable=False),
        sa.Column("source_id", sa.String(256), nullable=False),
        sa.Column("target_node_id", sa.Integer(), nullable=True),
        sa.Column("target_type", sa.String(64), nullable=False),
        sa.Column("target_id", sa.String(256), nullable=False),
        sa.Column("relationship_type", sa.String(64), nullable=False),
        sa.Column("strength", sa.Float(), nullable=False, server_default=sa.text("0.0")),
        sa.Column("confidence", sa.Float(), nullable=False, server_default=sa.text("0.0")),
        sa.Column("metadata_json", postgresql.JSON, nullable=True),
        sa.Column("pipeline_execution_id", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["creator_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["source_node_id"], ["creator_knowledge_nodes.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["target_node_id"], ["creator_knowledge_nodes.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_kg_edges_creator_id", "knowledge_graph_edges", ["creator_id"])
    op.create_index("ix_kg_edges_creator_source", "knowledge_graph_edges", ["creator_id", "source_type", "source_id"])
    op.create_index("ix_kg_edges_creator_target", "knowledge_graph_edges", ["creator_id", "target_type", "target_id"])
    op.create_index("ix_kg_edges_relationship", "knowledge_graph_edges", ["creator_id", "relationship_type"])
    op.create_index("ix_kg_edges_creator_source_target", "knowledge_graph_edges", ["creator_id", "source_type", "source_id", "target_type", "target_id", "relationship_type"])


def downgrade() -> None:
    op.drop_table("knowledge_graph_edges")

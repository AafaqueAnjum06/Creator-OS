from datetime import datetime, timezone

from sqlalchemy import (
    JSON,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    UniqueConstraint,
)

from app.models.base import Base


class KnowledgeGraphEdge(Base):
    __tablename__ = "knowledge_graph_edges"

    id = Column(Integer, primary_key=True)

    creator_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    source_node_id = Column(
        Integer,
        ForeignKey("creator_knowledge_nodes.id", ondelete="CASCADE"),
        nullable=True,
    )
    source_type = Column(String(64), nullable=False)
    source_id = Column(String(256), nullable=False)

    target_node_id = Column(
        Integer,
        ForeignKey("creator_knowledge_nodes.id", ondelete="CASCADE"),
        nullable=True,
    )
    target_type = Column(String(64), nullable=False)
    target_id = Column(String(256), nullable=False)

    relationship_type = Column(String(64), nullable=False)
    strength = Column(Float, default=0.0, nullable=False)
    confidence = Column(Float, default=0.0, nullable=False)

    metadata_json = Column(JSON, nullable=True)

    pipeline_execution_id = Column(Integer, nullable=True)

    created_at = Column(
        DateTime,
        default=lambda: datetime.now(timezone.utc).replace(tzinfo=None),
        nullable=False,
    )
    updated_at = Column(
        DateTime,
        default=lambda: datetime.now(timezone.utc).replace(tzinfo=None),
        onupdate=lambda: datetime.now(timezone.utc).replace(tzinfo=None),
        nullable=False,
    )

    __table_args__ = (
        Index("ix_kg_edges_creator_source", "creator_id", "source_type", "source_id"),
        Index("ix_kg_edges_creator_target", "creator_id", "target_type", "target_id"),
        Index("ix_kg_edges_relationship", "creator_id", "relationship_type"),
        UniqueConstraint(
            "creator_id", "source_type", "source_id",
            "target_type", "target_id", "relationship_type",
            name="uq_kg_edges_creator_source_target",
        ),
    )

    GRAPH_EDGE_VERSION = "2.0"

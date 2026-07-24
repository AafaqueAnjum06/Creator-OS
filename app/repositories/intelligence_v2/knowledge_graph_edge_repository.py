from datetime import datetime, timezone

from sqlalchemy.orm import Session
from sqlalchemy import or_, and_

from app.models.knowledge_graph_edge import KnowledgeGraphEdge


class KnowledgeGraphEdgeRepository:

    @staticmethod
    def bulk_create(
        db: Session,
        creator_id: int,
        edges: list[dict],
        pipeline_execution_id: int | None = None,
    ) -> int:
        records = []
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        for edge in edges:
            record = KnowledgeGraphEdge(
                creator_id=creator_id,
                source_node_id=edge.get("source_node_id"),
                source_type=edge["source_type"],
                source_id=str(edge["source_id"]),
                target_node_id=edge.get("target_node_id"),
                target_type=edge["target_type"],
                target_id=str(edge["target_id"]),
                relationship_type=edge["relationship_type"],
                strength=edge.get("strength", 0.0),
                confidence=edge.get("confidence", 0.0),
                metadata_json=edge.get("metadata"),
                pipeline_execution_id=pipeline_execution_id,
                created_at=now,
                updated_at=now,
            )
            records.append(record)
        db.bulk_save_objects(records)
        db.flush()
        return len(records)

    @staticmethod
    def delete_by_creator_id(
        db: Session,
        creator_id: int,
    ) -> int:
        count = (
            db.query(KnowledgeGraphEdge)
            .filter(KnowledgeGraphEdge.creator_id == creator_id)
            .delete()
        )
        db.flush()
        return count

    @staticmethod
    def get_outgoing_edges(
        db: Session,
        creator_id: int,
        source_type: str,
        source_id: str,
        relationship_type: str | None = None,
        limit: int = 100,
    ) -> list[KnowledgeGraphEdge]:
        query = db.query(KnowledgeGraphEdge).filter(
            KnowledgeGraphEdge.creator_id == creator_id,
            KnowledgeGraphEdge.source_type == source_type,
            KnowledgeGraphEdge.source_id == source_id,
        )
        if relationship_type:
            query = query.filter(KnowledgeGraphEdge.relationship_type == relationship_type)
        return query.order_by(
            KnowledgeGraphEdge.confidence.desc(),
            KnowledgeGraphEdge.id.asc(),
        ).limit(limit).all()

    @staticmethod
    def get_incoming_edges(
        db: Session,
        creator_id: int,
        target_type: str,
        target_id: str,
        relationship_type: str | None = None,
        limit: int = 100,
    ) -> list[KnowledgeGraphEdge]:
        query = db.query(KnowledgeGraphEdge).filter(
            KnowledgeGraphEdge.creator_id == creator_id,
            KnowledgeGraphEdge.target_type == target_type,
            KnowledgeGraphEdge.target_id == target_id,
        )
        if relationship_type:
            query = query.filter(KnowledgeGraphEdge.relationship_type == relationship_type)
        return query.order_by(
            KnowledgeGraphEdge.confidence.desc(),
            KnowledgeGraphEdge.id.asc(),
        ).limit(limit).all()

    @staticmethod
    def get_edges_between(
        db: Session,
        creator_id: int,
        source_type: str,
        source_id: str,
        target_type: str,
        target_id: str,
        limit: int = 50,
    ) -> list[KnowledgeGraphEdge]:
        return (
            db.query(KnowledgeGraphEdge)
            .filter(
                KnowledgeGraphEdge.creator_id == creator_id,
                KnowledgeGraphEdge.source_type == source_type,
                KnowledgeGraphEdge.source_id == source_id,
                KnowledgeGraphEdge.target_type == target_type,
                KnowledgeGraphEdge.target_id == target_id,
            )
            .order_by(
                KnowledgeGraphEdge.confidence.desc(),
                KnowledgeGraphEdge.id.asc(),
            )
            .limit(limit)
            .all()
        )

    @staticmethod
    def get_all_edges_for_creator(
        db: Session,
        creator_id: int,
        limit: int = 500,
    ) -> list[KnowledgeGraphEdge]:
        return (
            db.query(KnowledgeGraphEdge)
            .filter(KnowledgeGraphEdge.creator_id == creator_id)
            .order_by(
                KnowledgeGraphEdge.confidence.desc(),
                KnowledgeGraphEdge.id.asc(),
            )
            .limit(limit)
            .all()
        )

    @staticmethod
    def get_distinct_source_types(
        db: Session,
        creator_id: int,
    ) -> list[str]:
        results = (
            db.query(KnowledgeGraphEdge.source_type)
            .filter(KnowledgeGraphEdge.creator_id == creator_id)
            .distinct()
            .all()
        )
        return [r[0] for r in results]

    @staticmethod
    def get_distinct_relationship_types(
        db: Session,
        creator_id: int,
    ) -> list[str]:
        results = (
            db.query(KnowledgeGraphEdge.relationship_type)
            .filter(KnowledgeGraphEdge.creator_id == creator_id)
            .distinct()
            .all()
        )
        return [r[0] for r in results]

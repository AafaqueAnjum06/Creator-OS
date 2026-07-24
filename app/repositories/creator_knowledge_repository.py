from datetime import datetime, timezone

from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.models.creator_knowledge_node import CreatorKnowledgeNode


class CreatorKnowledgeRepository:

    @staticmethod
    def get_by_id(
        db: Session,
        node_id: int,
    ) -> CreatorKnowledgeNode | None:
        return (
            db.query(CreatorKnowledgeNode)
            .filter(CreatorKnowledgeNode.id == node_id)
            .first()
        )

    @staticmethod
    def get_by_creator_id(
        db: Session,
        creator_id: int,
        limit: int = 100,
    ) -> list[CreatorKnowledgeNode]:
        return (
            db.query(CreatorKnowledgeNode)
            .filter(CreatorKnowledgeNode.creator_id == creator_id)
            .order_by(CreatorKnowledgeNode.confidence_score.desc(), CreatorKnowledgeNode.updated_at.desc())
            .limit(limit)
            .all()
        )

    @staticmethod
    def get_by_creator_and_type(
        db: Session,
        creator_id: int,
        knowledge_type: str,
        limit: int = 50,
    ) -> list[CreatorKnowledgeNode]:
        return (
            db.query(CreatorKnowledgeNode)
            .filter(
                CreatorKnowledgeNode.creator_id == creator_id,
                CreatorKnowledgeNode.knowledge_type == knowledge_type,
            )
            .order_by(CreatorKnowledgeNode.confidence_score.desc())
            .limit(limit)
            .all()
        )

    @staticmethod
    def get_active_knowledge(
        db: Session,
        creator_id: int,
        min_confidence: float = 0.4,
        limit: int = 50,
    ) -> list[CreatorKnowledgeNode]:
        return (
            db.query(CreatorKnowledgeNode)
            .filter(
                CreatorKnowledgeNode.creator_id == creator_id,
                CreatorKnowledgeNode.confidence_score >= min_confidence,
            )
            .order_by(CreatorKnowledgeNode.confidence_score.desc())
            .limit(limit)
            .all()
        )

    @staticmethod
    def find_matching(
        db: Session,
        creator_id: int,
        knowledge_type: str,
        conditions: dict | None,
        claim: str | None = None,
    ) -> CreatorKnowledgeNode | None:
        query = (
            db.query(CreatorKnowledgeNode)
            .filter(
                CreatorKnowledgeNode.creator_id == creator_id,
                CreatorKnowledgeNode.knowledge_type == knowledge_type,
            )
        )
        if claim:
            query = query.filter(CreatorKnowledgeNode.claim == claim)
        if conditions:
            for key, value in conditions.items():
                query = query.filter(
                    CreatorKnowledgeNode.conditions[key].as_string() == str(value)
                )
        return query.first()

    @staticmethod
    def find_by_claim_keywords(
        db: Session,
        creator_id: int,
        keywords: list[str],
        limit: int = 10,
    ) -> list[CreatorKnowledgeNode]:
        if not keywords:
            return []
        filters = [
            CreatorKnowledgeNode.claim.ilike(f"%{kw}%")
            for kw in keywords
        ]
        return (
            db.query(CreatorKnowledgeNode)
            .filter(
                CreatorKnowledgeNode.creator_id == creator_id,
                or_(*filters),
            )
            .order_by(CreatorKnowledgeNode.confidence_score.desc())
            .limit(limit)
            .all()
        )

    @staticmethod
    def create(
        db: Session,
        *,
        creator_id: int,
        knowledge_type: str,
        claim: str,
        conditions: dict | None = None,
        evidence_count: int = 0,
        supporting_video_ids: list | None = None,
        impact_score: float = 0.0,
        confidence_score: float = 0.0,
        validation_count: int = 0,
    ) -> CreatorKnowledgeNode:
        existing = CreatorKnowledgeRepository.find_matching(
            db,
            creator_id=creator_id,
            knowledge_type=knowledge_type,
            conditions=conditions,
            claim=claim,
        )
        if existing:
            return existing

        node = CreatorKnowledgeNode(
            creator_id=creator_id,
            knowledge_type=knowledge_type,
            claim=claim,
            conditions=conditions or {},
            evidence_count=evidence_count,
            supporting_video_ids=supporting_video_ids or [],
            impact_score=impact_score,
            confidence_score=confidence_score,
            validation_count=validation_count,
        )
        db.add(node)
        db.flush()
        db.refresh(node)
        return node

    @staticmethod
    def update(
        db: Session,
        node: CreatorKnowledgeNode,
        *,
        claim: str | None = None,
        conditions: dict | None = None,
        evidence_count: int | None = None,
        supporting_video_ids: list | None = None,
        impact_score: float | None = None,
        confidence_score: float | None = None,
        validation_count: int | None = None,
        last_validated_at: datetime | None = None,
    ) -> CreatorKnowledgeNode:
        if claim is not None:
            node.claim = claim
        if conditions is not None:
            node.conditions = conditions
        if evidence_count is not None:
            node.evidence_count = evidence_count
        if supporting_video_ids is not None:
            node.supporting_video_ids = supporting_video_ids
        if impact_score is not None:
            node.impact_score = impact_score
        if confidence_score is not None:
            node.confidence_score = confidence_score
        if validation_count is not None:
            node.validation_count = validation_count
        if last_validated_at is not None:
            node.last_validated_at = last_validated_at
        node.updated_at = datetime.now(timezone.utc).replace(tzinfo=None)
        db.flush()
        db.refresh(node)
        return node

    @staticmethod
    def delete(
        db: Session,
        node: CreatorKnowledgeNode,
    ):
        db.delete(node)
        db.flush()

    @staticmethod
    def delete_by_creator_id(
        db: Session,
        creator_id: int,
    ):
        db.query(CreatorKnowledgeNode).filter(
            CreatorKnowledgeNode.creator_id == creator_id
        ).delete()
        db.flush()

    @staticmethod
    def count_by_creator_and_type(
        db: Session,
        creator_id: int,
        knowledge_type: str,
    ) -> int:
        return (
            db.query(CreatorKnowledgeNode)
            .filter(
                CreatorKnowledgeNode.creator_id == creator_id,
                CreatorKnowledgeNode.knowledge_type == knowledge_type,
            )
            .count()
        )

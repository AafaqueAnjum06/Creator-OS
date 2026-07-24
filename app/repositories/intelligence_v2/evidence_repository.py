from datetime import datetime, timezone
from typing import Any

from sqlalchemy.orm import Session

from app.models.evidence_record import EvidenceRecord, EvidenceCompletenessLog


class EvidenceRepository:

    @staticmethod
    def create_evidence(
        db: Session,
        creator_id: int,
        evidence_type: str,
        evidence_version: str,
        claim: str,
        supporting_data: dict,
        confidence: float,
        source_algorithm: str,
        recommendation_id: int | None = None,
        source_features: list | None = None,
        source_video_ids: list[int] | None = None,
        expires_at: datetime | None = None,
        lineage_hash: str | None = None,
        pipeline_execution_id: int | None = None,
    ) -> EvidenceRecord:
        record = EvidenceRecord(
            creator_id=creator_id,
            recommendation_id=recommendation_id,
            evidence_type=evidence_type,
            evidence_version=evidence_version,
            claim=claim,
            supporting_data=supporting_data,
            confidence=confidence,
            source_algorithm=source_algorithm,
            source_features=source_features,
            source_video_ids=source_video_ids,
            is_complete=False,
            expires_at=expires_at,
            lineage_hash=lineage_hash,
            pipeline_execution_id=pipeline_execution_id,
        )
        db.add(record)
        db.flush()
        return record

    @staticmethod
    def mark_complete(
        db: Session,
        evidence_id: int,
        completeness_score: float,
    ) -> EvidenceRecord | None:
        record = db.query(EvidenceRecord).filter(EvidenceRecord.id == evidence_id).first()
        if not record:
            return None
        record.is_complete = True
        record.completeness_score = completeness_score
        record.updated_at = datetime.now(timezone.utc).replace(tzinfo=None)
        db.flush()
        return record

    @staticmethod
    def get_evidence_for_recommendation(
        db: Session,
        recommendation_id: int,
    ) -> list[EvidenceRecord]:
        return (
            db.query(EvidenceRecord)
            .filter(EvidenceRecord.recommendation_id == recommendation_id)
            .order_by(EvidenceRecord.created_at.desc())
            .all()
        )

    @staticmethod
    def get_evidence_by_type(
        db: Session,
        creator_id: int,
        evidence_type: str,
        limit: int = 100,
    ) -> list[EvidenceRecord]:
        return (
            db.query(EvidenceRecord)
            .filter(
                EvidenceRecord.creator_id == creator_id,
                EvidenceRecord.evidence_type == evidence_type,
            )
            .order_by(EvidenceRecord.created_at.desc())
            .limit(limit)
            .all()
        )

    @staticmethod
    def get_expired_evidence(
        db: Session,
        creator_id: int,
    ) -> list[EvidenceRecord]:
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        return (
            db.query(EvidenceRecord)
            .filter(
                EvidenceRecord.creator_id == creator_id,
                EvidenceRecord.expires_at.isnot(None),
                EvidenceRecord.expires_at <= now,
            )
            .all()
        )

    @staticmethod
    def log_completeness(
        db: Session,
        creator_id: int,
        recommendation_id: int | None,
        total_required: int,
        total_present: int,
        missing_types: list[str],
        completeness_score: float,
        is_sufficient: bool,
        pipeline_execution_id: int | None = None,
    ) -> EvidenceCompletenessLog:
        log = EvidenceCompletenessLog(
            creator_id=creator_id,
            recommendation_id=recommendation_id,
            total_required=total_required,
            total_present=total_present,
            missing_types=missing_types,
            completeness_score=completeness_score,
            is_sufficient=is_sufficient,
            pipeline_execution_id=pipeline_execution_id,
            computed_at=datetime.now(timezone.utc).replace(tzinfo=None),
        )
        db.add(log)
        db.flush()
        return log

    @staticmethod
    def get_completeness_history(
        db: Session,
        creator_id: int,
        limit: int = 50,
    ) -> list[EvidenceCompletenessLog]:
        return (
            db.query(EvidenceCompletenessLog)
            .filter(EvidenceCompletenessLog.creator_id == creator_id)
            .order_by(EvidenceCompletenessLog.computed_at.desc())
            .limit(limit)
            .all()
        )

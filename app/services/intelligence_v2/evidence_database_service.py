import hashlib
import json
from datetime import datetime, timezone, timedelta
from typing import Any

from sqlalchemy.orm import Session

from app.core.logger import logger
from app.repositories.intelligence_v2.evidence_repository import EvidenceRepository

EVIDENCE_DATABASE_VERSION = "2.1"

DEFAULT_EVIDENCE_TTL_DAYS = 90

REQUIRED_EVIDENCE_TYPES = frozenset({
    "topic_performance",
    "format_performance",
    "channel_baseline",
    "knowledge_graph_pattern",
    "experiment_outcome",
})


class EvidenceDatabaseService:

    @staticmethod
    def store_evidence(
        db: Session,
        creator_id: int,
        evidence_type: str,
        claim: str,
        supporting_data: dict,
        confidence: float,
        source_algorithm: str,
        recommendation_id: int | None = None,
        source_features: list | None = None,
        source_video_ids: list[int] | None = None,
        ttl_days: int = DEFAULT_EVIDENCE_TTL_DAYS,
        pipeline_execution_id: int | None = None,
    ) -> dict:
        expires_at = datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(days=ttl_days)
        lineage_raw = json.dumps({
            "algorithm": source_algorithm,
            "features": source_features,
            "videos": source_video_ids,
            "type": evidence_type,
        }, sort_keys=True, default=str)
        lineage_hash = hashlib.sha256(lineage_raw.encode()).hexdigest()[:16]

        record = EvidenceRepository.create_evidence(
            db=db,
            creator_id=creator_id,
            evidence_type=evidence_type,
            evidence_version=EVIDENCE_DATABASE_VERSION,
            claim=claim,
            supporting_data=supporting_data,
            confidence=confidence,
            source_algorithm=source_algorithm,
            recommendation_id=recommendation_id,
            source_features=source_features,
            source_video_ids=source_video_ids,
            expires_at=expires_at,
            lineage_hash=lineage_hash,
            pipeline_execution_id=pipeline_execution_id,
        )

        return {
            "id": record.id,
            "evidence_type": record.evidence_type,
            "claim": record.claim,
            "confidence": record.confidence,
            "lineage_hash": record.lineage_hash,
            "expires_at": record.expires_at.isoformat() if record.expires_at else None,
        }

    @staticmethod
    def get_evidence_for_recommendation(
        db: Session,
        recommendation_id: int,
    ) -> list[dict]:
        records = EvidenceRepository.get_evidence_for_recommendation(db, recommendation_id)
        return [EvidenceDatabaseService._record_to_dict(r) for r in records]

    @staticmethod
    def check_evidence_completeness(
        db: Session,
        creator_id: int,
        recommendation_id: int,
        required_types: set[str] | None = None,
        pipeline_execution_id: int | None = None,
    ) -> dict:
        required = required_types or REQUIRED_EVIDENCE_TYPES
        records = EvidenceRepository.get_evidence_for_recommendation(db, recommendation_id)
        present_types = {r.evidence_type for r in records}
        missing_types = sorted(required - present_types)

        total_required = len(required)
        total_present = len(present_types & required)
        completeness_score = total_present / total_required if total_required > 0 else 0.0
        is_sufficient = completeness_score >= 0.6

        EvidenceRepository.log_completeness(
            db=db,
            creator_id=creator_id,
            recommendation_id=recommendation_id,
            total_required=total_required,
            total_present=total_present,
            missing_types=missing_types,
            completeness_score=completeness_score,
            is_sufficient=is_sufficient,
            pipeline_execution_id=pipeline_execution_id,
        )

        return {
            "recommendation_id": recommendation_id,
            "total_required": total_required,
            "total_present": total_present,
            "missing_types": missing_types,
            "completeness_score": round(completeness_score, 3),
            "is_sufficient": is_sufficient,
        }

    @staticmethod
    def get_expired_evidence(
        db: Session,
        creator_id: int,
    ) -> list[dict]:
        records = EvidenceRepository.get_expired_evidence(db, creator_id)
        return [EvidenceDatabaseService._record_to_dict(r) for r in records]

    @staticmethod
    def get_completeness_history(
        db: Session,
        creator_id: int,
        limit: int = 50,
    ) -> list[dict]:
        logs = EvidenceRepository.get_completeness_history(db, creator_id, limit)
        return [
            {
                "id": log.id,
                "recommendation_id": log.recommendation_id,
                "completeness_score": log.completeness_score,
                "is_sufficient": log.is_sufficient,
                "missing_types": log.missing_types,
                "computed_at": log.computed_at.isoformat() if log.computed_at else None,
            }
            for log in logs
        ]

    @staticmethod
    def _record_to_dict(record) -> dict:
        return {
            "id": record.id,
            "evidence_type": record.evidence_type,
            "evidence_version": record.evidence_version,
            "claim": record.claim,
            "supporting_data": record.supporting_data,
            "confidence": record.confidence,
            "source_algorithm": record.source_algorithm,
            "source_features": record.source_features,
            "source_video_ids": record.source_video_ids,
            "is_complete": record.is_complete,
            "completeness_score": record.completeness_score,
            "lineage_hash": record.lineage_hash,
            "expires_at": record.expires_at.isoformat() if record.expires_at else None,
            "created_at": record.created_at.isoformat() if record.created_at else None,
        }

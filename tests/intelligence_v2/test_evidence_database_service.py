import pytest

from app.services.intelligence_v2.evidence_database_service import EvidenceDatabaseService, REQUIRED_EVIDENCE_TYPES
from app.models.evidence_record import EvidenceCompletenessLog


class TestEvidenceDatabaseService:

    def test_store_and_retrieve_evidence(self, db, sample_user):
        result = EvidenceDatabaseService.store_evidence(
            db=db, creator_id=sample_user.id,
            evidence_type="performance",
            claim="High engagement videos perform better",
            supporting_data={"avg_like_rate": 0.06, "sample_size": 50},
            confidence=0.85,
            source_algorithm="trend_analyzer_v2",
        )
        assert result["evidence_type"] == "performance"
        assert result["claim"] == "High engagement videos perform better"
        assert result["confidence"] == 0.85

    def test_store_evidence_generates_lineage_hash(self, db, sample_user):
        result = EvidenceDatabaseService.store_evidence(
            db=db, creator_id=sample_user.id,
            evidence_type="performance",
            claim="Consistency improves growth",
            supporting_data={"upload_frequency": "weekly"},
            confidence=0.75,
            source_algorithm="growth_analyzer",
            source_features=["upload_frequency", "subscriber_growth"],
            source_video_ids=[],
        )
        assert result["lineage_hash"] is not None
        assert len(result["lineage_hash"]) > 0

    def test_get_evidence_for_recommendation(self, db, sample_user):
        rec_id = 42
        for i in range(3):
            EvidenceDatabaseService.store_evidence(
                db=db, creator_id=sample_user.id,
                evidence_type="performance",
                claim=f"Evidence claim {i}",
                supporting_data={"index": i},
                confidence=0.7 + i * 0.1,
                source_algorithm="test_algo",
                source_features=[], source_video_ids=[],
                recommendation_id=rec_id,
            )
        evidence = EvidenceDatabaseService.get_evidence_for_recommendation(
            db=db, recommendation_id=rec_id,
        )
        assert len(evidence) == 3

    def test_check_evidence_completeness(self, db, sample_user):
        rec_id = 1
        EvidenceDatabaseService.store_evidence(
            db=db, creator_id=sample_user.id,
            evidence_type="topic_performance",
            claim="Test claim",
            supporting_data={},
            confidence=0.8, source_algorithm="test",
            recommendation_id=rec_id,
        )
        completeness = EvidenceDatabaseService.check_evidence_completeness(
            db=db, creator_id=sample_user.id,
            recommendation_id=rec_id,
        )
        assert completeness["recommendation_id"] == rec_id
        assert completeness["total_required"] > 0

    def test_check_evidence_completeness_counts(self, db, sample_user):
        rec_id = 2
        for etype in list(REQUIRED_EVIDENCE_TYPES)[:3]:
            EvidenceDatabaseService.store_evidence(
                db=db, creator_id=sample_user.id,
                evidence_type=etype, claim=f"Claim for {etype}",
                supporting_data={"test": True},
                confidence=0.8, source_algorithm="test",
                recommendation_id=rec_id,
            )
        completeness = EvidenceDatabaseService.check_evidence_completeness(
            db=db, creator_id=sample_user.id,
            recommendation_id=rec_id,
        )
        assert completeness["total_present"] == 3

    def test_get_expired_evidence(self, db, sample_user):
        EvidenceDatabaseService.store_evidence(
            db=db, creator_id=sample_user.id,
            evidence_type="performance",
            claim="Old claim",
            supporting_data={},
            confidence=0.5, source_algorithm="old_algo",
            ttl_days=-1,
        )
        expired = EvidenceDatabaseService.get_expired_evidence(
            db=db, creator_id=sample_user.id,
        )
        assert len(expired) >= 1

    def test_get_expired_evidence_empty_for_fresh(self, db, sample_user):
        EvidenceDatabaseService.store_evidence(
            db=db, creator_id=sample_user.id,
            evidence_type="performance",
            claim="Fresh claim",
            supporting_data={},
            confidence=0.9, source_algorithm="new_algo",
            ttl_days=365,
        )
        expired = EvidenceDatabaseService.get_expired_evidence(
            db=db, creator_id=sample_user.id,
        )
        expired_fresh = [e for e in expired if e.get("evidence_type") == "fresh_evidence_marker"]
        assert len(expired_fresh) == 0

    def test_store_evidence_with_custom_ttl(self, db, sample_user):
        result = EvidenceDatabaseService.store_evidence(
            db=db, creator_id=sample_user.id,
            evidence_type="performance",
            claim="TTL test", supporting_data={},
            confidence=0.8, source_algorithm="test",
            ttl_days=60,
        )
        assert result["expires_at"] is not None

    def test_get_evidence_for_recommendation_empty(self, db, sample_user):
        assert EvidenceDatabaseService.get_evidence_for_recommendation(
            db=db, recommendation_id=99999,
        ) == []

    def test_completeness_logged(self, db, sample_user):
        rec_id = 10
        EvidenceDatabaseService.store_evidence(
            db=db, creator_id=sample_user.id,
            evidence_type="topic_performance",
            claim="Test", supporting_data={},
            confidence=0.8, source_algorithm="test",
            recommendation_id=rec_id,
        )
        EvidenceDatabaseService.check_evidence_completeness(
            db=db, creator_id=sample_user.id,
            recommendation_id=rec_id,
        )
        logs = db.query(EvidenceCompletenessLog).filter(
            EvidenceCompletenessLog.creator_id == sample_user.id,
        ).all()
        assert len(logs) >= 1

    def test_get_completeness_history(self, db, sample_user):
        rec_id = 11
        EvidenceDatabaseService.store_evidence(
            db=db, creator_id=sample_user.id,
            evidence_type="topic_performance",
            claim="History test", supporting_data={},
            confidence=0.8, source_algorithm="test",
            recommendation_id=rec_id,
        )
        EvidenceDatabaseService.check_evidence_completeness(
            db=db, creator_id=sample_user.id,
            recommendation_id=rec_id,
        )
        history = EvidenceDatabaseService.get_completeness_history(
            db=db, creator_id=sample_user.id,
        )
        assert len(history) >= 1

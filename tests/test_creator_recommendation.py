import pytest
from datetime import datetime, timezone
from unittest.mock import patch

from app.models.creator_recommendation import CreatorRecommendation
from app.models.creator_knowledge_node import CreatorKnowledgeNode
from app.models.creator_experiment import CreatorExperiment
from app.repositories.creator_recommendation_repository import (
    CreatorRecommendationRepository,
)
from app.repositories.creator_knowledge_repository import CreatorKnowledgeRepository
from app.services.creator_recommendation_service import CreatorRecommendationService


# ============================================================
# Fixtures
# ============================================================

def _create_knowledge_node(
    db, creator_id, knowledge_type="winning_pattern", confidence=0.8,
    impact=0.7, evidence=3, validations=2,
    last_validated_at=None,
    claim="Short-form videos drive higher engagement",
):
    node = CreatorKnowledgeRepository.create(
        db,
        creator_id=creator_id,
        knowledge_type=knowledge_type,
        claim=claim,
        conditions={"content_format": "shorts", "hook_type": "pattern_interrupt"},
        evidence_count=evidence,
        supporting_video_ids=[1, 2, 3],
        impact_score=impact,
        confidence_score=confidence,
        validation_count=validations,
    )
    if last_validated_at:
        node.last_validated_at = last_validated_at
        db.flush()
    return node


# ============================================================
# Database — CreatorRecommendation Model
# ============================================================

class TestCreatorRecommendationModel:

    def test_create_recommendation(self, db, sample_user):
        rec = CreatorRecommendationRepository.create(
            db,
            creator_id=sample_user.id,
            recommendation_type="content_strategy",
            title="Try more short-form content",
            source_knowledge_ids=[1, 2],
            description="Based on knowledge analysis",
            reasoning="Confidence is high",
            expected_outcome={"views_comparison": "higher"},
            confidence_score=0.85,
        )
        assert rec.id is not None
        assert rec.recommendation_type == "content_strategy"
        assert rec.title == "Try more short-form content"
        assert rec.status == "generated"
        assert rec.confidence_score == 0.85
        assert rec.experiment_id is None

    def test_recommendation_types(self):
        assert "content_strategy" in CreatorRecommendation.RECOMMENDATION_TYPES
        assert "winning_pattern" in CreatorRecommendation.RECOMMENDATION_TYPES
        assert "audience_insight" in CreatorRecommendation.RECOMMENDATION_TYPES
        assert "structure_insight" in CreatorRecommendation.RECOMMENDATION_TYPES
        assert "topic_suggestion" in CreatorRecommendation.RECOMMENDATION_TYPES
        assert "hook_optimization" in CreatorRecommendation.RECOMMENDATION_TYPES
        assert "cta_strategy" in CreatorRecommendation.RECOMMENDATION_TYPES

    def test_recommendation_statuses(self):
        assert "generated" in CreatorRecommendation.STATUSES
        assert "accepted" in CreatorRecommendation.STATUSES
        assert "rejected" in CreatorRecommendation.STATUSES
        assert "completed" in CreatorRecommendation.STATUSES
        assert "expired" in CreatorRecommendation.STATUSES

    def test_creator_relationship(self, db, sample_user):
        rec = CreatorRecommendationRepository.create(
            db,
            creator_id=sample_user.id,
            recommendation_type="winning_pattern",
            title="Pattern test",
        )
        db.refresh(sample_user)
        assert rec in sample_user.creator_recommendations


# ============================================================
# Repository
# ============================================================

class TestCreatorRecommendationRepository:

    def test_get_by_id(self, db, sample_user):
        rec = CreatorRecommendationRepository.create(
            db, creator_id=sample_user.id, recommendation_type="content_strategy",
            title="Test rec",
        )
        found = CreatorRecommendationRepository.get_by_id(db, rec.id)
        assert found is not None
        assert found.id == rec.id

    def test_get_by_id_not_found(self, db):
        assert CreatorRecommendationRepository.get_by_id(db, 9999) is None

    def test_get_by_creator_id(self, db, sample_user):
        CreatorRecommendationRepository.create(
            db, creator_id=sample_user.id, recommendation_type="content_strategy",
            title="A",
        )
        CreatorRecommendationRepository.create(
            db, creator_id=sample_user.id, recommendation_type="winning_pattern",
            title="B",
        )
        recs = CreatorRecommendationRepository.get_by_creator_id(db, sample_user.id)
        assert len(recs) == 2

    def test_get_by_creator_and_status(self, db, sample_user):
        CreatorRecommendationRepository.create(
            db, creator_id=sample_user.id, recommendation_type="content_strategy",
            title="A", status="generated",
        )
        r2 = CreatorRecommendationRepository.create(
            db, creator_id=sample_user.id, recommendation_type="winning_pattern",
            title="B", status="accepted",
        )
        generated = CreatorRecommendationRepository.get_by_creator_and_status(
            db, sample_user.id, "generated",
        )
        assert len(generated) == 1

    def test_get_pending_recommendations(self, db, sample_user):
        CreatorRecommendationRepository.create(
            db, creator_id=sample_user.id, recommendation_type="content_strategy",
            title="A", status="generated", confidence_score=0.9,
        )
        CreatorRecommendationRepository.create(
            db, creator_id=sample_user.id, recommendation_type="winning_pattern",
            title="B", status="accepted",
        )
        pending = CreatorRecommendationRepository.get_pending_recommendations(
            db, sample_user.id,
        )
        assert len(pending) == 1
        assert pending[0].title == "A"

    def test_get_accepted_recommendations(self, db, sample_user):
        r1 = CreatorRecommendationRepository.create(
            db, creator_id=sample_user.id, recommendation_type="content_strategy",
            title="A", status="generated",
        )
        r2 = CreatorRecommendationRepository.create(
            db, creator_id=sample_user.id, recommendation_type="winning_pattern",
            title="B", status="accepted",
        )
        accepted = CreatorRecommendationRepository.get_accepted_recommendations(
            db, sample_user.id,
        )
        assert len(accepted) == 1
        assert accepted[0].id == r2.id

    def test_get_completed_recommendations(self, db, sample_user):
        CreatorRecommendationRepository.create(
            db, creator_id=sample_user.id, recommendation_type="content_strategy",
            title="A", status="completed",
        )
        CreatorRecommendationRepository.create(
            db, creator_id=sample_user.id, recommendation_type="winning_pattern",
            title="B", status="generated",
        )
        completed = CreatorRecommendationRepository.get_completed_recommendations(
            db, sample_user.id,
        )
        assert len(completed) == 1

    def test_get_by_experiment_id(self, db, sample_user):
        from app.repositories.creator_experiment_repository import (
            CreatorExperimentRepository,
        )
        exp = CreatorExperimentRepository.create(
            db, creator_id=sample_user.id, experiment_type="general",
            hypothesis="Test hypothesis",
        )
        rec = CreatorRecommendationRepository.create(
            db, creator_id=sample_user.id, recommendation_type="content_strategy",
            title="Exp rec",
        )
        CreatorRecommendationRepository.update(db, rec, experiment_id=exp.id)
        found = CreatorRecommendationRepository.get_by_experiment_id(db, exp.id)
        assert found is not None
        assert found.id == rec.id

    def test_update(self, db, sample_user):
        rec = CreatorRecommendationRepository.create(
            db, creator_id=sample_user.id, recommendation_type="content_strategy",
            title="Original",
        )
        CreatorRecommendationRepository.update(
            db, rec, title="Updated", status="accepted",
        )
        assert rec.title == "Updated"
        assert rec.status == "accepted"

    def test_delete(self, db, sample_user):
        rec = CreatorRecommendationRepository.create(
            db, creator_id=sample_user.id, recommendation_type="content_strategy",
            title="To delete",
        )
        rec_id = rec.id
        CreatorRecommendationRepository.delete(db, rec)
        assert CreatorRecommendationRepository.get_by_id(db, rec_id) is None

    def test_delete_by_creator_id(self, db, sample_user):
        CreatorRecommendationRepository.create(
            db, creator_id=sample_user.id, recommendation_type="content_strategy",
            title="A",
        )
        CreatorRecommendationRepository.create(
            db, creator_id=sample_user.id, recommendation_type="winning_pattern",
            title="B",
        )
        CreatorRecommendationRepository.delete_by_creator_id(db, sample_user.id)
        assert len(CreatorRecommendationRepository.get_by_creator_id(db, sample_user.id)) == 0

    def test_count_by_creator_and_type(self, db, sample_user):
        CreatorRecommendationRepository.create(
            db, creator_id=sample_user.id, recommendation_type="content_strategy", title="A",
        )
        CreatorRecommendationRepository.create(
            db, creator_id=sample_user.id, recommendation_type="content_strategy", title="B",
        )
        assert CreatorRecommendationRepository.count_by_creator_and_type(
            db, sample_user.id, "content_strategy",
        ) == 2
        assert CreatorRecommendationRepository.count_by_creator_and_type(
            db, sample_user.id, "winning_pattern",
        ) == 0

    def test_count_by_creator_and_status(self, db, sample_user):
        CreatorRecommendationRepository.create(
            db, creator_id=sample_user.id, recommendation_type="content_strategy",
            title="A", status="generated",
        )
        CreatorRecommendationRepository.create(
            db, creator_id=sample_user.id, recommendation_type="winning_pattern",
            title="B", status="accepted",
        )
        CreatorRecommendationRepository.create(
            db, creator_id=sample_user.id, recommendation_type="audience_insight",
            title="C", status="completed",
        )
        assert CreatorRecommendationRepository.count_by_creator_and_status(
            db, sample_user.id, "generated",
        ) == 1
        assert CreatorRecommendationRepository.count_by_creator_and_status(
            db, sample_user.id, "completed",
        ) == 1

    def test_count_completed_success(self, db, sample_user):
        CreatorRecommendationRepository.create(
            db, creator_id=sample_user.id, recommendation_type="content_strategy",
            title="A", status="completed",
        )
        CreatorRecommendationRepository.create(
            db, creator_id=sample_user.id, recommendation_type="winning_pattern",
            title="B", status="completed",
        )
        CreatorRecommendationRepository.create(
            db, creator_id=sample_user.id, recommendation_type="audience_insight",
            title="C", status="rejected",
        )
        assert CreatorRecommendationRepository.count_completed_success(db, sample_user.id) == 2

    def test_get_success_rate(self, db, sample_user):
        assert CreatorRecommendationRepository.get_success_rate(db, sample_user.id) == 0.0
        CreatorRecommendationRepository.create(
            db, creator_id=sample_user.id, recommendation_type="content_strategy",
            title="A", status="completed",
        )
        CreatorRecommendationRepository.create(
            db, creator_id=sample_user.id, recommendation_type="winning_pattern",
            title="B", status="completed",
        )
        CreatorRecommendationRepository.create(
            db, creator_id=sample_user.id, recommendation_type="audience_insight",
            title="C", status="rejected",
        )
        rate = CreatorRecommendationRepository.get_success_rate(db, sample_user.id)
        assert rate == pytest.approx(2.0 / 3.0)


# ============================================================
# Service — generate_for_creator
# ============================================================

class TestGenerateRecommendations:

    def test_generate_no_knowledge(self, db, sample_user):
        result = CreatorRecommendationService.generate_for_creator(db, sample_user.id)
        assert result == []

    def test_generate_from_knowledge(self, db, sample_user):
        _create_knowledge_node(db, sample_user.id)
        recs = CreatorRecommendationService.generate_for_creator(db, sample_user.id)
        assert len(recs) >= 1
        assert recs[0].creator_id == sample_user.id
        assert recs[0].confidence_score > 0

    def test_generate_multiple_nodes_ranking(self, db, sample_user):
        _create_knowledge_node(
            db, sample_user.id, knowledge_type="winning_pattern",
            confidence=0.9, impact=0.9, evidence=10, validations=5,
            claim="High confidence pattern",
        )
        _create_knowledge_node(
            db, sample_user.id, knowledge_type="audience_insight",
            confidence=0.5, impact=0.3, evidence=1, validations=0,
            claim="Low confidence insight",
        )
        recs = CreatorRecommendationService.generate_for_creator(db, sample_user.id)
        assert len(recs) == 2
        assert recs[0].confidence_score >= recs[1].confidence_score

    def test_generate_with_losing_pattern(self, db, sample_user):
        _create_knowledge_node(
            db, sample_user.id, knowledge_type="losing_pattern",
            confidence=0.8, impact=0.6,
            claim="Long intros reduce retention",
        )
        recs = CreatorRecommendationService.generate_for_creator(db, sample_user.id)
        assert len(recs) == 1
        assert "Avoid:" in recs[0].title

    def test_generate_respects_max_limit(self, db, sample_user):
        for i in range(15):
            _create_knowledge_node(
                db, sample_user.id, knowledge_type="winning_pattern",
                confidence=0.9, impact=0.9, evidence=5, validations=3,
                claim=f"Pattern {i}",
            )
        recs = CreatorRecommendationService.generate_for_creator(db, sample_user.id)
        assert len(recs) <= 10

    def test_generate_with_existing_active_recommendations(self, db, sample_user):
        _create_knowledge_node(db, sample_user.id, claim="Node 1")
        _create_knowledge_node(db, sample_user.id, claim="Node 2")

        for _ in range(20):
            CreatorRecommendationRepository.create(
                db, creator_id=sample_user.id, recommendation_type="content_strategy",
                title=f"Existing rec", status="generated",
            )

        recs = CreatorRecommendationService.generate_for_creator(db, sample_user.id)
        assert len(recs) == 0

    def test_generate_empty_with_low_confidence_nodes(self, db, sample_user):
        _create_knowledge_node(
            db, sample_user.id, confidence=0.1, impact=0.1,
        )
        recs = CreatorRecommendationService.generate_for_creator(db, sample_user.id)
        assert len(recs) == 0


# ============================================================
# Service — accept / reject / complete lifecycle
# ============================================================

class TestRecommendationLifecycle:

    def test_accept_recommendation_creates_experiment(self, db, sample_user):
        _create_knowledge_node(db, sample_user.id)
        recs = CreatorRecommendationService.generate_for_creator(db, sample_user.id)
        rec = recs[0]

        result = CreatorRecommendationService.accept_recommendation(db, rec.id)
        assert result["status"] == "accepted"
        assert result["experiment_id"] is not None

        db.refresh(rec)
        assert rec.status == "accepted"
        assert rec.experiment_id == result["experiment_id"]

        experiment = (
            db.query(CreatorExperiment)
            .filter(CreatorExperiment.id == result["experiment_id"])
            .first()
        )
        assert experiment is not None
        assert experiment.creator_id == sample_user.id
        assert experiment.hypothesis == rec.title

    def test_accept_recommendation_not_found(self, db):
        with pytest.raises(ValueError, match="Recommendation not found"):
            CreatorRecommendationService.accept_recommendation(db, 9999)

    def test_accept_recommendation_wrong_status(self, db, sample_user):
        rec = CreatorRecommendationRepository.create(
            db, creator_id=sample_user.id, recommendation_type="content_strategy",
            title="Test", status="accepted",
        )
        with pytest.raises(ValueError, match="must be 'generated' to accept"):
            CreatorRecommendationService.accept_recommendation(db, rec.id)

    def test_reject_recommendation(self, db, sample_user):
        rec = CreatorRecommendationRepository.create(
            db, creator_id=sample_user.id, recommendation_type="content_strategy",
            title="Test", status="generated",
        )
        result = CreatorRecommendationService.reject_recommendation(db, rec.id)
        assert result["status"] == "rejected"
        db.refresh(rec)
        assert rec.status == "rejected"

    def test_reject_recommendation_not_found(self, db):
        with pytest.raises(ValueError, match="Recommendation not found"):
            CreatorRecommendationService.reject_recommendation(db, 9999)

    def test_reject_recommendation_wrong_status(self, db, sample_user):
        rec = CreatorRecommendationRepository.create(
            db, creator_id=sample_user.id, recommendation_type="content_strategy",
            title="Test", status="completed",
        )
        with pytest.raises(ValueError, match="must be 'generated' to reject"):
            CreatorRecommendationService.reject_recommendation(db, rec.id)

    def test_complete_recommendation(self, db, sample_user):
        rec = CreatorRecommendationRepository.create(
            db, creator_id=sample_user.id, recommendation_type="content_strategy",
            title="Test", status="accepted",
        )
        result = CreatorRecommendationService.complete_recommendation(db, rec.id)
        assert result["status"] == "completed"
        db.refresh(rec)
        assert rec.status == "completed"

    def test_complete_recommendation_not_found(self, db):
        with pytest.raises(ValueError, match="Recommendation not found"):
            CreatorRecommendationService.complete_recommendation(db, 9999)

    def test_complete_recommendation_wrong_status(self, db, sample_user):
        rec = CreatorRecommendationRepository.create(
            db, creator_id=sample_user.id, recommendation_type="content_strategy",
            title="Test", status="generated",
        )
        with pytest.raises(ValueError, match="must be 'accepted' to complete"):
            CreatorRecommendationService.complete_recommendation(db, rec.id)


# ============================================================
# Service — expiration
# ============================================================

class TestExpiration:

    def test_expire_old_recommendations(self, db, sample_user):
        rec = CreatorRecommendationRepository.create(
            db, creator_id=sample_user.id, recommendation_type="content_strategy",
            title="Old rec", status="generated",
        )
        rec.created_at = datetime(2020, 1, 1)
        db.flush()

        expired = CreatorRecommendationService.expire_old_recommendations(
            db, sample_user.id, days=7,
        )
        assert expired == 1
        db.refresh(rec)
        assert rec.status == "expired"

    def test_expire_only_generated_recommendations(self, db, sample_user):
        rec1 = CreatorRecommendationRepository.create(
            db, creator_id=sample_user.id, recommendation_type="content_strategy",
            title="Old generated", status="generated",
        )
        rec1.created_at = datetime(2020, 1, 1)
        rec2 = CreatorRecommendationRepository.create(
            db, creator_id=sample_user.id, recommendation_type="winning_pattern",
            title="Old accepted", status="accepted",
        )
        rec2.created_at = datetime(2020, 1, 1)
        db.flush()

        expired = CreatorRecommendationService.expire_old_recommendations(
            db, sample_user.id, days=7,
        )
        assert expired == 1
        db.refresh(rec1)
        db.refresh(rec2)
        assert rec1.status == "expired"
        assert rec2.status == "accepted"

    def test_expire_no_old_recommendations(self, db, sample_user):
        CreatorRecommendationRepository.create(
            db, creator_id=sample_user.id, recommendation_type="content_strategy",
            title="Recent rec", status="generated",
        )
        expired = CreatorRecommendationService.expire_old_recommendations(
            db, sample_user.id, days=30,
        )
        assert expired == 0


# ============================================================
# Service — evaluate_recommendation_feedback (feedback loop)
# ============================================================

class TestFeedbackLoop:

    def test_feedback_validated_completes_recommendation(self, db, sample_user):
        from app.repositories.creator_experiment_repository import (
            CreatorExperimentRepository,
        )

        exp = CreatorExperimentRepository.create(
            db, creator_id=sample_user.id, experiment_type="general",
            hypothesis="Test",
        )
        CreatorExperimentRepository.update(
            db, exp, status="evaluated", validation="validated",
        )
        rec = CreatorRecommendationRepository.create(
            db, creator_id=sample_user.id, recommendation_type="content_strategy",
            title="Test", status="accepted",
        )
        CreatorRecommendationRepository.update(db, rec, experiment_id=exp.id)

        result = CreatorRecommendationService.evaluate_recommendation_feedback(
            db, exp.id,
        )
        assert result["status"] == "completed"
        assert result["validation"] == "validated"
        db.refresh(rec)
        assert rec.status == "completed"

    def test_feedback_failed_completes_recommendation(self, db, sample_user):
        from app.repositories.creator_experiment_repository import (
            CreatorExperimentRepository,
        )

        exp = CreatorExperimentRepository.create(
            db, creator_id=sample_user.id, experiment_type="general",
            hypothesis="Test",
        )
        CreatorExperimentRepository.update(
            db, exp, status="evaluated", validation="failed",
        )
        rec = CreatorRecommendationRepository.create(
            db, creator_id=sample_user.id, recommendation_type="content_strategy",
            title="Test", status="accepted",
        )
        CreatorRecommendationRepository.update(db, rec, experiment_id=exp.id)

        result = CreatorRecommendationService.evaluate_recommendation_feedback(
            db, exp.id,
        )
        assert result["status"] == "completed"
        assert result["validation"] == "failed"
        db.refresh(rec)
        assert rec.status == "completed"

    def test_feedback_no_recommendation_linked(self, db, sample_user):
        from app.repositories.creator_experiment_repository import (
            CreatorExperimentRepository,
        )

        exp = CreatorExperimentRepository.create(
            db, creator_id=sample_user.id, experiment_type="general",
            hypothesis="Test",
        )
        result = CreatorRecommendationService.evaluate_recommendation_feedback(
            db, exp.id,
        )
        assert result["status"] == "no_recommendation"
        assert result["recommendation_id"] is None


# ============================================================
# Service — success rate and sync
# ============================================================

class TestSuccessRate:

    def test_success_rate_empty(self, db, sample_user):
        result = CreatorRecommendationService.get_success_rate(db, sample_user.id)
        assert result["total_completed"] == 0
        assert result["total_rejected"] == 0
        assert result["success_rate"] == 0.0

    def test_success_rate_with_data(self, db, sample_user):
        CreatorRecommendationRepository.create(
            db, creator_id=sample_user.id, recommendation_type="content_strategy",
            title="A", status="completed",
        )
        CreatorRecommendationRepository.create(
            db, creator_id=sample_user.id, recommendation_type="winning_pattern",
            title="B", status="completed",
        )
        CreatorRecommendationRepository.create(
            db, creator_id=sample_user.id, recommendation_type="audience_insight",
            title="C", status="rejected",
        )
        result = CreatorRecommendationService.get_success_rate(db, sample_user.id)
        assert result["total_completed"] == 2
        assert result["total_rejected"] == 1
        assert result["success_rate"] == pytest.approx(2.0 / 3.0, abs=0.001)


class TestSyncRecommendations:

    def test_sync_expires_and_generates(self, db, sample_user):
        rec = CreatorRecommendationRepository.create(
            db, creator_id=sample_user.id, recommendation_type="content_strategy",
            title="Old rec", status="generated",
        )
        rec.created_at = datetime(2020, 1, 1)
        _create_knowledge_node(db, sample_user.id, claim="Active pattern")
        db.flush()

        result = CreatorRecommendationService.sync_recommendations(db, sample_user.id)
        assert result["expired"] == 1
        assert result["generated"] >= 1


# ============================================================
# Service — edge cases
# ============================================================

class TestEdgeCases:

    def test_generate_duplicate_knowledge_types(self, db, sample_user):
        _create_knowledge_node(
            db, sample_user.id, knowledge_type="winning_pattern",
            confidence=0.8,
            claim="Short-form content is best",
        )
        _create_knowledge_node(
            db, sample_user.id, knowledge_type="winning_pattern",
            confidence=0.7,
            claim="Short-form content works well",
        )
        recs = CreatorRecommendationService.generate_for_creator(db, sample_user.id)
        assert len(recs) == 2

    def test_generate_no_knowledge_ids_in_source(self, db, sample_user):
        _create_knowledge_node(db, sample_user.id)
        recs = CreatorRecommendationService.generate_for_creator(db, sample_user.id)
        assert len(recs) >= 1
        assert recs[0].source_knowledge_ids is not None
        assert len(recs[0].source_knowledge_ids) >= 1

    def test_accept_recommendation_with_missing_knowledge_ids(self, db, sample_user):
        rec = CreatorRecommendationRepository.create(
            db, creator_id=sample_user.id, recommendation_type="content_strategy",
            title="Test rec",
            source_knowledge_ids=[9999],
            expected_outcome={"views_comparison": "higher"},
        )
        result = CreatorRecommendationService.accept_recommendation(db, rec.id)
        assert result["status"] == "accepted"
        assert result["experiment_id"] is not None

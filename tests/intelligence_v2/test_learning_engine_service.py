import pytest

from app.services.intelligence_v2.learning_engine_service import LearningEngineService
from app.models.creator_recommendation import CreatorRecommendation
from app.models.creator_experiment import CreatorExperiment


class TestLearningEngineService:

    def test_create_experiment_from_recommendation(self, db, sample_user):
        rec = CreatorRecommendation(
            creator_id=sample_user.id,
            recommendation_type="content_strategy",
            title="Test recommendation",
            description="Test description",
        )
        db.add(rec)
        db.flush()
        db.refresh(rec)

        exp = LearningEngineService.create_experiment_from_recommendation(
            db=db, creator_id=sample_user.id,
            recommendation_id=rec.id,
            experiment_type="general",
            hypothesis="Testing hypothesis",
        )
        assert exp["recommendation_id"] == rec.id
        assert exp["experiment_type"] == "general"

    def test_create_experiment_nonexistent_recommendation(self, db, sample_user):
        result = LearningEngineService.create_experiment_from_recommendation(
            db=db, creator_id=sample_user.id,
            recommendation_id=99999, experiment_type="general",
            hypothesis="test",
        )
        assert result["recommendation_id"] == 99999

    def test_start_experiment(self, db, sample_user):
        exp = CreatorExperiment(
            creator_id=sample_user.id,
            experiment_type="general",
            hypothesis="Test",
            status="planned",
        )
        db.add(exp)
        db.flush()
        db.refresh(exp)

        result = LearningEngineService.start_experiment(
            db=db, creator_id=sample_user.id, experiment_id=exp.id,
        )
        assert result["status"] == "in_progress"

    def test_start_experiment_nonexistent(self, db, sample_user):
        result = LearningEngineService.start_experiment(
            db=db, creator_id=sample_user.id, experiment_id=99999,
        )
        assert "error" in result

    def test_record_feedback_marks_recommendation(self, db, sample_user):
        rec = CreatorRecommendation(
            creator_id=sample_user.id,
            recommendation_type="content_strategy",
            title="Test rec", description="desc",
        )
        db.add(rec)
        db.flush()
        db.refresh(rec)

        result = LearningEngineService.record_feedback(
            db=db, creator_id=sample_user.id,
            recommendation_id=rec.id, feedback_type="accepted",
        )
        assert result["recommendation_id"] == rec.id
        assert result["feedback_type"] == "accepted"

    def test_record_feedback_nonexistent(self, db, sample_user):
        result = LearningEngineService.record_feedback(
            db=db, creator_id=sample_user.id,
            recommendation_id=99999, feedback_type="accepted",
        )
        assert "error" in result

    def test_record_feedback_invalid_type(self, db, sample_user):
        result = LearningEngineService.record_feedback(
            db=db, creator_id=sample_user.id,
            recommendation_id=1, feedback_type="invalid_type",
        )
        assert "error" in result

    def test_compute_success_rate_no_experiments(self, db, sample_user):
        result = LearningEngineService.compute_success_rate(
            db=db, creator_id=sample_user.id,
        )
        assert result["total"] == 0

    def test_compute_success_rate_with_experiments(self, db, sample_user):
        for i in range(3):
            exp = CreatorExperiment(
                creator_id=sample_user.id,
                experiment_type="general",
                hypothesis=f"Test {i}",
                status="evaluated",
                validation="validated" if i < 2 else "failed",
            )
            db.add(exp)
        db.flush()

        result = LearningEngineService.compute_success_rate(
            db=db, creator_id=sample_user.id,
        )
        assert result["total"] == 3
        assert result["validated"] == 2
        assert result["failed"] == 1

    def test_compute_roi_no_experiments(self, db, sample_user):
        result = LearningEngineService.compute_roi(
            db=db, creator_id=sample_user.id,
        )
        assert result["total_experiments"] == 0

    def test_get_experiment_history(self, db, sample_user):
        exp = CreatorExperiment(
            creator_id=sample_user.id,
            experiment_type="general",
            hypothesis="Test history",
            status="planned",
        )
        db.add(exp)
        db.flush()

        history = LearningEngineService.get_experiment_history(
            db=db, creator_id=sample_user.id,
        )
        assert len(history) >= 1
        assert history[0]["hypothesis"] == "Test history"

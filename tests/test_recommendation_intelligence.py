from datetime import datetime, timedelta, timezone

import pytest

from app.models.recommendation import Recommendation
from app.repositories.recommendation_repository import RecommendationRepository
from app.repositories.recommendation_feedback_repository import (
    RecommendationFeedbackRepository,
)
from app.services.recommendation_feedback_service import (
    RecommendationFeedbackService,
)


def _create_rec(db, user_id, content, rec_type="content"):
    content_hash = Recommendation.compute_hash(rec_type, content)
    return RecommendationRepository.create(
        db,
        user_id=user_id,
        recommendation_type=rec_type,
        content=content,
        content_hash=content_hash,
    )


def _add_feedback(db, rec_id, user_id, feedback_type):
    return RecommendationFeedbackService.submit_feedback(
        db=db,
        recommendation_id=rec_id,
        user_id=user_id,
        feedback_type=feedback_type,
    )


def _create_recs_same_batch(db, user_id, contents, rec_type="content"):
    """Create multiple recs sharing the exact same created_at timestamp."""
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    recs = []
    for c in contents:
        content_hash = Recommendation.compute_hash(rec_type, c)
        rec = Recommendation(
            user_id=user_id,
            recommendation_type=rec_type,
            content=c,
            content_hash=content_hash,
            confidence=0.85,
            created_at=now,
        )
        db.add(rec)
        recs.append(rec)
    db.flush()
    for r in recs:
        db.refresh(r)
    return recs


class TestRecommendationDedup:

    def test_content_hash_deterministic(self):
        h1 = Recommendation.compute_hash("content", "hello world")
        h2 = Recommendation.compute_hash("content", "hello world")
        assert h1 == h2

    def test_content_hash_differs_for_different_content(self):
        h1 = Recommendation.compute_hash("content", "hello world")
        h2 = Recommendation.compute_hash("content", "goodbye world")
        assert h1 != h2

    def test_content_hash_differs_for_different_type(self):
        h1 = Recommendation.compute_hash("content", "hello world")
        h2 = Recommendation.compute_hash("upload", "hello world")
        assert h1 != h2

    def test_duplicate_recommendation_returns_existing(self, db, sample_user):
        rec1 = _create_rec(
            db, sample_user.id, "Make more tutorials about Python",
            rec_type="content",
        )
        assert rec1.id is not None

        dup = RecommendationRepository.get_by_user_and_hash(
            db,
            sample_user.id,
            Recommendation.compute_hash("content", "Make more tutorials about Python"),
        )
        assert dup is not None
        assert dup.id == rec1.id

    def test_different_recommendation_creates_new_row(self, db, sample_user):
        rec1 = _create_rec(db, sample_user.id, "Content A")
        rec2 = _create_rec(db, sample_user.id, "Content B")
        assert rec1.id != rec2.id

    def test_get_by_user_and_hash_returns_none_for_missing(self, db, sample_user):
        result = RecommendationRepository.get_by_user_and_hash(
            db, sample_user.id, "nonexistent_hash"
        )
        assert result is None

    def test_get_by_user_and_hash_user_isolation(self, db, sample_user):
        _create_rec(db, sample_user.id, "Some content")
        other_hash = Recommendation.compute_hash("content", "Some content")
        result = RecommendationRepository.get_by_user_and_hash(db, 99999, other_hash)
        assert result is None


class TestFeedbackFiltering:

    def test_latest_batch_excludes_not_useful(self, db, sample_user):
        recs = _create_recs_same_batch(db, sample_user.id, ["Rec 0", "Rec 1", "Rec 2"])
        _add_feedback(db, recs[0].id, sample_user.id, "not_useful")

        batch = RecommendationRepository.get_latest_batch(db, sample_user.id)
        ids = [r.id for r in batch]
        assert recs[0].id not in ids
        assert recs[1].id in ids
        assert recs[2].id in ids

    def test_latest_batch_excludes_applied(self, db, sample_user):
        recs = _create_recs_same_batch(db, sample_user.id, ["Rec 0", "Rec 1", "Rec 2"])
        _add_feedback(db, recs[0].id, sample_user.id, "applied")

        batch = RecommendationRepository.get_latest_batch(db, sample_user.id)
        ids = [r.id for r in batch]
        assert recs[0].id not in ids
        assert recs[1].id in ids
        assert recs[2].id in ids

    def test_latest_batch_keeps_remind_later(self, db, sample_user):
        recs = _create_recs_same_batch(db, sample_user.id, ["Rec 0", "Rec 1", "Rec 2"])
        _add_feedback(db, recs[0].id, sample_user.id, "remind_later")

        batch = RecommendationRepository.get_latest_batch(db, sample_user.id)
        ids = [r.id for r in batch]
        assert recs[0].id in ids
        assert recs[1].id in ids
        assert recs[2].id in ids

    def test_latest_batch_keeps_no_feedback(self, db, sample_user):
        recs = _create_recs_same_batch(db, sample_user.id, ["Rec 0", "Rec 1", "Rec 2"])

        batch = RecommendationRepository.get_latest_batch(db, sample_user.id)
        ids = [r.id for r in batch]
        for r in recs:
            assert r.id in ids

    def test_latest_batch_exclude_off_returns_all(self, db, sample_user):
        recs = _create_recs_same_batch(db, sample_user.id, ["Rec 0", "Rec 1", "Rec 2"])
        _add_feedback(db, recs[0].id, sample_user.id, "not_useful")
        _add_feedback(db, recs[1].id, sample_user.id, "applied")

        batch = RecommendationRepository.get_latest_batch(
            db, sample_user.id, exclude_negative_feedback=False,
        )
        ids = [r.id for r in batch]
        for r in recs:
            assert r.id in ids

    def test_latest_batch_only_current_batch(self, db, sample_user):
        old_rec = _create_rec(db, sample_user.id, "Old rec")
        old_rec.created_at = old_rec.created_at - timedelta(seconds=10)
        db.flush()

        new_recs = _create_recs_same_batch(
            db, sample_user.id, ["New rec 0", "New rec 1"],
        )

        batch = RecommendationRepository.get_latest_batch(db, sample_user.id)
        ids = [r.id for r in batch]
        assert old_rec.id not in ids
        for r in new_recs:
            assert r.id in ids

    def test_feedback_filtering_combined(self, db, sample_user):
        recs = _create_recs_same_batch(
            db, sample_user.id, ["Rec 0", "Rec 1", "Rec 2", "Rec 3", "Rec 4"],
        )
        _add_feedback(db, recs[0].id, sample_user.id, "not_useful")
        _add_feedback(db, recs[1].id, sample_user.id, "applied")
        _add_feedback(db, recs[2].id, sample_user.id, "remind_later")

        batch = RecommendationRepository.get_latest_batch(db, sample_user.id)
        ids = [r.id for r in batch]
        assert recs[0].id not in ids
        assert recs[1].id not in ids
        assert recs[2].id in ids
        assert recs[3].id in ids
        assert recs[4].id in ids


class TestRepositorySQLFiltering:

    def test_get_by_recommendation_filters_by_user_in_sql(self, db, sample_user):
        from app.models.recommendation_feedback import RecommendationFeedback as FBModel

        rec = _create_rec(db, sample_user.id, "Test content")

        fb = FBModel(
            recommendation_id=rec.id,
            user_id=sample_user.id,
            feedback_type="applied",
        )
        db.add(fb)
        db.flush()

        fb_other = FBModel(
            recommendation_id=rec.id,
            user_id=sample_user.id + 1,
            feedback_type="not_useful",
        )
        db.add(fb_other)
        db.flush()

        result = RecommendationFeedbackRepository.get_by_recommendation(
            db, rec.id, user_id=sample_user.id,
        )
        assert len(result) == 1
        assert result[0].feedback_type == "applied"


class TestServiceDedup:

    def test_generate_recommendations_skips_deterministic_duplicates(
        self, db, sample_user,
    ):
        from app.services.ai_engine.recommendation_service import (
            RecommendationService,
        )
        from app.services.intelligence_recommendation_service import (
            IntelligenceRecommendationService,
        )
        from unittest.mock import patch, MagicMock

        mock_rec = MagicMock()
        mock_rec.title = "Test recommendation"
        mock_rec.description = "Try posting AI content"
        mock_rec.reasoning = "AI content performs 2x better"
        mock_rec.recommendation_type = "content"
        mock_rec.confidence_score = 0.85

        with (
            patch("app.services.ai_engine.recommendation_service.DecisionEngineService.compute_all_scores"),
            patch(
                "app.services.ai_engine.recommendation_service.IntelligenceRecommendationService.generate_structured_recommendations",
                return_value=[mock_rec],
            ),
        ):
            recs1 = RecommendationService.generate_recommendations(
                db, sample_user.id,
            )
            assert len(recs1) > 0

            recs2 = RecommendationService.generate_recommendations(
                db, sample_user.id,
            )
            assert len(recs2) == 0

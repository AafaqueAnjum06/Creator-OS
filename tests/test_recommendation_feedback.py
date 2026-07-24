import pytest

from app.models.recommendation import Recommendation
from app.repositories.recommendation_feedback_repository import (
    RecommendationFeedbackRepository,
)
from app.services.recommendation_feedback_service import (
    RecommendationFeedbackService,
)


def _create_test_recommendation(db, user_id):
    content = "Try making a tutorial about topic X"
    rec = Recommendation(
        user_id=user_id,
        recommendation_type="content_idea",
        content=content,
        content_hash=Recommendation.compute_hash("content_idea", content),
        confidence=0.85,
    )
    db.add(rec)
    db.flush()
    db.refresh(rec)
    return rec


def test_submit_applied_feedback(db, sample_user):
    rec = _create_test_recommendation(db, sample_user.id)

    result = RecommendationFeedbackService.submit_feedback(
        db=db,
        recommendation_id=rec.id,
        user_id=sample_user.id,
        feedback_type="applied",
    )

    assert result["feedback_type"] == "applied"
    assert result["recommendation_id"] == rec.id


def test_submit_not_useful_feedback(db, sample_user):
    rec = _create_test_recommendation(db, sample_user.id)

    result = RecommendationFeedbackService.submit_feedback(
        db=db,
        recommendation_id=rec.id,
        user_id=sample_user.id,
        feedback_type="not_useful",
    )

    assert result["feedback_type"] == "not_useful"


def test_submit_remind_later_feedback(db, sample_user):
    rec = _create_test_recommendation(db, sample_user.id)

    result = RecommendationFeedbackService.submit_feedback(
        db=db,
        recommendation_id=rec.id,
        user_id=sample_user.id,
        feedback_type="remind_later",
    )

    assert result["feedback_type"] == "remind_later"


def test_submit_feedback_with_related_video(db, sample_user):
    rec = _create_test_recommendation(db, sample_user.id)

    result = RecommendationFeedbackService.submit_feedback(
        db=db,
        recommendation_id=rec.id,
        user_id=sample_user.id,
        feedback_type="applied",
        related_video_id="dQw4w9WgXcQ",
    )

    assert result["related_video_id"] == "dQw4w9WgXcQ"


def test_submit_feedback_with_metrics(db, sample_user):
    rec = _create_test_recommendation(db, sample_user.id)

    result = RecommendationFeedbackService.submit_feedback(
        db=db,
        recommendation_id=rec.id,
        user_id=sample_user.id,
        feedback_type="applied",
        result_metrics={"views": 1500, "likes": 120},
    )

    assert result["feedback_type"] == "applied"


def test_submit_feedback_invalid_type(db, sample_user):
    rec = _create_test_recommendation(db, sample_user.id)

    with pytest.raises(ValueError, match="Invalid feedback_type"):
        RecommendationFeedbackService.submit_feedback(
            db=db,
            recommendation_id=rec.id,
            user_id=sample_user.id,
            feedback_type="invalid_type",
        )


def test_submit_feedback_nonexistent_recommendation(db, sample_user):
    with pytest.raises(ValueError, match="Recommendation .* not found"):
        RecommendationFeedbackService.submit_feedback(
            db=db,
            recommendation_id=99999,
            user_id=sample_user.id,
            feedback_type="applied",
        )


def test_submit_feedback_wrong_user(db, sample_user):
    rec = _create_test_recommendation(db, sample_user.id)

    with pytest.raises(ValueError, match="does not belong to this user"):
        RecommendationFeedbackService.submit_feedback(
            db=db,
            recommendation_id=rec.id,
            user_id=99999,
            feedback_type="applied",
        )


def test_get_feedback_for_recommendation(db, sample_user):
    rec = _create_test_recommendation(db, sample_user.id)

    RecommendationFeedbackService.submit_feedback(
        db=db,
        recommendation_id=rec.id,
        user_id=sample_user.id,
        feedback_type="applied",
    )

    feedbacks = RecommendationFeedbackService.get_feedback_for_recommendation(
        db=db,
        recommendation_id=rec.id,
        user_id=sample_user.id,
    )

    assert len(feedbacks) == 1
    assert feedbacks[0]["feedback_type"] == "applied"


def test_first_submission_creates_row(db, sample_user):
    rec = _create_test_recommendation(db, sample_user.id)

    RecommendationFeedbackService.submit_feedback(
        db=db,
        recommendation_id=rec.id,
        user_id=sample_user.id,
        feedback_type="applied",
    )

    fb = RecommendationFeedbackRepository.get_by_recommendation_and_user(
        db, rec.id, sample_user.id,
    )
    assert fb is not None
    assert fb.feedback_type == "applied"


def test_second_submission_updates_same_row(db, sample_user):
    rec = _create_test_recommendation(db, sample_user.id)

    RecommendationFeedbackService.submit_feedback(
        db=db,
        recommendation_id=rec.id,
        user_id=sample_user.id,
        feedback_type="applied",
    )

    RecommendationFeedbackService.submit_feedback(
        db=db,
        recommendation_id=rec.id,
        user_id=sample_user.id,
        feedback_type="not_useful",
    )

    fb = RecommendationFeedbackRepository.get_by_recommendation_and_user(
        db, rec.id, sample_user.id,
    )
    assert fb is not None
    assert fb.feedback_type == "not_useful"

    all_rows = RecommendationFeedbackRepository.get_by_recommendation(
        db, rec.id,
    )
    assert len(all_rows) == 1


def test_refresh_returns_existing_feedback(db, sample_user):
    rec = _create_test_recommendation(db, sample_user.id)

    RecommendationFeedbackService.submit_feedback(
        db=db,
        recommendation_id=rec.id,
        user_id=sample_user.id,
        feedback_type="remind_later",
    )
    db.commit()

    feedback_map = RecommendationFeedbackService.get_user_feedback_map(
        db, sample_user.id,
    )
    assert rec.id in feedback_map
    assert feedback_map[rec.id] == "remind_later"


def test_duplicate_constraint_prevents_duplicate_rows(db, sample_user):
    from sqlalchemy.exc import IntegrityError

    from app.models.recommendation_feedback import RecommendationFeedback as FBModel

    rec = _create_test_recommendation(db, sample_user.id)

    fb1 = FBModel(
        recommendation_id=rec.id,
        user_id=sample_user.id,
        feedback_type="applied",
    )
    db.add(fb1)
    db.flush()

    fb2 = FBModel(
        recommendation_id=rec.id,
        user_id=sample_user.id,
        feedback_type="not_useful",
    )
    db.add(fb2)
    with pytest.raises(IntegrityError):
        db.flush()
    db.rollback()

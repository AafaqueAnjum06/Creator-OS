"""
Regression tests for batch query bug.

The get_latest_batch() methods in AIInsightRepository and
RecommendationRepository previously used exact timestamp matching:
    created_at == MAX(created_at)

This only returned 1 row because each row has a different microsecond
timestamp (e.g. 22:10:32.371700 vs 22:10:32.723664).

The fix uses a time window:
    created_at >= MAX(created_at) - timedelta(seconds=5)

If a future change reverts to exact matching, these tests MUST fail.
"""
import pytest
from datetime import datetime, timedelta, timezone

from app.repositories.ai_insight_repository import AIInsightRepository
from app.repositories.recommendation_repository import RecommendationRepository
from app.models.ai_insight import AIInsight
from app.models.recommendation import Recommendation
from app.models.channel import Channel
from app.models.video import Video
from app.models.video_analytics import VideoAnalytics


@pytest.fixture
def user_with_insights_and_recs(db, sample_user):
    """
    Create a user with multiple insights and recommendations
    at staggered microsecond timestamps (simulating real batch creation).
    """
    user = sample_user

    # Create insights at staggered timestamps (differing by microseconds)
    insight_data = [
        ("Insight 1 - performance", "performance", "high"),
        ("Insight 2 - topic advice", "topic", "high"),
        ("Insight 3 - growth trend", "growth", "medium"),
        ("Insight 4 - upload timing", "upload", "medium"),
    ]
    insights = []
    base_time = datetime(2026, 7, 1, 22, 10, 32, tzinfo=timezone.utc)
    for i, (title, insight_type, priority) in enumerate(insight_data):
        insight = AIInsight(
            user_id=user.id,
            type=insight_type,
            title=title,
            description=f"Description for {title}",
            priority=priority,
            confidence=0.85,
            source="deterministic",
            created_at=base_time + timedelta(microseconds=i * 350000),  # 350ms apart
        )
        db.add(insight)
        insights.append(insight)
    db.flush()

    # Create recommendations at staggered timestamps
    rec_data = [
        ("Create more content about topic X", "content", 0.85),
        ("Double down on 'master' content", "topic", 0.75),
        ("Upload on Saturday", "upload", 0.70),
        ("Your channel is growing", "optimization", 0.65),
        ("Focus on Education content", "optimization", 0.60),
    ]
    recs = []
    base_rec_time = datetime(2026, 7, 1, 22, 10, 37, tzinfo=timezone.utc)
    for i, (content, rec_type, confidence) in enumerate(rec_data):
        rec = Recommendation(
            user_id=user.id,
            recommendation_type=rec_type,
            content=content,
            content_hash=Recommendation.compute_hash(rec_type, content),
            confidence=confidence,
            created_at=base_rec_time + timedelta(microseconds=i * 520000),  # 520ms apart
        )
        db.add(rec)
        recs.append(rec)
    db.flush()

    return {
        "user": user,
        "insights": insights,
        "recommendations": recs,
    }


class TestBatchQueryRegression:

    def test_insight_batch_returns_all_rows(self, db, user_with_insights_and_recs):
        """get_latest_batch MUST return ALL insights from the batch."""
        user_id = user_with_insights_and_recs["user"].id
        results = AIInsightRepository.get_latest_batch(db, user_id)
        assert len(results) == 4, (
            f"Expected 4 insights, got {len(results)}. "
            "Batch query likely uses exact timestamp match instead of window."
        )

    def test_recommendation_batch_returns_all_rows(self, db, user_with_insights_and_recs):
        """get_latest_batch MUST return ALL recommendations from the batch."""
        user_id = user_with_insights_and_recs["user"].id
        results = RecommendationRepository.get_latest_batch(db, user_id)
        assert len(results) == 5, (
            f"Expected 5 recommendations, got {len(results)}. "
            "Batch query likely uses exact timestamp match instead of window."
        )

    def test_batch_excludes_older_data(self, db, user_with_insights_and_recs):
        """
        Old data (beyond the time window) must NOT appear in latest batch.
        """
        user_id = user_with_insights_and_recs["user"].id

        # Add an old insight well outside the window
        old_insight = AIInsight(
            user_id=user_id,
            type="performance",
            title="Old stale insight",
            description="Should not appear",
            priority="low",
            confidence=0.1,
            source="deterministic",
            created_at=datetime(2026, 1, 1, tzinfo=timezone.utc),
        )
        db.add(old_insight)
        db.flush()

        results = AIInsightRepository.get_latest_batch(db, user_id)
        titles = [r.title for r in results]
        assert "Old stale insight" not in titles, (
            "Old data should not appear in latest batch"
        )
        # Still returns all 4 latest
        assert len(results) == 4, (
            f"Expected 4, got {len(results)}. Old data leaked into batch."
        )

    def test_batch_correct_ordering(self, db, user_with_insights_and_recs):
        """Insights should be ordered by priority ASC, recs by confidence DESC."""
        user_id = user_with_insights_and_recs["user"].id

        insights = AIInsightRepository.get_latest_batch(db, user_id)
        priorities = [i.priority for i in insights]
        priority_order = {"high": 0, "medium": 1, "low": 2}
        priority_values = [priority_order[p] for p in priorities]
        assert priority_values == sorted(priority_values), (
            f"Insights not ordered by priority ASC: {priorities}"
        )

        recs = RecommendationRepository.get_latest_batch(db, user_id)
        confidences = [r.confidence for r in recs]
        assert confidences == sorted(confidences, reverse=True), (
            f"Recommendations not ordered by confidence DESC: {confidences}"
        )

    def test_second_batch_independent_from_first(self, db, user_with_insights_and_recs):
        """
        A second batch must not be mixed with the first batch.
        """
        user_id = user_with_insights_and_recs["user"].id

        # First batch results
        first_batch = AIInsightRepository.get_latest_batch(db, user_id)
        first_count = len(first_batch)

        # Create a second batch with a later timestamp
        later_time = datetime(2026, 7, 2, 10, 0, 0, tzinfo=timezone.utc)
        new_insight = AIInsight(
            user_id=user_id,
            type="performance",
            title="Second batch insight",
            description="From a later analysis run",
            priority="high",
            confidence=0.9,
            source="llm",
            created_at=later_time,
        )
        new_insight2 = AIInsight(
            user_id=user_id,
            type="topic",
            title="Second batch insight 2",
            description="Also from later run",
            priority="medium",
            confidence=0.8,
            source="llm",
            created_at=later_time + timedelta(microseconds=500000),
        )
        db.add(new_insight)
        db.add(new_insight2)
        db.flush()

        # Second batch results — must contain only the 2 new insights
        second_batch = AIInsightRepository.get_latest_batch(db, user_id)
        assert len(second_batch) == 2, (
            f"Expected 2, got {len(second_batch)}. "
            "Batches are mixed together."
        )
        titles = [i.title for i in second_batch]
        assert "Second batch insight" in titles
        assert "Second batch insight 2" in titles

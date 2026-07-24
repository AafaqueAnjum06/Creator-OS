from datetime import datetime, timedelta, timezone

from app.models.channel import Channel
from app.models.video import Video
from app.models.video_analytics_snapshot import VideoAnalyticsSnapshot
from app.services.creator_score_service import CreatorScoreService

CS = CreatorScoreService


def test_new_creator_no_channels_returns_zero_growth(db, sample_user):
    score = CS.calculate_and_save(db, sample_user.id)
    assert score["growth_score"] == 0.0


def test_new_creator_no_meaningful_history_still_zero_growth(db, sample_user):
    channel = Channel(
        youtube_channel_id="cz1", title="Test",
        subscriber_count=50, video_count=0, view_count=500,
        user_id=sample_user.id,
    )
    db.add(channel)
    db.flush()

    score = CS.calculate_and_save(db, sample_user.id)
    assert score["growth_score"] == 0.0


def test_creator_with_subscribers_above_threshold_gets_growth(db, sample_user):
    channel = Channel(
        youtube_channel_id="cz2", title="Test",
        subscriber_count=500, video_count=10, view_count=100000,
        user_id=sample_user.id,
    )
    db.add(channel)
    db.flush()

    score = CS.calculate_and_save(db, sample_user.id)
    assert score["growth_score"] > 0.0
    assert score["growth_score"] <= 100.0


def test_creator_with_views_above_threshold_gets_growth(db, sample_user):
    channel = Channel(
        youtube_channel_id="cz3", title="Test",
        subscriber_count=50, video_count=10, view_count=100000,
        user_id=sample_user.id,
    )
    db.add(channel)
    db.flush()

    score = CS.calculate_and_save(db, sample_user.id)
    assert score["growth_score"] > 0.0


def test_creator_with_has_comparison_gets_growth_even_with_low_subs(db, sample_user):
    channel = Channel(
        youtube_channel_id="cz4", title="Test",
        subscriber_count=50, video_count=1, view_count=1000,
        user_id=sample_user.id,
    )
    db.add(channel)
    db.flush()

    video = Video(
        youtube_video_id="cv1", title="V", description="",
        published_at=datetime.now(timezone.utc) - timedelta(days=30),
        channel_id=channel.id,
    )
    db.add(video)
    db.flush()

    now = datetime.now(timezone.utc)
    old_snap = VideoAnalyticsSnapshot(
        video_id=video.id, views=100, likes=10, comments=1,
        fetched_at=now - timedelta(days=14),
    )
    new_snap = VideoAnalyticsSnapshot(
        video_id=video.id, views=200, likes=20, comments=2,
        fetched_at=now - timedelta(days=1),
    )
    db.add(old_snap)
    db.add(new_snap)
    db.flush()

    score = CS.calculate_and_save(db, sample_user.id)
    assert score["growth_score"] > 0.0


def test_multi_channel_aggregates_subscribers_and_views(db, sample_user):
    c1 = Channel(
        youtube_channel_id="cz5a", title="A",
        subscriber_count=100, video_count=0, view_count=0,
        user_id=sample_user.id,
    )
    c2 = Channel(
        youtube_channel_id="cz5b", title="B",
        subscriber_count=900, video_count=0, view_count=0,
        user_id=sample_user.id,
    )
    db.add(c1)
    db.add(c2)
    db.flush()

    score = CS.calculate_and_save(db, sample_user.id)
    assert score["growth_score"] > 0.0


def test_single_channel_behavior_unchanged(db, sample_user):
    c = Channel(
        youtube_channel_id="cz6", title="Test",
        subscriber_count=500, video_count=5, view_count=50000,
        user_id=sample_user.id,
    )
    db.add(c)
    db.flush()

    score = CS.calculate_and_save(db, sample_user.id)
    assert score["growth_score"] > 0.0
    assert score["score"] > 0.0
    assert "topic_score" not in score
    assert "content_intelligence_score" in score


def test_topic_score_not_returned_in_api_response(db, sample_user):
    score = CS.calculate_and_save(db, sample_user.id)
    assert "topic_score" not in score

    fetched = CS.get_score(db, sample_user.id)
    assert fetched is not None
    assert "topic_score" not in fetched


def test_topic_score_not_in_db_model(db, sample_user):
    cs = CS.calculate_and_save(db, sample_user.id)
    from app.repositories.creator_score_repository import CreatorScoreRepository

    record = CreatorScoreRepository.get_by_user_id(db, sample_user.id)
    assert record is not None
    assert not hasattr(record, "topic_score")


def test_overall_score_weighted_correctly(db, sample_user):
    Channel(
        youtube_channel_id="cz7", title="Test",
        subscriber_count=500, video_count=10, view_count=100000,
        user_id=sample_user.id,
    )
    db.flush()

    score = CS.calculate_and_save(db, sample_user.id)
    expected_overall = round(
        (score["performance_score"] * 0.30)
        + (score["growth_score"] * 0.25)
        + (score["engagement_score"] * 0.20)
        + (score["consistency_score"] * 0.15)
        + (score["content_intelligence_score"] * 0.10),
        1,
    )
    assert score["score"] == expected_overall

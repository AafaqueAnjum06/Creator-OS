import json
import pytest
from datetime import datetime, timezone
from unittest.mock import patch

from app.models.video import Video
from app.models.video_analytics import VideoAnalytics
from app.models.channel import Channel
from app.models.video_intelligence import VideoIntelligence
from app.models.user import User
from app.repositories.video_intelligence_repository import (
    VideoIntelligenceRepository,
)
from app.services.video_intelligence_service import (
    VideoIntelligenceService,
    _compute_video_hash,
    _compute_performance_context,
    _validate_extraction,
    MAX_EXTRACTION_PER_SYNC,
)


SAMPLE_VALID_LLM_RESPONSE = json.dumps({
    "topic": "AI workflow automation",
    "sub_topics": ["n8n", "automation", "productivity"],
    "content_format": "tutorial",
    "target_audience": "Developers and tech creators",
    "difficulty_level": "intermediate",
    "hook_type": "problem-solution",
    "structure_pattern": ["problem", "explanation", "demo", "result"],
    "style": "practical",
    "emotional_trigger": "curiosity",
    "keywords": ["ai", "automation", "workflow", "n8n", "productivity"],
    "ai_summary": "A tutorial on building AI-powered automation workflows using n8n.",
    "ai_reasoning": "Tutorial format with step-by-step demonstration of building automation.",
})


SAMPLE_LLM_PARSED = json.loads(SAMPLE_VALID_LLM_RESPONSE)


@pytest.fixture
def sample_channel(db, sample_user):
    channel = Channel(
        youtube_channel_id="UC_video_intel",
        title="Video Intel Channel",
        user_id=sample_user.id,
        subscriber_count=1000,
        video_count=5,
        view_count=50000,
    )
    db.add(channel)
    db.flush()
    db.refresh(channel)
    return channel


@pytest.fixture
def sample_video_with_analytics(db, sample_channel):
    video = Video(
        youtube_video_id="vid_test_001",
        title="How I built an AI automation workflow",
        description="Step by step guide to building AI automations",
        duration=600,
        published_at=datetime(2026, 6, 1, tzinfo=timezone.utc),
        channel_id=sample_channel.id,
    )
    db.add(video)
    db.flush()
    db.refresh(video)

    analytics = VideoAnalytics(
        video_id=video.id,
        views=5000,
        likes=300,
        comments=45,
    )
    db.add(analytics)
    db.flush()
    db.refresh(analytics)

    return video, analytics


class TestVideoIntelligenceModel:

    def test_create_video_intelligence(self, db, sample_channel, sample_video_with_analytics):
        video, analytics = sample_video_with_analytics
        vi = VideoIntelligenceRepository.create(
            db,
            video_id=video.id,
            user_id=sample_channel.user_id,
            channel_id=sample_channel.id,
            topic="AI automation",
            content_format="tutorial",
            confidence_score=0.85,
            extraction_version="1.0",
            content_hash="test_hash_123",
        )
        assert vi.id is not None
        assert vi.video_id == video.id
        assert vi.topic == "AI automation"
        assert vi.content_format == "tutorial"
        assert vi.user_id == sample_channel.user_id
        assert vi.channel_id == sample_channel.id

    def test_unique_video_id_constraint(self, db, sample_channel, sample_video_with_analytics):
        video, analytics = sample_video_with_analytics
        VideoIntelligenceRepository.create(
            db,
            video_id=video.id,
            user_id=sample_channel.user_id,
            channel_id=sample_channel.id,
        )
        with pytest.raises(Exception):
            VideoIntelligenceRepository.create(
                db,
                video_id=video.id,
                user_id=sample_channel.user_id,
                channel_id=sample_channel.id,
            )

    def test_get_by_video_id(self, db, sample_channel, sample_video_with_analytics):
        video, analytics = sample_video_with_analytics
        VideoIntelligenceRepository.create(
            db,
            video_id=video.id,
            user_id=sample_channel.user_id,
            channel_id=sample_channel.id,
        )
        vi = VideoIntelligenceRepository.get_by_video_id(db, video.id)
        assert vi is not None
        assert vi.video_id == video.id

    def test_get_by_video_id_not_found(self, db):
        vi = VideoIntelligenceRepository.get_by_video_id(db, 99999)
        assert vi is None

    def test_get_videos_missing_intelligence(self, db, sample_channel, sample_video_with_analytics):
        video, analytics = sample_video_with_analytics
        missing = VideoIntelligenceRepository.get_videos_missing_intelligence(
            db, sample_channel.id, [video.id]
        )
        assert video.id in missing

    def test_get_videos_missing_intelligence_after_creation(self, db, sample_channel, sample_video_with_analytics):
        video, analytics = sample_video_with_analytics
        VideoIntelligenceRepository.create(
            db,
            video_id=video.id,
            user_id=sample_channel.user_id,
            channel_id=sample_channel.id,
        )
        missing = VideoIntelligenceRepository.get_videos_missing_intelligence(
            db, sample_channel.id, [video.id]
        )
        assert video.id not in missing

    def test_upsert_creates_new(self, db, sample_channel, sample_video_with_analytics):
        video, analytics = sample_video_with_analytics
        vi = VideoIntelligenceRepository.upsert(
            db,
            video_id=video.id,
            user_id=sample_channel.user_id,
            channel_id=sample_channel.id,
            topic="AI automation",
        )
        assert vi.id is not None
        assert vi.topic == "AI automation"

    def test_upsert_updates_existing(self, db, sample_channel, sample_video_with_analytics):
        video, analytics = sample_video_with_analytics
        VideoIntelligenceRepository.create(
            db,
            video_id=video.id,
            user_id=sample_channel.user_id,
            channel_id=sample_channel.id,
            topic="Old topic",
        )
        vi = VideoIntelligenceRepository.upsert(
            db,
            video_id=video.id,
            user_id=sample_channel.user_id,
            channel_id=sample_channel.id,
            topic="New topic",
        )
        assert vi.topic == "New topic"

    def test_cascade_delete_with_video(self, db, sample_channel, sample_video_with_analytics):
        video, analytics = sample_video_with_analytics
        VideoIntelligenceRepository.create(
            db,
            video_id=video.id,
            user_id=sample_channel.user_id,
            channel_id=sample_channel.id,
        )
        db.delete(video)
        db.flush()
        vi = VideoIntelligenceRepository.get_by_video_id(db, video.id)
        assert vi is None


class TestVideoHash:

    def test_compute_hash_consistent(self, db, sample_video_with_analytics):
        video, _ = sample_video_with_analytics
        h1 = _compute_video_hash(video)
        h2 = _compute_video_hash(video)
        assert h1 == h2

    def test_compute_hash_changes_with_title(self, db, sample_video_with_analytics):
        video, _ = sample_video_with_analytics
        h1 = _compute_video_hash(video)
        video.title = "Completely different title"
        h2 = _compute_video_hash(video)
        assert h1 != h2

    def test_compute_hash_changes_with_description(self, db, sample_video_with_analytics):
        video, _ = sample_video_with_analytics
        h1 = _compute_video_hash(video)
        video.description = "New description here"
        h2 = _compute_video_hash(video)
        assert h1 != h2


class TestPerformanceContext:

    def test_above_average(self):
        assert _compute_performance_context(1500, 1000) == "above_average"

    def test_average(self):
        assert _compute_performance_context(1000, 1000) == "average"

    def test_below_average(self):
        assert _compute_performance_context(400, 1000) == "below_average"

    def test_insufficient_data(self):
        assert _compute_performance_context(1000, 0) == "insufficient_data"

    def test_edge_above_threshold(self):
        assert _compute_performance_context(1500, 1000) == "above_average"

    def test_edge_below_threshold(self):
        assert _compute_performance_context(499, 1000) == "below_average"

    def test_zero_views(self):
        assert _compute_performance_context(0, 1000) == "below_average"


class TestValidateExtraction:

    def test_valid_full_response(self):
        data = json.loads(SAMPLE_VALID_LLM_RESPONSE)
        result = _validate_extraction(data)
        assert result is not None
        assert result["topic"] == "AI workflow automation"
        assert result["content_format"] == "tutorial"

    def test_missing_topic(self):
        data = json.loads(SAMPLE_VALID_LLM_RESPONSE)
        del data["topic"]
        assert _validate_extraction(data) is None

    def test_empty_topic(self):
        data = json.loads(SAMPLE_VALID_LLM_RESPONSE)
        data["topic"] = ""
        assert _validate_extraction(data) is None

    def test_missing_ai_summary(self):
        data = json.loads(SAMPLE_VALID_LLM_RESPONSE)
        del data["ai_summary"]
        assert _validate_extraction(data) is None

    def test_invalid_format_falls_back_to_other(self):
        data = json.loads(SAMPLE_VALID_LLM_RESPONSE)
        data["content_format"] = "invalid_format_type"
        result = _validate_extraction(data)
        assert result is not None
        assert result["content_format"] == "other"

    def test_invalid_difficulty_falls_back(self):
        data = json.loads(SAMPLE_VALID_LLM_RESPONSE)
        data["difficulty_level"] = "expert"
        result = _validate_extraction(data)
        assert result is not None
        assert result["difficulty_level"] == "intermediate"

    def test_non_list_sub_topics_normalized(self):
        data = json.loads(SAMPLE_VALID_LLM_RESPONSE)
        data["sub_topics"] = "not a list"
        result = _validate_extraction(data)
        assert result is not None
        assert result["sub_topics"] == []

    def test_non_list_structure_pattern_normalized(self):
        data = json.loads(SAMPLE_VALID_LLM_RESPONSE)
        data["structure_pattern"] = "not a list"
        result = _validate_extraction(data)
        assert result is not None
        assert result["structure_pattern"] == []

    def test_all_valid_enum_values_pass(self):
        for fmt in ["tutorial", "review", "vlog", "educational", "entertainment",
                     "podcast", "live_stream", "shorts", "comparison", "analysis",
                     "discussion", "interview", "behind_the_scenes", "other"]:
            data = json.loads(SAMPLE_VALID_LLM_RESPONSE)
            data["content_format"] = fmt
            result = _validate_extraction(data)
            assert result is not None
            assert result["content_format"] == fmt


class TestVideoIntelligenceService:

    @patch("app.services.video_intelligence_service.call_llm_and_parse")
    def test_extract_new_video(self, mock_llm, db, sample_channel, sample_video_with_analytics):
        video, analytics = sample_video_with_analytics

        mock_llm.return_value = SAMPLE_LLM_PARSED

        result = VideoIntelligenceService.extract_for_video(db, video, analytics)
        assert result is not None
        assert result["video_id"] == video.id
        assert result["topic"] == "AI workflow automation"

        stored = VideoIntelligenceRepository.get_by_video_id(db, video.id)
        assert stored is not None
        assert stored.topic == "AI workflow automation"
        assert stored.content_format == "tutorial"
        assert stored.performance_context == "average"
        assert stored.content_hash == _compute_video_hash(video)

    @patch("app.services.video_intelligence_service.call_llm_and_parse")
    def test_skip_unchanged_video(self, mock_llm, db, sample_channel, sample_video_with_analytics):
        video, analytics = sample_video_with_analytics

        hash_val = _compute_video_hash(video)
        VideoIntelligenceRepository.create(
            db,
            video_id=video.id,
            user_id=sample_channel.user_id,
            channel_id=sample_channel.id,
            topic="AI automation",
            content_hash=hash_val,
        )

        result = VideoIntelligenceService.extract_for_video(db, video, analytics)
        assert result is None
        mock_llm.assert_not_called()

    @patch("app.services.video_intelligence_service.call_llm_and_parse")
    def test_re_extract_on_title_change(self, mock_llm, db, sample_channel, sample_video_with_analytics):
        video, analytics = sample_video_with_analytics

        old_hash = "old_hash_that_doesnt_match"
        VideoIntelligenceRepository.create(
            db,
            video_id=video.id,
            user_id=sample_channel.user_id,
            channel_id=sample_channel.id,
            topic="Old topic",
            content_hash=old_hash,
        )

        mock_llm.return_value = SAMPLE_LLM_PARSED

        result = VideoIntelligenceService.extract_for_video(db, video, analytics)
        assert result is not None
        assert result["topic"] == "AI workflow automation"

    @patch("app.services.video_intelligence_service.call_llm_and_parse")
    def test_llm_returns_invalid_json(self, mock_llm, db, sample_channel, sample_video_with_analytics):
        video, analytics = sample_video_with_analytics

        mock_llm.return_value = None

        result = VideoIntelligenceService.extract_for_video(db, video, analytics)
        assert result is None

    @patch("app.services.video_intelligence_service.call_llm_and_parse")
    def test_llm_returns_empty_content(self, mock_llm, db, sample_channel, sample_video_with_analytics):
        video, analytics = sample_video_with_analytics

        mock_llm.return_value = None

        result = VideoIntelligenceService.extract_for_video(db, video, analytics)
        assert result is None

    @patch("app.services.video_intelligence_service.call_llm_and_parse")
    def test_llm_provider_raises_error(self, mock_llm, db, sample_channel, sample_video_with_analytics):
        video, analytics = sample_video_with_analytics

        mock_llm.side_effect = ValueError("All LLM providers failed")

        with pytest.raises(ValueError):
            VideoIntelligenceService.extract_for_video(db, video, analytics)

    @patch("app.services.video_intelligence_service.call_llm_and_parse")
    def test_extract_without_analytics(self, mock_llm, db, sample_channel):
        video = Video(
            youtube_video_id="vid_no_analytics",
            title="Video without analytics",
            description="Testing with no analytics data",
            duration=300,
            published_at=datetime(2026, 6, 1, tzinfo=timezone.utc),
            channel_id=sample_channel.id,
        )
        db.add(video)
        db.flush()
        db.refresh(video)

        mock_llm.return_value = SAMPLE_LLM_PARSED

        result = VideoIntelligenceService.extract_for_video(db, video, None)
        assert result is not None

    @patch("app.services.video_intelligence_service.call_llm_and_parse")
    def test_extract_for_channel(self, mock_llm, db, sample_channel):
        mock_llm.return_value = SAMPLE_LLM_PARSED

        videos = []
        for i in range(3):
            v = Video(
                youtube_video_id=f"vid_chan_{i}",
                title=f"Channel Video {i} about automation",
                description=f"Description for video {i}",
                duration=500 + i * 100,
                published_at=datetime(2026, 6, i + 1, tzinfo=timezone.utc),
                channel_id=sample_channel.id,
            )
            db.add(v)
            db.flush()
            db.refresh(v)
            a = VideoAnalytics(
                video_id=v.id,
                views=1000 * (i + 1),
                likes=100 * (i + 1),
                comments=10 * (i + 1),
            )
            db.add(a)
            videos.append((v, a))
        db.flush()

        result = VideoIntelligenceService.extract_for_channel(
            db, sample_channel.id, max_videos=10,
        )
        assert result["extracted"] == 3
        assert result["skipped"] == 0
        assert result["failed"] == 0

        result2 = VideoIntelligenceService.extract_for_channel(
            db, sample_channel.id, max_videos=10,
        )
        assert result2["extracted"] == 0
        assert result2["skipped"] == 3

    @patch("app.services.video_intelligence_service.call_llm_and_parse")
    def test_extract_for_channel_respects_max_videos(self, mock_llm, db, sample_channel):
        mock_llm.return_value = SAMPLE_LLM_PARSED

        for i in range(5):
            v = Video(
                youtube_video_id=f"vid_max_{i}",
                title=f"Max Video {i}",
                description=f"Desc {i}",
                duration=500,
                published_at=datetime(2026, 6, i + 1, tzinfo=timezone.utc),
                channel_id=sample_channel.id,
            )
            db.add(v)
            db.flush()
            a = VideoAnalytics(
                video_id=v.id,
                views=1000,
                likes=100,
                comments=10,
            )
            db.add(a)
        db.flush()

        result = VideoIntelligenceService.extract_for_channel(
            db, sample_channel.id, max_videos=2,
        )
        assert result["extracted"] == 2
        assert result["skipped"] == 3

    def test_get_video_intelligence_not_found(self, db):
        result = VideoIntelligenceService.get_video_intelligence(db, 99999)
        assert result is None

    def test_get_video_intelligence_found(self, db, sample_channel, sample_video_with_analytics):
        video, analytics = sample_video_with_analytics
        VideoIntelligenceRepository.create(
            db,
            video_id=video.id,
            user_id=sample_channel.user_id,
            channel_id=sample_channel.id,
            topic="AI automation",
            content_format="tutorial",
            confidence_score=0.85,
            extraction_version="1.0",
            content_hash=_compute_video_hash(video),
        )

        result = VideoIntelligenceService.get_video_intelligence(db, video.id)
        assert result is not None
        assert result["topic"] == "AI automation"
        assert result["content_format"] == "tutorial"
        assert result["confidence_score"] == 0.85

    def test_needing_extraction(self, db, sample_channel, sample_video_with_analytics):
        video, analytics = sample_video_with_analytics
        hash_val = _compute_video_hash(video)

        video_data = [(video.id, hash_val)]
        result = VideoIntelligenceRepository.get_needing_extraction(
            db, sample_channel.id, video_data,
        )
        assert len(result) == 1
        assert result[0][0] == video.id

        VideoIntelligenceRepository.create(
            db,
            video_id=video.id,
            user_id=sample_channel.user_id,
            channel_id=sample_channel.id,
            content_hash=hash_val,
        )

        result = VideoIntelligenceRepository.get_needing_extraction(
            db, sample_channel.id, video_data,
        )
        assert len(result) == 0




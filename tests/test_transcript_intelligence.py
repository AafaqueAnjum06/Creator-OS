import json
import pytest
from datetime import datetime, timezone
from unittest.mock import patch, MagicMock, AsyncMock

from app.models.video import Video
from app.models.video_analytics import VideoAnalytics
from app.models.channel import Channel
from app.models.video_transcript_intelligence import VideoTranscriptIntelligence
from app.repositories.video_transcript_intelligence_repository import (
    VideoTranscriptIntelligenceRepository,
)
from app.services.transcript_intelligence_service import (
    TranscriptIntelligenceService,
    _compute_transcript_hash,
    _truncate_transcript,
    _build_extraction_prompt,
    _validate_extraction,
    EXTRACTION_PROMPT_VERSION,
)
from app.services.transcript_provider import TranscriptProvider


SAMPLE_TRANSCRIPT = (
    "Hey everyone welcome back to the channel. Today we're going to build "
    "an AI agent from scratch using Python. This is going to be a step by step "
    "tutorial so even beginners can follow along. First let me show you what "
    "we're going to build. Then I'll walk you through the code. "
    "Make sure to subscribe if you find this helpful. Let's dive in."
)

SAMPLE_VALID_LLM_RESPONSE = json.dumps({
    "hook_analysis": {
        "type": "problem",
        "strength": 0.75,
        "description": "Promises to build an AI agent from scratch",
    },
    "structure_analysis": ["introduction", "teaching", "demo", "cta"],
    "teaching_style": "step_by_step",
    "complexity_level": "beginner",
    "cta_analysis": {
        "present": True,
        "timing": "middle",
        "type": "subscribe",
    },
    "key_concepts": ["AI agent", "Python", "automation"],
    "summary": "A step by step tutorial building an AI agent with Python",
})

SAMPLE_LLM_RESULT = json.loads(SAMPLE_VALID_LLM_RESPONSE)

BAD_JSON_RESPONSE = None

EMPTY_RESPONSE = None

INVALID_STRUCTURE_RESPONSE = {
    "hook_analysis": {"type": "problem", "strength": 0.8, "description": "test"},
    "summary": "A test video",
}


# ============================================================
# Fixtures
# ============================================================

@pytest.fixture
def sample_channel(db, sample_user):
    channel = Channel(
        youtube_channel_id="UC_transcript_test",
        title="Transcript Test Channel",
        user_id=sample_user.id,
        subscriber_count=5000,
        video_count=20,
        view_count=200000,
    )
    db.add(channel)
    db.flush()
    db.refresh(channel)
    return channel


@pytest.fixture
def sample_video(db, sample_channel):
    video = Video(
        youtube_video_id="test_video_id_123",
        title="Build an AI Agent",
        description="Learn to build an AI agent",
        duration=600,
        published_at=datetime(2026, 6, 15, tzinfo=timezone.utc),
        channel_id=sample_channel.id,
    )
    db.add(video)
    db.flush()
    db.refresh(video)
    return video


@pytest.fixture
def sample_video_with_analytics(db, sample_channel):
    video = Video(
        youtube_video_id="test_video_id_456",
        title="Test with Analytics",
        description="A test video with analytics",
        duration=300,
        published_at=datetime(2026, 6, 10, tzinfo=timezone.utc),
        channel_id=sample_channel.id,
    )
    db.add(video)
    db.flush()
    db.refresh(video)

    analytics = VideoAnalytics(
        video_id=video.id,
        views=10000,
        likes=500,
        comments=50,
    )
    db.add(analytics)
    db.flush()
    return video


# ============================================================
# Transcript Provider Tests
# ============================================================

class TestTranscriptProvider:

    def test_successful_fetch(self):
        provider = TranscriptProvider.get_instance()
        original = provider.get_transcript
        provider.get_transcript = lambda vid: "Hello world This is a test"

        result = provider.get_transcript("test_id")
        assert result is not None
        assert "Hello world" in result

        provider.get_transcript = original

    def test_missing_transcript(self):
        provider = TranscriptProvider.get_instance()
        original = provider.get_transcript
        provider.get_transcript = lambda vid: None

        result = provider.get_transcript("test_id")
        assert result is None

        provider.get_transcript = original

    def test_singleton(self):
        p1 = TranscriptProvider.get_instance()
        p2 = TranscriptProvider.get_instance()
        assert p1 is p2


# ============================================================
# Model Tests
# ============================================================

class TestVideoTranscriptIntelligenceModel:

    def test_create(self, db, sample_video, sample_user, sample_channel):
        ti = VideoTranscriptIntelligenceRepository.create(
            db,
            video_id=sample_video.id,
            user_id=sample_user.id,
            channel_id=sample_channel.id,
            hook_analysis={"type": "problem", "strength": 0.8},
            teaching_style="step_by_step",
            complexity_level="beginner",
            key_concepts=["AI", "Python"],
            summary="Test summary",
        )
        assert ti.id is not None
        assert ti.video_id == sample_video.id
        assert ti.teaching_style == "step_by_step"
        assert ti.complexity_level == "beginner"
        assert ti.hook_analysis["type"] == "problem"
        assert ti.confidence_score == 0.0

    def test_unique_video_id(self, db, sample_video, sample_user, sample_channel):
        VideoTranscriptIntelligenceRepository.create(
            db, video_id=sample_video.id,
            user_id=sample_user.id,
            channel_id=sample_channel.id,
        )
        VideoTranscriptIntelligenceRepository.upsert(
            db, video_id=sample_video.id,
            user_id=sample_user.id,
            channel_id=sample_channel.id,
            teaching_style="storytelling",
        )
        records = db.query(VideoTranscriptIntelligence).filter(
            VideoTranscriptIntelligence.video_id == sample_video.id,
        ).all()
        assert len(records) == 1
        assert records[0].teaching_style == "storytelling"

    def test_creator_isolation(self, db, sample_user, sample_channel):
        from app.models.user import User
        user2 = User(
            google_id="test_transcript_2",
            email="transcript2@example.com",
            name="Transcript User 2",
        )
        db.add(user2)
        db.flush()
        channel2 = Channel(
            youtube_channel_id="UC_transcript_2",
            title="Transcript Channel 2",
            user_id=user2.id,
        )
        db.add(channel2)
        db.flush()

        VideoTranscriptIntelligenceRepository.create(
            db, video_id=1, user_id=sample_user.id, channel_id=sample_channel.id,
        )
        VideoTranscriptIntelligenceRepository.create(
            db, video_id=2, user_id=user2.id, channel_id=channel2.id,
        )

        user1_records = VideoTranscriptIntelligenceRepository.get_by_user_id(db, sample_user.id)
        user2_records = VideoTranscriptIntelligenceRepository.get_by_user_id(db, user2.id)
        assert len(user1_records) == 1
        assert len(user2_records) == 1

    def test_get_by_video_id_not_found(self, db):
        result = VideoTranscriptIntelligenceRepository.get_by_video_id(db, 99999)
        assert result is None

    def test_get_by_user_id(self, db, sample_user, sample_channel):
        VideoTranscriptIntelligenceRepository.create(
            db, video_id=1, user_id=sample_user.id, channel_id=sample_channel.id,
        )
        VideoTranscriptIntelligenceRepository.create(
            db, video_id=2, user_id=sample_user.id, channel_id=sample_channel.id,
        )
        records = VideoTranscriptIntelligenceRepository.get_by_user_id(db, sample_user.id)
        assert len(records) == 2

    def test_get_needing_extraction(self, db, sample_user, sample_channel, sample_video):
        h1 = "hash1"
        h2 = "hash2"

        VideoTranscriptIntelligenceRepository.create(
            db, video_id=sample_video.id,
            user_id=sample_user.id,
            channel_id=sample_channel.id,
            transcript_hash=h1,
        )

        needing = VideoTranscriptIntelligenceRepository.get_needing_extraction(
            db, sample_channel.id,
            [(sample_video.id, h1), (999, h2)],
        )
        assert 999 in needing
        assert sample_video.id not in needing

    def test_get_needing_extraction_new(self, db, sample_user, sample_channel):
        needing = VideoTranscriptIntelligenceRepository.get_needing_extraction(
            db, sample_channel.id,
            [(1, "hash1"), (2, "hash2")],
        )
        assert 1 in needing
        assert 2 in needing


# ============================================================
# Internal Functions
# ============================================================

class TestInternalFunctions:

    def test_transcript_hash(self):
        h1 = _compute_transcript_hash("Hello world")
        h2 = _compute_transcript_hash("Hello world")
        h3 = _compute_transcript_hash("Different text")
        assert h1 == h2
        assert h1 != h3
        assert len(h1) == 64

    def test_truncate_short_text(self):
        text = "Short transcript"
        result = _truncate_transcript(text, max_chars=500)
        assert result == text

    def test_truncate_long_text(self):
        text = "A" * 1000
        result = _truncate_transcript(text, max_chars=100)
        assert len(result) <= 100

    def test_truncate_at_word_boundary(self):
        text = "Hello world this is a test " * 20
        result = _truncate_transcript(text, max_chars=50)
        assert result.endswith(" ") or not result[-1].isalpha() or " " in result[-10:]
        assert len(result) <= 50

    def test_build_prompt_contains_transcript(self):
        prompt = _build_extraction_prompt("test transcript content")
        assert "test transcript content" in prompt
        assert "hook_analysis" in prompt
        assert "structure_analysis" in prompt
        assert "teaching_style" in prompt
        assert "complexity_level" in prompt

    def test_validate_valid_extraction(self):
        data = json.loads(SAMPLE_VALID_LLM_RESPONSE)
        result = _validate_extraction(data)
        assert result is not None
        assert result["teaching_style"] == "step_by_step"
        assert result["complexity_level"] == "beginner"
        assert result["cta_analysis"]["present"] is True

    def test_validate_missing_fields(self):
        result = _validate_extraction({"summary": "test"})
        assert result is None

    def test_validate_invalid_style_falls_back(self):
        data = json.loads(SAMPLE_VALID_LLM_RESPONSE)
        data["teaching_style"] = "invalid_style"
        result = _validate_extraction(data)
        assert result is not None
        assert result["teaching_style"] == "other"

    def test_validate_invalid_complexity_falls_back(self):
        data = json.loads(SAMPLE_VALID_LLM_RESPONSE)
        data["complexity_level"] = "invalid"
        result = _validate_extraction(data)
        assert result is not None
        assert result["complexity_level"] == "intermediate"

    def test_validate_hook_strength_clamped(self):
        data = json.loads(SAMPLE_VALID_LLM_RESPONSE)
        data["hook_analysis"]["strength"] = 5.0
        result = _validate_extraction(data)
        assert result["hook_analysis"]["strength"] == 1.0

        data["hook_analysis"]["strength"] = -1.0
        result = _validate_extraction(data)
        assert result["hook_analysis"]["strength"] == 0.0

    def test_validate_non_list_structure(self):
        data = json.loads(SAMPLE_VALID_LLM_RESPONSE)
        data["structure_analysis"] = "not_a_list"
        result = _validate_extraction(data)
        assert result["structure_analysis"] == []

    def test_validate_missing_summary_defaults(self):
        data = json.loads(SAMPLE_VALID_LLM_RESPONSE)
        data["summary"] = ""
        result = _validate_extraction(data)
        assert result is not None
        assert result["summary"] == "Transcript analysis unavailable"


# ============================================================
# Extraction Service
# ============================================================

class TestExtractForVideo:

    @patch("app.services.transcript_intelligence_service.TranscriptProvider.get_instance")
    @patch("app.services.transcript_intelligence_service.call_llm_and_parse")
    def test_successful_extraction(self, mock_llm, mock_provider, db, sample_video, sample_user, sample_channel):
        mock_provider.return_value.get_transcript.return_value = SAMPLE_TRANSCRIPT
        mock_llm.return_value = SAMPLE_LLM_RESULT

        result = TranscriptIntelligenceService.extract_for_video(db, sample_video)
        assert result is not None
        assert result["video_id"] == sample_video.id
        assert result["teaching_style"] == "step_by_step"

        saved = VideoTranscriptIntelligenceRepository.get_by_video_id(db, sample_video.id)
        assert saved is not None
        assert saved.teaching_style == "step_by_step"
        assert saved.complexity_level == "beginner"
        assert saved.hook_analysis["type"] == "problem"
        assert saved.transcript_hash is not None

    @patch("app.services.transcript_intelligence_service.TranscriptProvider.get_instance")
    def test_no_transcript_returns_none(self, mock_provider, db, sample_video):
        mock_provider.return_value.get_transcript.return_value = None
        result = TranscriptIntelligenceService.extract_for_video(db, sample_video)
        assert result is None

    @patch("app.services.transcript_intelligence_service.TranscriptProvider.get_instance")
    @patch("app.services.transcript_intelligence_service.call_llm_and_parse")
    def test_llm_returns_invalid_json(self, mock_llm, mock_provider, db, sample_video):
        mock_provider.return_value.get_transcript.return_value = SAMPLE_TRANSCRIPT
        mock_llm.return_value = BAD_JSON_RESPONSE

        result = TranscriptIntelligenceService.extract_for_video(db, sample_video)
        assert result is None

    @patch("app.services.transcript_intelligence_service.TranscriptProvider.get_instance")
    @patch("app.services.transcript_intelligence_service.call_llm_and_parse")
    def test_llm_returns_empty_content(self, mock_llm, mock_provider, db, sample_video):
        mock_provider.return_value.get_transcript.return_value = SAMPLE_TRANSCRIPT
        mock_llm.return_value = EMPTY_RESPONSE

        result = TranscriptIntelligenceService.extract_for_video(db, sample_video)
        assert result is None

    @patch("app.services.transcript_intelligence_service.TranscriptProvider.get_instance")
    @patch("app.services.transcript_intelligence_service.call_llm_and_parse")
    def test_llm_provider_raises_error(self, mock_llm, mock_provider, db, sample_video):
        mock_provider.return_value.get_transcript.return_value = SAMPLE_TRANSCRIPT
        mock_llm.side_effect = ValueError("All LLM providers failed")

        with pytest.raises(ValueError, match="All LLM providers failed"):
            TranscriptIntelligenceService.extract_for_video(db, sample_video)

    @patch("app.services.transcript_intelligence_service.TranscriptProvider.get_instance")
    @patch("app.services.transcript_intelligence_service.call_llm_and_parse")
    def test_validation_failure(self, mock_llm, mock_provider, db, sample_video):
        mock_provider.return_value.get_transcript.return_value = SAMPLE_TRANSCRIPT
        mock_llm.return_value = INVALID_STRUCTURE_RESPONSE

        result = TranscriptIntelligenceService.extract_for_video(db, sample_video)
        assert result is None

    @patch("app.services.transcript_intelligence_service.TranscriptProvider.get_instance")
    @patch("app.services.transcript_intelligence_service.call_llm_and_parse")
    def test_skip_unchanged_transcript(self, mock_llm, mock_provider, db, sample_video, sample_user, sample_channel):
        mock_provider.return_value.get_transcript.return_value = SAMPLE_TRANSCRIPT
        mock_llm.return_value = SAMPLE_LLM_RESULT

        TranscriptIntelligenceService.extract_for_video(db, sample_video)
        assert mock_llm.call_count == 1

        TranscriptIntelligenceService.extract_for_video(db, sample_video)
        assert mock_llm.call_count == 1

    @patch("app.services.transcript_intelligence_service.TranscriptProvider.get_instance")
    @patch("app.services.transcript_intelligence_service.call_llm_and_parse")
    def test_changed_transcript_re_extracts(self, mock_llm, mock_provider, db, sample_video, sample_user, sample_channel):
        mock_provider.return_value.get_transcript.return_value = SAMPLE_TRANSCRIPT
        mock_llm.return_value = SAMPLE_LLM_RESULT

        TranscriptIntelligenceService.extract_for_video(db, sample_video)

        mock_provider.return_value.get_transcript.return_value = SAMPLE_TRANSCRIPT + " New content added."
        TranscriptIntelligenceService.extract_for_video(db, sample_video)
        assert mock_llm.call_count == 2


# ============================================================
# Channel Extraction
# ============================================================

class TestExtractForChannel:

    @patch("app.services.transcript_intelligence_service.TranscriptProvider.get_instance")
    @patch("app.services.transcript_intelligence_service.call_llm_and_parse")
    def test_extract_for_channel(self, mock_llm, mock_provider, db, sample_channel, sample_video):
        mock_provider.return_value.get_transcript.return_value = SAMPLE_TRANSCRIPT
        mock_llm.return_value = SAMPLE_LLM_RESULT

        result = TranscriptIntelligenceService.extract_for_channel(
            db, sample_channel.id, max_videos=10,
        )
        assert result["extracted"] >= 1
        assert result["failed"] == 0

    @patch("app.services.transcript_intelligence_service.TranscriptProvider.get_instance")
    @patch("app.services.transcript_intelligence_service.call_llm_and_parse")
    def test_extract_for_channel_no_videos(self, mock_llm, mock_provider, db, sample_channel):
        mock_provider.return_value.get_transcript.return_value = SAMPLE_TRANSCRIPT
        mock_llm.return_value = SAMPLE_LLM_RESULT

        result = TranscriptIntelligenceService.extract_for_channel(
            db, sample_channel.id,
        )
        assert result["extracted"] == 0



# ============================================================
# Pattern Detection Integration
# ============================================================

class TestPatternDetectionIntegration:

    def test_transcript_patterns_detected(self, db, sample_user, sample_channel):
        from app.services.pattern_detection_service import PatternDetectionService

        for i in range(5):
            v = Video(
                youtube_video_id=f"vid_transcript_{i}",
                title=f"Video {i}",
                description="Test",
                duration=300,
                published_at=datetime(2026, 6, 1, tzinfo=timezone.utc),
                channel_id=sample_channel.id,
            )
            db.add(v)
            db.flush()

            a = VideoAnalytics(
                video_id=v.id,
                views=20000 if i < 3 else 500,
                likes=500, comments=50,
            )
            db.add(a)
            db.flush()

            from app.models.video_intelligence import VideoIntelligence
            vi = VideoIntelligence(
                video_id=v.id,
                user_id=sample_user.id,
                channel_id=sample_channel.id,
                content_format="tutorial",
                performance_context="above_average" if i < 3 else "below_average",
                confidence_score=0.85,
            )
            db.add(vi)
            db.flush()

            ti = VideoTranscriptIntelligence(
                video_id=v.id,
                user_id=sample_user.id,
                channel_id=sample_channel.id,
                teaching_style="step_by_step" if i < 3 else "storytelling",
                complexity_level="beginner" if i < 3 else "advanced",
                hook_analysis={"type": "problem" if i < 3 else "curiosity", "strength": 0.8},
                cta_analysis={"present": True, "timing": "end", "type": "subscribe"},
                confidence_score=0.8,
            )
            db.add(ti)
        db.flush()

        patterns = PatternDetectionService.discover_patterns(db, sample_user.id)
        transcript_patterns = [
            p for p in patterns
            if "teaching_style" in p.get("conditions", {})
            or "complexity_level" in p.get("conditions", {})
            or p.get("conditions", {}).get("hook_type") in ("problem", "curiosity")
            or "cta_timing" in p.get("conditions", {})
        ]
        assert len(transcript_patterns) > 0

        teaching_patterns = [
            p for p in transcript_patterns
            if "teaching_style" in p.get("conditions", {})
        ]
        complexity_patterns = [
            p for p in transcript_patterns
            if "complexity_level" in p.get("conditions", {})
        ]
        assert len(teaching_patterns) >= 1
        assert len(complexity_patterns) >= 1

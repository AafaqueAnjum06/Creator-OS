import hashlib
from datetime import datetime, timezone

from sqlalchemy.orm import Session
from sqlalchemy import func

from app.core.logger import logger
from app.core.config import settings
from app.models.video import Video
from app.models.video_analytics import VideoAnalytics
from app.models.channel import Channel
from app.repositories.video_intelligence_repository import (
    VideoIntelligenceRepository,
)
from app.services.ai_engine.llm.llm_utils import call_llm_and_parse

EXTRACTION_PROMPT_VERSION = "1.0"
MAX_EXTRACTION_PER_SYNC = 50

VALID_FORMATS = frozenset({
    "tutorial", "review", "vlog", "educational", "entertainment",
    "podcast", "live_stream", "shorts", "comparison", "analysis",
    "discussion", "interview", "behind_the_scenes", "other",
})
VALID_DIFFICULTY = frozenset({"beginner", "intermediate", "advanced", "mixed"})
VALID_HOOK_TYPES = frozenset({
    "problem-solution", "storytelling", "question", "statistic",
    "controversy", "curiosity_gap", "emotional", "trending",
    "benefit", "other",
})
VALID_STYLES = frozenset({
    "practical", "theoretical", "entertaining", "educational",
    "inspirational", "controversial", "humorous", "professional", "candid",
})
VALID_EMOTIONAL_TRIGGERS = frozenset({
    "curiosity", "urgency", "fear_of_missing_out", "aspiration",
    "entertainment", "trust", "surprise", "validation", "other",
})
VALID_PERFORMANCE_CONTEXTS = frozenset({
    "above_average", "average", "below_average", "insufficient_data",
})


def _compute_video_hash(video: Video) -> str:
    raw = f"{video.title}|{video.description or ''}"
    return hashlib.sha256(raw.encode()).hexdigest()


def _compute_performance_context(
    views: int,
    avg_views: float,
) -> str:
    if avg_views <= 0:
        return "insufficient_data"
    ratio = views / avg_views
    if ratio >= 1.5:
        return "above_average"
    elif ratio >= 0.5:
        return "average"
    return "below_average"


def _build_extraction_prompt(
    title: str,
    description: str | None,
    views: int,
    likes: int,
    comments: int,
    duration: int | None,
    niche: str | None,
    avg_views: float,
) -> str:
    desc = (description or "")[:2000]

    return (
        "You are an expert YouTube content analyst. "
        "Analyze this video and extract structured intelligence.\n\n"
        "VIDEO DATA:\n"
        f"Title: {title}\n"
        f"Description: {desc}\n"
        f"Performance Metrics:\n"
        f"- Views: {views}\n"
        f"- Likes: {likes}\n"
        f"- Comments: {comments}\n"
        f"- Duration: {duration or 0}s\n\n"
        f"Channel Context:\n"
        f"- Niche: {niche or 'unknown'}\n"
        f"- Channel Average Views: {int(avg_views) if avg_views > 0 else 'unknown'}\n\n"
        "Return ONLY valid JSON with this exact structure, no other text:\n"
        "{\n"
        '  "topic": "main topic (2-5 words)",\n'
        '  "sub_topics": ["subtopic1", "subtopic2"],\n'
        '  "content_format": "tutorial|review|vlog|educational|entertainment|podcast|live_stream|shorts|comparison|analysis|discussion|interview|behind_the_scenes|other",\n'
        '  "target_audience": "who is this video for? (1 sentence)",\n'
        '  "difficulty_level": "beginner|intermediate|advanced|mixed",\n'
        '  "hook_type": "problem-solution|storytelling|question|statistic|controversy|curiosity_gap|emotional|trending|benefit|other",\n'
        '  "structure_pattern": ["section1", "section2", "section3"],\n'
        '  "style": "practical|theoretical|entertaining|educational|inspirational|controversial|humorous|professional|candid",\n'
        '  "emotional_trigger": "curiosity|urgency|fear_of_missing_out|aspiration|entertainment|trust|surprise|validation|other",\n'
        '  "keywords": ["keyword1", "keyword2"],\n'
        '  "ai_summary": "2-3 sentence summary of the video",\n'
        '  "ai_reasoning": "brief explanation of classifications"\n'
        "}\n\n"
        "Rules:\n"
        "- Use EXACTLY one value from each enum list for format, difficulty, hook, style, trigger\n"
        "- topic must be specific and descriptive\n"
        "- structure_pattern: 2-6 logical sections\n"
        "- keywords: 3-10 relevant keywords\n"
        "- ai_summary: concise, factual, informative"
    )


def _validate_extraction(data: dict) -> dict | None:
    required_fields = [
        "topic", "sub_topics", "content_format", "target_audience",
        "difficulty_level", "hook_type", "structure_pattern", "style",
        "emotional_trigger", "keywords", "ai_summary", "ai_reasoning",
    ]
    for field in required_fields:
        if field not in data:
            logger.warning("VideoIntelligence: missing field '%s' in LLM response", field)
            return None

    if not isinstance(data.get("topic"), str) or not data["topic"].strip():
        return None
    if not isinstance(data.get("ai_summary"), str) or not data["ai_summary"].strip():
        return None
    if data.get("content_format") not in VALID_FORMATS:
        data["content_format"] = "other"
    if data.get("difficulty_level") not in VALID_DIFFICULTY:
        data["difficulty_level"] = "intermediate"
    if data.get("hook_type") not in VALID_HOOK_TYPES:
        data["hook_type"] = "other"
    if data.get("style") not in VALID_STYLES:
        data["style"] = "educational"
    if data.get("emotional_trigger") not in VALID_EMOTIONAL_TRIGGERS:
        data["emotional_trigger"] = "other"
    if not isinstance(data.get("sub_topics"), list):
        data["sub_topics"] = []
    if not isinstance(data.get("structure_pattern"), list):
        data["structure_pattern"] = []
    if not isinstance(data.get("keywords"), list):
        data["keywords"] = []

    return data


def _get_channel_avg_views(db: Session, channel_id: int) -> float:
    result = (
        db.query(func.avg(VideoAnalytics.views))
        .join(Video, Video.id == VideoAnalytics.video_id)
        .filter(Video.channel_id == channel_id)
        .first()
    )
    if result and result[0]:
        return float(result[0])
    return 0.0


def _get_niche_for_channel(db: Session, channel_id: int) -> str | None:
    from app.models.creator_features import CreatorFeatures
    from app.models.channel import Channel

    channel = (
        db.query(Channel.user_id)
        .filter(Channel.id == channel_id)
        .first()
    )
    if not channel:
        return None
    features = (
        db.query(CreatorFeatures.niche)
        .filter(CreatorFeatures.user_id == channel.user_id)
        .first()
    )
    if features and features.niche:
        return features.niche
    return None


class VideoIntelligenceService:

    @staticmethod
    def extract_for_video(
        db: Session,
        video: Video,
        analytics: VideoAnalytics | None,
    ) -> dict | None:
        video_id = video.id
        existing = VideoIntelligenceRepository.get_by_video_id(db, video_id)
        new_hash = _compute_video_hash(video)

        if existing and existing.content_hash == new_hash:
            logger.debug(
                "VideoIntelligence: skipping video_id=%d, content unchanged",
                video_id,
            )
            return None

        channel_id = video.channel_id
        channel = db.query(Channel).filter(Channel.id == channel_id).first()
        if not channel:
            logger.warning("VideoIntelligence: channel not found for video_id=%d", video_id)
            return None

        user_id = channel.user_id
        views = analytics.views if analytics else 0
        likes = analytics.likes if analytics else 0
        comments = analytics.comments if analytics else 0
        avg_views = _get_channel_avg_views(db, channel_id)
        niche = _get_niche_for_channel(db, channel_id)

        prompt = _build_extraction_prompt(
            title=video.title,
            description=video.description,
            views=views,
            likes=likes,
            comments=comments,
            duration=video.duration,
            niche=niche,
            avg_views=avg_views,
        )

        parsed = call_llm_and_parse(
            db,
            prompt,
            user_id=user_id,
            task_type="video_intelligence_extraction",
            video_id=video_id,
        )
        if parsed is None:
            return None

        validated = _validate_extraction(parsed)

        if not validated:
            logger.warning(
                "VideoIntelligence: validation failed for video_id=%d", video_id
            )
            return None

        performance_context = _compute_performance_context(views, avg_views)

        extracted = VideoIntelligenceRepository.upsert(
            db,
            video_id=video_id,
            user_id=user_id,
            channel_id=channel_id,
            topic=validated["topic"],
            sub_topics=validated.get("sub_topics", []),
            content_format=validated.get("content_format", "other"),
            target_audience=validated.get("target_audience"),
            difficulty_level=validated.get("difficulty_level", "intermediate"),
            hook_type=validated.get("hook_type", "other"),
            structure_pattern=validated.get("structure_pattern", []),
            style=validated.get("style", "educational"),
            emotional_trigger=validated.get("emotional_trigger", "other"),
            keywords=validated.get("keywords", []),
            ai_summary=validated.get("ai_summary"),
            ai_reasoning=validated.get("ai_reasoning"),
            performance_context=performance_context,
            confidence_score=0.85,
            extraction_version=EXTRACTION_PROMPT_VERSION,
            content_hash=new_hash,
        )

        logger.info(
            "VideoIntelligence: extracted for video_id=%d (topic=%s, format=%s)",
            video_id, validated["topic"], validated.get("content_format"),
        )

        return {
            "video_id": video_id,
            "topic": extracted.topic,
            "content_format": extracted.content_format,
            "performance_context": extracted.performance_context,
        }

    @staticmethod
    def extract_for_channel(
        db: Session,
        channel_id: int,
        max_videos: int = MAX_EXTRACTION_PER_SYNC,
    ) -> dict:
        videos = (
            db.query(Video, VideoAnalytics)
            .outerjoin(VideoAnalytics, Video.id == VideoAnalytics.video_id)
            .filter(Video.channel_id == channel_id)
            .order_by(Video.published_at.desc())
            .all()
        )

        video_data = []
        for video, analytics in videos:
            content_hash = _compute_video_hash(video)
            video_data.append((video, analytics, content_hash))

        needs_extraction = VideoIntelligenceRepository.get_needing_extraction(
            db,
            channel_id,
            [(v.id, h) for v, _, h in video_data],
            limit=max_videos,
        )
        needs_extraction_ids = {vid for vid, _ in needs_extraction}

        results = {
            "extracted": 0,
            "skipped": 0,
            "failed": 0,
            "errors": [],
        }

        for video, analytics, content_hash in video_data:
            if video.id not in needs_extraction_ids:
                results["skipped"] += 1
                continue

            try:
                outcome = VideoIntelligenceService.extract_for_video(
                    db, video, analytics,
                )
                if outcome:
                    results["extracted"] += 1
                else:
                    results["failed"] += 1
                    results["errors"].append({
                        "video_id": video.id,
                        "error": "extraction returned no result",
                    })
            except Exception as e:
                results["failed"] += 1
                results["errors"].append({
                    "video_id": video.id,
                    "error": str(e),
                })

        logger.info(
            "VideoIntelligence: channel_id=%d extracted=%d skipped=%d failed=%d",
            channel_id, results["extracted"], results["skipped"], results["failed"],
        )

        return results

    @staticmethod
    def get_video_intelligence(
        db: Session,
        video_id: int,
    ) -> dict | None:
        vi = VideoIntelligenceRepository.get_by_video_id(db, video_id)
        if not vi:
            return None
        return {
            "id": vi.id,
            "video_id": vi.video_id,
            "topic": vi.topic,
            "sub_topics": vi.sub_topics,
            "content_format": vi.content_format,
            "target_audience": vi.target_audience,
            "difficulty_level": vi.difficulty_level,
            "hook_type": vi.hook_type,
            "structure_pattern": vi.structure_pattern,
            "style": vi.style,
            "emotional_trigger": vi.emotional_trigger,
            "keywords": vi.keywords,
            "ai_summary": vi.ai_summary,
            "performance_context": vi.performance_context,
            "confidence_score": vi.confidence_score,
            "extraction_version": vi.extraction_version,
            "extracted_at": vi.extracted_at,
        }

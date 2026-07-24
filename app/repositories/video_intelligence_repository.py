from sqlalchemy.orm import Session

from app.models.video_intelligence import VideoIntelligence


class VideoIntelligenceRepository:

    @staticmethod
    def get_by_video_id(
        db: Session,
        video_id: int,
    ) -> VideoIntelligence | None:
        return (
            db.query(VideoIntelligence)
            .filter(VideoIntelligence.video_id == video_id)
            .first()
        )

    @staticmethod
    def get_by_user_id(
        db: Session,
        user_id: int,
        limit: int = 100,
    ) -> list[VideoIntelligence]:
        return (
            db.query(VideoIntelligence)
            .filter(VideoIntelligence.user_id == user_id)
            .order_by(VideoIntelligence.updated_at.desc())
            .limit(limit)
            .all()
        )

    @staticmethod
    def get_by_channel_id(
        db: Session,
        channel_id: int,
        limit: int = 100,
    ) -> list[VideoIntelligence]:
        return (
            db.query(VideoIntelligence)
            .filter(VideoIntelligence.channel_id == channel_id)
            .order_by(VideoIntelligence.updated_at.desc())
            .limit(limit)
            .all()
        )

    @staticmethod
    def get_videos_missing_intelligence(
        db: Session,
        channel_id: int,
        video_ids: list[int],
    ) -> list[int]:
        existing = (
            db.query(VideoIntelligence.video_id)
            .filter(
                VideoIntelligence.channel_id == channel_id,
                VideoIntelligence.video_id.in_(video_ids),
            )
            .all()
        )
        existing_set = {row[0] for row in existing}
        return [vid for vid in video_ids if vid not in existing_set]

    @staticmethod
    def get_videos_with_stale_intelligence(
        db: Session,
        channel_id: int,
        video_hashes: dict[int, str],
    ) -> list[int]:
        video_ids = list(video_hashes.keys())
        rows = (
            db.query(VideoIntelligence.video_id, VideoIntelligence.content_hash)
            .filter(
                VideoIntelligence.channel_id == channel_id,
                VideoIntelligence.video_id.in_(video_ids),
            )
            .all()
        )
        stale = []
        for row in rows:
            current_hash = video_hashes.get(row.video_id)
            if current_hash and row.content_hash != current_hash:
                stale.append(row.video_id)
        return stale

    @staticmethod
    def create(
        db: Session,
        *,
        video_id: int,
        user_id: int,
        channel_id: int,
        topic: str | None = None,
        sub_topics: list | None = None,
        content_format: str | None = None,
        target_audience: str | None = None,
        difficulty_level: str | None = None,
        hook_type: str | None = None,
        structure_pattern: list | None = None,
        style: str | None = None,
        emotional_trigger: str | None = None,
        keywords: list | None = None,
        ai_summary: str | None = None,
        ai_reasoning: str | None = None,
        performance_context: str | None = None,
        confidence_score: float = 0.0,
        extraction_version: str = "1.0",
        content_hash: str | None = None,
        extracted_at=None,
    ) -> VideoIntelligence:
        from datetime import datetime, timezone

        vi = VideoIntelligence(
            video_id=video_id,
            user_id=user_id,
            channel_id=channel_id,
            topic=topic,
            sub_topics=sub_topics or [],
            content_format=content_format,
            target_audience=target_audience,
            difficulty_level=difficulty_level,
            hook_type=hook_type,
            structure_pattern=structure_pattern or [],
            style=style,
            emotional_trigger=emotional_trigger,
            keywords=keywords or [],
            ai_summary=ai_summary,
            ai_reasoning=ai_reasoning,
            performance_context=performance_context,
            confidence_score=confidence_score,
            extraction_version=extraction_version,
            content_hash=content_hash,
            extracted_at=extracted_at or datetime.now(timezone.utc).replace(tzinfo=None),
        )
        db.add(vi)
        db.flush()
        db.refresh(vi)
        return vi

    @staticmethod
    def update(
        db: Session,
        intelligence: VideoIntelligence,
        *,
        topic: str | None = None,
        sub_topics: list | None = None,
        content_format: str | None = None,
        target_audience: str | None = None,
        difficulty_level: str | None = None,
        hook_type: str | None = None,
        structure_pattern: list | None = None,
        style: str | None = None,
        emotional_trigger: str | None = None,
        keywords: list | None = None,
        ai_summary: str | None = None,
        ai_reasoning: str | None = None,
        performance_context: str | None = None,
        confidence_score: float | None = None,
        extraction_version: str | None = None,
        content_hash: str | None = None,
    ) -> VideoIntelligence:
        from datetime import datetime, timezone

        if topic is not None:
            intelligence.topic = topic
        if sub_topics is not None:
            intelligence.sub_topics = sub_topics
        if content_format is not None:
            intelligence.content_format = content_format
        if target_audience is not None:
            intelligence.target_audience = target_audience
        if difficulty_level is not None:
            intelligence.difficulty_level = difficulty_level
        if hook_type is not None:
            intelligence.hook_type = hook_type
        if structure_pattern is not None:
            intelligence.structure_pattern = structure_pattern
        if style is not None:
            intelligence.style = style
        if emotional_trigger is not None:
            intelligence.emotional_trigger = emotional_trigger
        if keywords is not None:
            intelligence.keywords = keywords
        if ai_summary is not None:
            intelligence.ai_summary = ai_summary
        if ai_reasoning is not None:
            intelligence.ai_reasoning = ai_reasoning
        if performance_context is not None:
            intelligence.performance_context = performance_context
        if confidence_score is not None:
            intelligence.confidence_score = confidence_score
        if extraction_version is not None:
            intelligence.extraction_version = extraction_version
        if content_hash is not None:
            intelligence.content_hash = content_hash
        intelligence.extracted_at = datetime.now(timezone.utc).replace(tzinfo=None)
        intelligence.updated_at = datetime.now(timezone.utc).replace(tzinfo=None)

        db.flush()
        db.refresh(intelligence)
        return intelligence

    @staticmethod
    def upsert(
        db: Session,
        *,
        video_id: int,
        user_id: int,
        channel_id: int,
        **kwargs,
    ) -> VideoIntelligence:
        existing = VideoIntelligenceRepository.get_by_video_id(db, video_id)
        if existing:
            return VideoIntelligenceRepository.update(
                db, existing, **kwargs
            )
        return VideoIntelligenceRepository.create(
            db,
            video_id=video_id,
            user_id=user_id,
            channel_id=channel_id,
            **kwargs,
        )

    @staticmethod
    def get_needing_extraction(
        db: Session,
        channel_id: int,
        video_data: list[tuple[int, str]],
        limit: int = 20,
    ) -> list[tuple[int, str]]:
        video_ids = [v[0] for v in video_data]
        existing = (
            db.query(VideoIntelligence.video_id, VideoIntelligence.content_hash)
            .filter(
                VideoIntelligence.channel_id == channel_id,
                VideoIntelligence.video_id.in_(video_ids),
            )
            .all()
        )
        existing_map = {row.video_id: row.content_hash for row in existing}

        needs_extraction = []
        for vid, content_hash in video_data:
            stored_hash = existing_map.get(vid)
            if stored_hash is None or stored_hash != content_hash:
                needs_extraction.append(vid)

        result = [
            (vid, h) for vid, h in video_data if vid in needs_extraction
        ]
        return result[:limit]

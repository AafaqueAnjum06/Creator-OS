from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models.video_transcript_intelligence import VideoTranscriptIntelligence


class VideoTranscriptIntelligenceRepository:

    @staticmethod
    def get_by_video_id(
        db: Session,
        video_id: int,
    ) -> VideoTranscriptIntelligence | None:
        return (
            db.query(VideoTranscriptIntelligence)
            .filter(VideoTranscriptIntelligence.video_id == video_id)
            .first()
        )

    @staticmethod
    def get_by_user_id(
        db: Session,
        user_id: int,
        limit: int = 500,
    ) -> list[VideoTranscriptIntelligence]:
        return (
            db.query(VideoTranscriptIntelligence)
            .filter(VideoTranscriptIntelligence.user_id == user_id)
            .order_by(VideoTranscriptIntelligence.updated_at.desc())
            .limit(limit)
            .all()
        )

    @staticmethod
    def get_by_channel_id(
        db: Session,
        channel_id: int,
        limit: int = 500,
    ) -> list[VideoTranscriptIntelligence]:
        return (
            db.query(VideoTranscriptIntelligence)
            .filter(VideoTranscriptIntelligence.channel_id == channel_id)
            .order_by(VideoTranscriptIntelligence.updated_at.desc())
            .limit(limit)
            .all()
        )

    @staticmethod
    def create(
        db: Session,
        *,
        video_id: int,
        user_id: int,
        channel_id: int,
        hook_analysis: dict | None = None,
        structure_analysis: list | None = None,
        teaching_style: str | None = None,
        complexity_level: str | None = None,
        cta_analysis: dict | None = None,
        key_concepts: list | None = None,
        summary: str | None = None,
        confidence_score: float = 0.0,
        extraction_version: str = "1.0",
        transcript_hash: str | None = None,
    ) -> VideoTranscriptIntelligence:
        ti = VideoTranscriptIntelligence(
            video_id=video_id,
            user_id=user_id,
            channel_id=channel_id,
            hook_analysis=hook_analysis,
            structure_analysis=structure_analysis or [],
            teaching_style=teaching_style,
            complexity_level=complexity_level,
            cta_analysis=cta_analysis,
            key_concepts=key_concepts or [],
            summary=summary,
            confidence_score=confidence_score,
            extraction_version=extraction_version,
            transcript_hash=transcript_hash,
            extracted_at=datetime.now(timezone.utc).replace(tzinfo=None),
        )
        db.add(ti)
        db.flush()
        db.refresh(ti)
        return ti

    @staticmethod
    def update(
        db: Session,
        intelligence: VideoTranscriptIntelligence,
        *,
        hook_analysis: dict | None = None,
        structure_analysis: list | None = None,
        teaching_style: str | None = None,
        complexity_level: str | None = None,
        cta_analysis: dict | None = None,
        key_concepts: list | None = None,
        summary: str | None = None,
        confidence_score: float | None = None,
        extraction_version: str | None = None,
        transcript_hash: str | None = None,
    ) -> VideoTranscriptIntelligence:
        if hook_analysis is not None:
            intelligence.hook_analysis = hook_analysis
        if structure_analysis is not None:
            intelligence.structure_analysis = structure_analysis
        if teaching_style is not None:
            intelligence.teaching_style = teaching_style
        if complexity_level is not None:
            intelligence.complexity_level = complexity_level
        if cta_analysis is not None:
            intelligence.cta_analysis = cta_analysis
        if key_concepts is not None:
            intelligence.key_concepts = key_concepts
        if summary is not None:
            intelligence.summary = summary
        if confidence_score is not None:
            intelligence.confidence_score = confidence_score
        if extraction_version is not None:
            intelligence.extraction_version = extraction_version
        if transcript_hash is not None:
            intelligence.transcript_hash = transcript_hash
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
    ) -> VideoTranscriptIntelligence:
        existing = VideoTranscriptIntelligenceRepository.get_by_video_id(db, video_id)
        if existing:
            return VideoTranscriptIntelligenceRepository.update(
                db, existing, **kwargs,
            )
        return VideoTranscriptIntelligenceRepository.create(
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
    ) -> list[int]:
        video_ids = [v[0] for v in video_data]
        existing = (
            db.query(VideoTranscriptIntelligence.video_id, VideoTranscriptIntelligence.transcript_hash)
            .filter(
                VideoTranscriptIntelligence.channel_id == channel_id,
                VideoTranscriptIntelligence.video_id.in_(video_ids),
            )
            .all()
        )
        existing_map = {row.video_id: row.transcript_hash for row in existing}

        needs_extraction = []
        for vid, transcript_hash in video_data:
            stored_hash = existing_map.get(vid)
            if stored_hash is None or stored_hash != transcript_hash:
                needs_extraction.append(vid)

        return needs_extraction[:limit]

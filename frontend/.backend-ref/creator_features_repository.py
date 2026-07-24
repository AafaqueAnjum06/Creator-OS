from sqlalchemy.orm import Session

from app.models.creator_features import CreatorFeatures


class CreatorFeaturesRepository:

    @staticmethod
    def get_by_user_id(
        db: Session,
        user_id: int
    ) -> CreatorFeatures | None:

        return (
            db.query(CreatorFeatures)
            .filter(CreatorFeatures.user_id == user_id)
            .first()
        )

    @staticmethod
    def create(
        db: Session,
        *,
        user_id: int,
        niche: str | None = None,
        avg_views: int = 0,
        median_views: int = 0,
        avg_ctr: float = 0.0,
        avg_retention: float = 0.0,
        avg_video_duration: int = 0,
        best_topics: list | None = None,
        worst_topics: list | None = None,
        best_upload_days: list | None = None,
        best_upload_time: str | None = None,
        content_style: str | None = None,
        growth_pattern: str | None = None,
        audience_behavior: dict | None = None,
        last_analysis_hash: str | None = None,
    ) -> CreatorFeatures:

        features = CreatorFeatures(
            user_id=user_id,
            niche=niche,
            avg_views=avg_views,
            median_views=median_views,
            avg_ctr=avg_ctr,
            avg_retention=avg_retention,
            avg_video_duration=avg_video_duration,
            best_topics=best_topics or [],
            worst_topics=worst_topics or [],
            best_upload_days=best_upload_days or [],
            best_upload_time=best_upload_time,
            content_style=content_style,
            growth_pattern=growth_pattern,
            audience_behavior=audience_behavior or {},
            last_analysis_hash=last_analysis_hash,
        )

        db.add(features)
        db.flush()
        db.refresh(features)

        return features

    @staticmethod
    def update(
        db: Session,
        features: CreatorFeatures,
        *,
        niche: str | None = None,
        avg_views: int | None = None,
        median_views: int | None = None,
        avg_ctr: float | None = None,
        avg_retention: float | None = None,
        avg_video_duration: int | None = None,
        best_topics: list | None = None,
        worst_topics: list | None = None,
        best_upload_days: list | None = None,
        best_upload_time: str | None = None,
        content_style: str | None = None,
        growth_pattern: str | None = None,
        audience_behavior: dict | None = None,
        last_analysis_hash: str | None = None,
    ) -> CreatorFeatures:

        if niche is not None:
            features.niche = niche
        if avg_views is not None:
            features.avg_views = avg_views
        if median_views is not None:
            features.median_views = median_views
        if avg_ctr is not None:
            features.avg_ctr = avg_ctr
        if avg_retention is not None:
            features.avg_retention = avg_retention
        if avg_video_duration is not None:
            features.avg_video_duration = avg_video_duration
        if best_topics is not None:
            features.best_topics = best_topics
        if worst_topics is not None:
            features.worst_topics = worst_topics
        if best_upload_days is not None:
            features.best_upload_days = best_upload_days
        if best_upload_time is not None:
            features.best_upload_time = best_upload_time
        if content_style is not None:
            features.content_style = content_style
        if growth_pattern is not None:
            features.growth_pattern = growth_pattern
        if audience_behavior is not None:
            features.audience_behavior = audience_behavior
        if last_analysis_hash is not None:
            features.last_analysis_hash = last_analysis_hash

        db.flush()
        db.refresh(features)

        return features

    @staticmethod
    def upsert(
        db: Session,
        *,
        user_id: int,
        **kwargs,
    ) -> CreatorFeatures:
        existing = CreatorFeaturesRepository.get_by_user_id(db, user_id)

        if existing:
            return CreatorFeaturesRepository.update(
                db, existing, **kwargs
            )

        return CreatorFeaturesRepository.create(
            db, user_id=user_id, **kwargs
        )

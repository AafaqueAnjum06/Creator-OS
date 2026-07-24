from datetime import datetime, timedelta, timezone
from sqlalchemy import case, desc, func
from sqlalchemy.orm import Session

from app.models.video import Video
from app.models.video_analytics import VideoAnalytics
from app.models.video_intelligence import VideoIntelligence


def compute_importance_score(
    views: int = 0,
    likes: int = 0,
    comments: int = 0,
    days_since_published: float = 365,
    velocity: float = 0.0,
    failed_before: bool = False,
    missing_intelligence: bool = False,
    is_recent: bool = False,
    creator_selected: bool = False,
) -> float:
    engagement = (likes + comments * 2) / max(views, 1)
    recency_boost = max(0, 1.0 - days_since_published / 90.0)
    view_score = min(1.0, views / 100000.0)
    recency_bonus = 3.0 if is_recent else 0.0
    fail_penalty = 2.0 if failed_before else 0.0
    missing_bonus = 5.0 if missing_intelligence else 0.0
    selected_bonus = 10.0 if creator_selected else 0.0
    velocity_bonus = min(1.0, velocity / 1000.0) * 2.0

    score = (
        view_score * 1.0
        + engagement * 3.0
        + recency_boost * 2.0
        + recency_bonus
        + missing_bonus
        + selected_bonus
        + velocity_bonus
        - fail_penalty
    )
    return max(0, score)


def rank_videos_for_processing(
    db: Session,
    channel_id: int,
    limit: int = 20,
) -> list[tuple[int, float]]:
    thirty_days_ago = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(days=30)
    seven_days_ago = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(days=7)

    videos = (
        db.query(
            Video.id,
            Video.published_at,
            func.coalesce(VideoAnalytics.views, 0).label("views"),
            func.coalesce(VideoAnalytics.likes, 0).label("likes"),
            func.coalesce(VideoAnalytics.comments, 0).label("comments"),
        )
        .outerjoin(VideoAnalytics, Video.id == VideoAnalytics.video_id)
        .filter(Video.channel_id == channel_id)
        .order_by(Video.published_at.desc())
        .all()
    )

    scored: list[tuple[int, float]] = []
    for row in videos:
        published = row.published_at
        days_since = (
            (datetime.now(timezone.utc).replace(tzinfo=None) - published).days
            if published else 365
        )
        is_recent = published is not None and published >= seven_days_ago

        intel = (
            db.query(VideoIntelligence)
            .filter(VideoIntelligence.video_id == row.id)
            .first()
        )
        missing_intelligence = intel is None or not intel.topic
        failed_before = intel is not None and intel.extraction_failed

        score = compute_importance_score(
            views=row.views or 0,
            likes=row.likes or 0,
            comments=row.comments or 0,
            days_since_published=days_since,
            failed_before=failed_before,
            missing_intelligence=missing_intelligence,
            is_recent=is_recent,
        )
        scored.append((row.id, score))

    scored.sort(key=lambda x: x[1], reverse=True)
    return scored[:limit]


def rank_videos_by_sql(
    db: Session,
    channel_id: int,
    limit: int = 50,
) -> list[int]:
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    seven_days_ago = now - timedelta(days=7)

    importance = (
        case(
            (VideoIntelligence.id.is_(None), 5.0),
            (VideoIntelligence.topic.is_(None), 3.0),
            else_=0.0,
        ) +
        case(
            (Video.published_at >= seven_days_ago, 3.0),
            else_=0.0,
        ) +
        func.coalesce(VideoAnalytics.views, 0) / 100000.0 +
        (
            func.coalesce(VideoAnalytics.likes, 0) + func.coalesce(VideoAnalytics.comments, 0) * 2
        ) / func.nullif(func.coalesce(VideoAnalytics.views, 1), 0) * 3.0
    ).label("importance_score")

    ranked = (
        db.query(Video.id)
        .outerjoin(VideoAnalytics, Video.id == VideoAnalytics.video_id)
        .outerjoin(
            VideoIntelligence,
            Video.id == VideoIntelligence.video_id,
        )
        .filter(Video.channel_id == channel_id)
        .order_by(desc(importance))
        .limit(limit)
        .all()
    )
    return [r[0] for r in ranked]

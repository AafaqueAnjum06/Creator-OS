from datetime import datetime, timedelta, timezone
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.video import Video
from app.models.video_analytics_snapshot import VideoAnalyticsSnapshot
from app.models.channel import Channel
from app.core.logger import logger


def _get_latest_snapshot_before(
    db: Session,
    video_ids: list[int],
    cutoff: datetime,
) -> dict[int, dict]:
    if not video_ids:
        return {}
    latest_per_video = (
        db.query(
            VideoAnalyticsSnapshot.video_id,
            func.max(VideoAnalyticsSnapshot.fetched_at).label("max_fetched"),
        )
        .filter(
            VideoAnalyticsSnapshot.video_id.in_(video_ids),
            VideoAnalyticsSnapshot.fetched_at < cutoff,
        )
        .group_by(VideoAnalyticsSnapshot.video_id)
        .subquery()
    )
    rows = (
        db.query(VideoAnalyticsSnapshot)
        .join(
            latest_per_video,
            (VideoAnalyticsSnapshot.video_id == latest_per_video.c.video_id)
            & (VideoAnalyticsSnapshot.fetched_at == latest_per_video.c.max_fetched),
        )
        .all()
    )
    return {
        r.video_id: {
            "id": r.id,
            "views": r.views,
            "likes": r.likes,
            "comments": r.comments,
        }
        for r in rows
    }


class GrowthService:

    @staticmethod
    def get_growth(
        db: Session,
        user_id: int,
        days: int = 7,
        channel_id: int | None = None,
    ) -> dict:
        channel_q = db.query(Channel.id).filter(Channel.user_id == user_id)
        if channel_id is not None:
            channel_q = channel_q.filter(Channel.id == channel_id)
        channel_ids = [row[0] for row in channel_q.all()]
        if not channel_ids:
            return {
                "views_growth": 0.0,
                "likes_growth": 0.0,
                "comments_growth": 0.0,
                "uploads_growth": 0.0,
                "trend_direction": "stable",
                "current_period": {"days": days},
                "previous_period": {"days": days},
            }

        now = datetime.now(timezone.utc)
        current_start = now - timedelta(days=days)
        previous_start = current_start - timedelta(days=days)

        video_ids = [
            row[0]
            for row in db.query(Video.id).filter(Video.channel_id.in_(channel_ids)).all()
        ]

        current_snapshots = _get_latest_snapshot_before(db, video_ids, now)
        previous_snapshots = _get_latest_snapshot_before(db, video_ids, current_start)

        has_comparison = len(current_snapshots) > 0

        current_views = sum(s["views"] for s in current_snapshots.values())
        previous_views = sum(s["views"] for s in previous_snapshots.values())

        current_likes = sum(s["likes"] for s in current_snapshots.values())
        previous_likes = sum(s["likes"] for s in previous_snapshots.values())

        current_comments = sum(s["comments"] for s in current_snapshots.values())
        previous_comments = sum(s["comments"] for s in previous_snapshots.values())

        videos_before = set(
            row[0]
            for row in db.query(Video.id)
            .filter(
                Video.channel_id.in_(channel_ids),
                Video.published_at < current_start,
            )
            .all()
        )
        videos_current = set(
            row[0]
            for row in db.query(Video.id)
            .filter(
                Video.channel_id.in_(channel_ids),
                Video.published_at < now,
            )
            .all()
        )
        uploads_current = len(videos_current - videos_before)
        uploads_previous = len(
            set(
                row[0]
                for row in db.query(Video.id)
                .filter(
                    Video.channel_id.in_(channel_ids),
                    Video.published_at < current_start,
                    Video.published_at >= previous_start,
                )
                .all()
            )
        )

        def pct(a: int, b: int) -> float:
            if b == 0:
                return 100.0 if a > 0 else 0.0
            return round((a - b) / b * 100, 1)

        views_growth_pct = pct(current_views, previous_views)
        likes_growth_pct = pct(current_likes, previous_likes)
        comments_growth_pct = pct(current_comments, previous_comments)
        uploads_growth_pct = pct(uploads_current, uploads_previous)

        avg_pct = (
            views_growth_pct
            + likes_growth_pct
            + comments_growth_pct
            + uploads_growth_pct
        ) / 4

        if avg_pct > 5:
            trend = "up"
        elif avg_pct < -5:
            trend = "down"
        else:
            trend = "stable"

        return {
            "views_growth": views_growth_pct,
            "likes_growth": likes_growth_pct,
            "comments_growth": comments_growth_pct,
            "uploads_growth": uploads_growth_pct,
            "trend_direction": trend,
            "has_comparison": has_comparison,
            "current_period": {
                "days": days,
                "views": current_views,
                "likes": current_likes,
                "comments": current_comments,
                "uploads": uploads_current,
            },
            "previous_period": {
                "days": days,
                "views": previous_views,
                "likes": previous_likes,
                "comments": previous_comments,
                "uploads": uploads_previous,
            },
        }

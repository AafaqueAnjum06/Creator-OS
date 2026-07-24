from collections import defaultdict
from datetime import datetime, timedelta, timezone

from sqlalchemy import func, cast, Date
from sqlalchemy.orm import Session

from app.models.video import Video
from app.models.video_analytics import VideoAnalytics
from app.models.video_analytics_snapshot import VideoAnalyticsSnapshot
from app.models.channel import Channel

from app.schemas.analytics import (
    TimeSeriesPoint,
    AnalyticsTimeSeriesData,
)


class AnalyticsTimeService:

    @staticmethod
    def _get_channel_ids(db: Session, user_id: int, channel_id: int | None = None) -> list[int]:
        query = db.query(Channel.id).filter(Channel.user_id == user_id)
        if channel_id is not None:
            query = query.filter(Channel.id == channel_id)
        return [r[0] for r in query.all()]

    @staticmethod
    def _get_video_ids(db: Session, channel_ids: list[int]) -> list[int]:
        if not channel_ids:
            return []
        return [
            r[0] for r in
            db.query(Video.id).filter(Video.channel_id.in_(channel_ids)).all()
        ]

    @staticmethod
    def _get_current_total(
        db: Session,
        channel_ids: list[int],
    ) -> dict[str, int] | None:
        row = (
            db.query(
                func.coalesce(func.sum(VideoAnalytics.views), 0).label("views"),
                func.coalesce(func.sum(VideoAnalytics.likes), 0).label("likes"),
                func.coalesce(func.sum(VideoAnalytics.comments), 0).label("comments"),
            )
            .join(Video, Video.id == VideoAnalytics.video_id)
            .filter(Video.channel_id.in_(channel_ids))
            .first()
        )
        if row and (row.views > 0 or row.likes > 0 or row.comments > 0):
            return {"views": int(row.views), "likes": int(row.likes), "comments": int(row.comments)}
        return None

    @staticmethod
    def _get_baselines(
        db: Session,
        video_ids: list[int],
        cutoff: datetime,
    ) -> dict[int, dict[str, int]]:
        if not video_ids:
            return {}
        baseline_subq = (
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
        baselines = (
            db.query(
                VideoAnalyticsSnapshot.video_id,
                VideoAnalyticsSnapshot.views,
                VideoAnalyticsSnapshot.likes,
                VideoAnalyticsSnapshot.comments,
            )
            .join(
                baseline_subq,
                (VideoAnalyticsSnapshot.video_id == baseline_subq.c.video_id)
                & (VideoAnalyticsSnapshot.fetched_at == baseline_subq.c.max_fetched),
            )
            .all()
        )
        return {
            b.video_id: {"views": b.views, "likes": b.likes, "comments": b.comments}
            for b in baselines
        }

    @staticmethod
    def _compute_daily_deltas(
        db: Session,
        video_ids: list[int],
        cutoff: datetime,
    ) -> list[TimeSeriesPoint]:
        if not video_ids:
            return []

        date_col = cast(VideoAnalyticsSnapshot.fetched_at, Date).label("date")

        snapshots = (
            db.query(
                VideoAnalyticsSnapshot.video_id,
                date_col,
                VideoAnalyticsSnapshot.views,
                VideoAnalyticsSnapshot.likes,
                VideoAnalyticsSnapshot.comments,
            )
            .filter(
                VideoAnalyticsSnapshot.video_id.in_(video_ids),
                VideoAnalyticsSnapshot.fetched_at >= cutoff,
            )
            .order_by(VideoAnalyticsSnapshot.video_id, VideoAnalyticsSnapshot.fetched_at)
            .all()
        )

        if not snapshots:
            return []

        baseline_map = AnalyticsTimeService._get_baselines(db, video_ids, cutoff)

        video_snapshots = defaultdict(list)
        for snap in snapshots:
            video_snapshots[snap.video_id].append(snap)

        daily_deltas: dict[str, dict[str, int]] = defaultdict(
            lambda: {"views": 0, "likes": 0, "comments": 0}
        )

        for vid, s_list in video_snapshots.items():
            prev = baseline_map.get(vid, {"views": 0, "likes": 0, "comments": 0})
            for snap in s_list:
                delta_views = max(0, snap.views - prev["views"])
                delta_likes = max(0, snap.likes - prev["likes"])
                delta_comments = max(0, snap.comments - prev["comments"])
                date_key = str(snap.date)
                daily_deltas[date_key]["views"] += delta_views
                daily_deltas[date_key]["likes"] += delta_likes
                daily_deltas[date_key]["comments"] += delta_comments
                prev = {"views": snap.views, "likes": snap.likes, "comments": snap.comments}

        return [
            TimeSeriesPoint(date=d, views=v["views"], likes=v["likes"], comments=v["comments"])
            for d, v in sorted(daily_deltas.items())
        ]

    @staticmethod
    def get_daily_series(
        db: Session,
        user_id: int,
        days: int = 30,
        channel_id: int | None = None,
    ) -> AnalyticsTimeSeriesData:
        channel_ids = AnalyticsTimeService._get_channel_ids(db, user_id, channel_id=channel_id)

        if not channel_ids:
            return AnalyticsTimeSeriesData(points=[], has_data=False)

        video_ids = AnalyticsTimeService._get_video_ids(db, channel_ids)

        cutoff = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(days=days)

        points = AnalyticsTimeService._compute_daily_deltas(db, video_ids, cutoff)

        if len(points) < 2:
            current = AnalyticsTimeService._get_current_total(db, channel_ids)
            if current:
                today_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")
                points = [
                    TimeSeriesPoint(
                        date=today_str,
                        views=current["views"],
                        likes=current["likes"],
                        comments=current["comments"],
                    )
                ]

        return AnalyticsTimeSeriesData(
            points=points,
            has_data=len(points) >= 1,
        )

    @staticmethod
    def get_weekly_series(
        db: Session,
        user_id: int,
        weeks: int = 12,
        channel_id: int | None = None,
    ) -> AnalyticsTimeSeriesData:
        channel_ids = AnalyticsTimeService._get_channel_ids(db, user_id, channel_id=channel_id)

        if not channel_ids:
            return AnalyticsTimeSeriesData(points=[], has_data=False)

        video_ids = AnalyticsTimeService._get_video_ids(db, channel_ids)

        cutoff = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(weeks=weeks)

        daily_points = AnalyticsTimeService._compute_daily_deltas(db, video_ids, cutoff)

        weekly_buckets: dict[str, dict[str, int]] = defaultdict(
            lambda: {"views": 0, "likes": 0, "comments": 0}
        )

        for point in daily_points:
            dt = datetime.strptime(point.date, "%Y-%m-%d").date()
            week_start = dt - timedelta(days=dt.weekday())
            key = str(week_start)
            weekly_buckets[key]["views"] += point.views
            weekly_buckets[key]["likes"] += point.likes
            weekly_buckets[key]["comments"] += point.comments

        points = [
            TimeSeriesPoint(date=ds, **data)
            for ds, data in sorted(weekly_buckets.items())
        ]

        if len(points) < 2:
            current = AnalyticsTimeService._get_current_total(db, channel_ids)
            if current:
                today_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")
                points = [
                    TimeSeriesPoint(
                        date=today_str,
                        views=current["views"],
                        likes=current["likes"],
                        comments=current["comments"],
                    )
                ]

        return AnalyticsTimeSeriesData(
            points=points,
            has_data=len(points) >= 1,
        )

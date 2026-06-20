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
    def _get_channel_ids(db: Session, user_id: int) -> list[int]:
        rows = (
            db.query(Channel.id)
            .filter(Channel.user_id == user_id)
            .all()
        )
        return [r[0] for r in rows]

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
    def get_daily_series(
        db: Session,
        user_id: int,
        days: int = 30,
    ) -> AnalyticsTimeSeriesData:
        channel_ids = AnalyticsTimeService._get_channel_ids(db, user_id)

        if not channel_ids:
            return AnalyticsTimeSeriesData(points=[], has_data=False)

        cutoff = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(days=days)

        date_col = cast(VideoAnalyticsSnapshot.fetched_at, Date).label("date")

        rows = (
            db.query(
                date_col,
                func.coalesce(func.sum(VideoAnalyticsSnapshot.views), 0).label("views"),
                func.coalesce(func.sum(VideoAnalyticsSnapshot.likes), 0).label("likes"),
                func.coalesce(func.sum(VideoAnalyticsSnapshot.comments), 0).label("comments"),
            )
            .join(Video, Video.id == VideoAnalyticsSnapshot.video_id)
            .filter(
                Video.channel_id.in_(channel_ids),
                VideoAnalyticsSnapshot.fetched_at >= cutoff,
            )
            .group_by(date_col)
            .order_by(date_col.asc())
            .all()
        )

        points = [
            TimeSeriesPoint(
                date=str(row.date),
                views=int(row.views),
                likes=int(row.likes),
                comments=int(row.comments),
            )
            for row in rows
        ]

        # Fallback: if snapshots have insufficient data, try current VideoAnalytics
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
    ) -> AnalyticsTimeSeriesData:
        channel_ids = AnalyticsTimeService._get_channel_ids(db, user_id)

        if not channel_ids:
            return AnalyticsTimeSeriesData(points=[], has_data=False)

        cutoff = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(weeks=weeks)

        date_col = cast(VideoAnalyticsSnapshot.fetched_at, Date).label("date")

        rows = (
            db.query(
                date_col,
                func.coalesce(func.sum(VideoAnalyticsSnapshot.views), 0).label("views"),
                func.coalesce(func.sum(VideoAnalyticsSnapshot.likes), 0).label("likes"),
                func.coalesce(func.sum(VideoAnalyticsSnapshot.comments), 0).label("comments"),
            )
            .join(Video, Video.id == VideoAnalyticsSnapshot.video_id)
            .filter(
                Video.channel_id.in_(channel_ids),
                VideoAnalyticsSnapshot.fetched_at >= cutoff,
            )
            .group_by(date_col)
            .order_by(date_col.asc())
            .all()
        )

        # Aggregate daily data into weekly buckets
        weekly_buckets: dict[str, dict[str, int]] = {}

        for row in rows:
            row_date = row.date
            if isinstance(row_date, str):
                dt = datetime.strptime(row_date, "%Y-%m-%d").date()
            else:
                dt = row_date

            # ISO week: Monday is start of week
            week_start = dt - timedelta(days=dt.weekday())
            key = str(week_start)

            if key not in weekly_buckets:
                weekly_buckets[key] = {"views": 0, "likes": 0, "comments": 0}

            weekly_buckets[key]["views"] += int(row.views)
            weekly_buckets[key]["likes"] += int(row.likes)
            weekly_buckets[key]["comments"] += int(row.comments)

        points = [
            TimeSeriesPoint(
                date=date_str,
                views=data["views"],
                likes=data["likes"],
                comments=data["comments"],
            )
            for date_str, data in sorted(weekly_buckets.items())
        ]

        # Fallback: if snapshots have insufficient data, try current VideoAnalytics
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

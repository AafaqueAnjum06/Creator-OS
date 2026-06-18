from datetime import datetime, timedelta, timezone

from sqlalchemy import func, cast, Date
from sqlalchemy.orm import Session

from app.models.video import Video
from app.models.video_analytics_snapshot import VideoAnalyticsSnapshot
from app.models.channel import Channel

from app.schemas.analytics import (
    TimeSeriesPoint,
    AnalyticsTimeSeriesData,
)


class AnalyticsTimeService:

    @staticmethod
    def _get_channel_or_none(db: Session, user_id: int) -> Channel | None:
        return (
            db.query(Channel)
            .filter(Channel.user_id == user_id)
            .first()
        )

    @staticmethod
    def get_daily_series(
        db: Session,
        user_id: int,
        days: int = 30,
    ) -> AnalyticsTimeSeriesData:
        channel = AnalyticsTimeService._get_channel_or_none(db, user_id)

        if not channel:
            return AnalyticsTimeSeriesData(points=[], has_data=False)

        cutoff = datetime.now(timezone.utc) - timedelta(days=days)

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
                Video.channel_id == channel.id,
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

        return AnalyticsTimeSeriesData(
            points=points,
            has_data=len(points) >= 2,
        )

    @staticmethod
    def get_weekly_series(
        db: Session,
        user_id: int,
        weeks: int = 12,
    ) -> AnalyticsTimeSeriesData:
        channel = AnalyticsTimeService._get_channel_or_none(db, user_id)

        if not channel:
            return AnalyticsTimeSeriesData(points=[], has_data=False)

        cutoff = datetime.now(timezone.utc) - timedelta(weeks=weeks)

        # Use DATE() for week grouping (works on both SQLite and Postgres
        # when combined with subtracting the weekday offset).
        # For Postgres we could use DATE_TRUNC('week', ...) but DATE()
        # with manual offset is cross-dialect compatible.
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
                Video.channel_id == channel.id,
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

        return AnalyticsTimeSeriesData(
            points=points,
            has_data=len(points) >= 2,
        )

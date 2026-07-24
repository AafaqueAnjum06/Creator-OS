from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.video import Video
from app.models.video_analytics import VideoAnalytics
from app.models.video_analytics_snapshot import VideoAnalyticsSnapshot
from app.models.channel import Channel

from app.core.logger import logger


class DashboardService:

    @staticmethod
    def _get_channel_ids(
        db: Session,
        user_id: int,
        channel_id: int | None = None,
    ) -> list[int]:
        query = db.query(Channel.id).filter(Channel.user_id == user_id)
        if channel_id is not None:
            query = query.filter(Channel.id == channel_id)
        rows = query.all()
        return [row[0] for row in rows]

    @staticmethod
    def _get_channels(
        db: Session,
        user_id: int,
        channel_id: int | None = None,
    ) -> list[Channel]:
        query = db.query(Channel).filter(Channel.user_id == user_id)
        if channel_id is not None:
            query = query.filter(Channel.id == channel_id)
        return query.all()

    @staticmethod
    def get_dashboard(
        db: Session,
        user_id: int,
        channel_id: int | None = None,
    ):

        channels = DashboardService._get_channels(db, user_id, channel_id=channel_id)

        if not channels:
            return {
                "message": "No channel connected"
            }

        channel_ids = [c.id for c in channels]

        result = (
            db.query(
                func.coalesce(func.sum(VideoAnalytics.views), 0).label("total_views"),
                func.coalesce(func.sum(VideoAnalytics.likes), 0).label("total_likes"),
                func.coalesce(func.sum(VideoAnalytics.comments), 0).label("total_comments"),
            )
            .join(Video, Video.id == VideoAnalytics.video_id)
            .filter(Video.channel_id.in_(channel_ids))
            .first()
        )

        top_video_row = (
            db.query(
                Video.title,
                VideoAnalytics.views,
                VideoAnalytics.likes,
                VideoAnalytics.comments
            )
            .join(VideoAnalytics, Video.id == VideoAnalytics.video_id)
            .filter(Video.channel_id.in_(channel_ids))
            .order_by(VideoAnalytics.views.desc())
            .first()
        )

        top_video = None
        if top_video_row:
            top_video = {
                "title": top_video_row.title,
                "views": top_video_row.views,
                "likes": top_video_row.likes,
                "comments": top_video_row.comments
            }

        first = channels[0]

        actual_video_count = (
            db.query(func.count(Video.id))
            .filter(Video.channel_id.in_(channel_ids))
            .scalar()
        ) or 0

        video_counts = dict(
            db.query(Video.channel_id, func.count(Video.id))
            .filter(Video.channel_id.in_(channel_ids))
            .group_by(Video.channel_id)
            .all()
        )

        return {
            "channel": {
                "id": first.id,
                "title": first.title,
                "subscribers": first.subscriber_count,
                "videos": video_counts.get(first.id, 0),
                "views": first.view_count,
                "last_intelligence_updated_at": first.last_intelligence_updated_at,
            },
            "channels": [
                {
                    "title": c.title,
                    "subscribers": c.subscriber_count,
                    "videos": video_counts.get(c.id, 0),
                    "views": c.view_count,
                    "last_intelligence_updated_at": c.last_intelligence_updated_at,
                }
                for c in channels
            ],

            "totals": {
                "views": result.total_views,
                "likes": result.total_likes,
                "comments": result.total_comments,
                "videos": actual_video_count
            },

            "top_video": top_video
        }

    @staticmethod
    def get_videos(
        db: Session,
        user_id: int,
        page: int = 1,
        page_size: int = 20,
        search: str | None = None,
        channel_id: int | None = None,
    ):

        channel_ids = DashboardService._get_channel_ids(db, user_id, channel_id=channel_id)

        if not channel_ids:
            return {
                "items": [],
                "page": page,
                "page_size": page_size,
                "total": 0
            }

        query = (
            db.query(
                Video.id,
                Video.youtube_video_id,
                Video.title,
                Video.published_at,
                Video.thumbnail_url,
                func.coalesce(VideoAnalytics.views, 0).label("views"),
                func.coalesce(VideoAnalytics.likes, 0).label("likes"),
                func.coalesce(VideoAnalytics.comments, 0).label("comments"),
            )
            .outerjoin(VideoAnalytics, Video.id == VideoAnalytics.video_id)
            .filter(Video.channel_id.in_(channel_ids))
            .order_by(Video.published_at.desc())
        )

        if search:
            query = query.filter(Video.title.ilike(f"%{search}%"))

        total = query.count()

        rows = (
            query
            .offset((page - 1) * page_size)
            .limit(page_size)
            .all()
        )

        result = [
            {
                "id": row.id,
                "youtube_video_id": row.youtube_video_id,
                "title": row.title,
                "published_at": row.published_at,
                "views": row.views,
                "likes": row.likes,
                "comments": row.comments,
                "thumbnail_url": row.thumbnail_url,
            }
            for row in rows
        ]

        return {
            "items": result,
            "page": page,
            "page_size": page_size,
            "total": total
        }

    @staticmethod
    def get_growth(
        db: Session,
        user_id: int,
        page: int = 1,
        page_size: int = 20,
        channel_id: int | None = None,
    ):

        channel_ids = DashboardService._get_channel_ids(db, user_id, channel_id=channel_id)

        if not channel_ids:
            return {
                "items": [],
                "page": page,
                "page_size": page_size,
                "total": 0
            }

        # Include videos with >= 1 snapshot — growth from 0 for first snapshot
        video_ids_query = (
            db.query(Video.id)
            .join(VideoAnalyticsSnapshot, Video.id == VideoAnalyticsSnapshot.video_id)
            .filter(Video.channel_id.in_(channel_ids))
            .group_by(Video.id)
            .having(func.count(VideoAnalyticsSnapshot.id) >= 1)
        )

        total = video_ids_query.count()

        paginated_video_tuples = (
            video_ids_query
            .offset((page - 1) * page_size)
            .limit(page_size)
            .all()
        )
        paginated_video_ids = [vid[0] for vid in paginated_video_tuples]

        result = []

        if paginated_video_ids:
            videos = (
                db.query(Video)
                .filter(Video.id.in_(paginated_video_ids))
                .all()
            )
            video_map = {video.id: video for video in videos}

            # Get latest 2 snapshots per video
            snapshot_ranked = (
                db.query(
                    VideoAnalyticsSnapshot.id,
                    VideoAnalyticsSnapshot.video_id,
                    VideoAnalyticsSnapshot.views,
                    VideoAnalyticsSnapshot.likes,
                    VideoAnalyticsSnapshot.comments,
                    VideoAnalyticsSnapshot.fetched_at,
                    func.row_number()
                        .over(
                            partition_by=VideoAnalyticsSnapshot.video_id,
                            order_by=VideoAnalyticsSnapshot.fetched_at.desc()
                        )
                        .label("rank")
                )
                .filter(VideoAnalyticsSnapshot.video_id.in_(paginated_video_ids))
                .subquery()
            )

            snapshot_rows = (
                db.query(snapshot_ranked)
                .filter(snapshot_ranked.c.rank <= 2)
                .order_by(snapshot_ranked.c.video_id, snapshot_ranked.c.rank)
                .all()
            )

            from collections import defaultdict
            snapshots_by_video = defaultdict(list)
            for row in snapshot_rows:
                snapshots_by_video[row.video_id].append(row)

            for video_id in paginated_video_ids:
                video = video_map.get(video_id)
                if not video:
                    continue

                snapshots = snapshots_by_video.get(video_id, [])
                if not snapshots:
                    continue

                latest = snapshots[0]
                if len(snapshots) >= 2:
                    previous = snapshots[1]
                    view_growth = latest.views - previous.views
                    like_growth = latest.likes - previous.likes
                    comment_growth = latest.comments - previous.comments
                else:
                    # First snapshot — growth from zero (baseline)
                    view_growth = latest.views
                    like_growth = latest.likes
                    comment_growth = latest.comments

                result.append(
                    {
                        "title": video.title,
                        "view_growth": view_growth,
                        "like_growth": like_growth,
                        "comment_growth": comment_growth,
                    }
                )

        return {
            "items": result,
            "page": page,
            "page_size": page_size,
            "total": total
        }

    @staticmethod
    def get_top_videos(
        db: Session,
        user_id: int,
        channel_id: int | None = None,
    ):

        channel_ids = DashboardService._get_channel_ids(db, user_id, channel_id=channel_id)

        if not channel_ids:
            return []

        rows = (
            db.query(
                Video.title,
                VideoAnalytics.views,
                VideoAnalytics.likes,
                VideoAnalytics.comments
            )
            .join(VideoAnalytics, Video.id == VideoAnalytics.video_id)
            .filter(Video.channel_id.in_(channel_ids))
            .order_by(VideoAnalytics.views.desc())
            .limit(10)
            .all()
        )

        return [
            {
                "title": row.title,
                "views": row.views,
                "likes": row.likes,
                "comments": row.comments
            }
            for row in rows
        ]

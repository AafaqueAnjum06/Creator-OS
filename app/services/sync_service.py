import re

from sqlalchemy.orm import Session

from app.repositories.user_repository import UserRepository
from app.repositories.channel_repository import ChannelRepository
from app.repositories.video_repository import VideoRepository

from app.services.google_token_service import GoogleTokenService
from app.services.youtube_service import YouTubeService

from app.models.video_analytics import VideoAnalytics
from app.models.video_analytics_snapshot import VideoAnalyticsSnapshot

from app.core.logger import logger


def _parse_iso_duration(iso_duration: str) -> int | None:
    match = re.match(
        r'PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?',
        iso_duration
    )
    if not match:
        return None
    hours = int(match.group(1) or 0)
    minutes = int(match.group(2) or 0)
    seconds = int(match.group(3) or 0)
    return hours * 3600 + minutes * 60 + seconds


class SyncService:

    @staticmethod
    def _sync_channel_analytics(
        db: Session,
        access_token: str,
        channel
    ) -> int:

        videos = (
            VideoRepository.get_by_channel_id(
                db,
                channel.id
            )
        )

        if not videos:
            return 0

        video_map = {
            video.youtube_video_id: video
            for video in videos
        }

        video_ids = list(video_map.keys())
        all_items = YouTubeService.get_all_video_statistics(
            access_token,
            video_ids
        )

        video_id_to_stats = {}
        for item in all_items:
            youtube_video_id = item["id"]
            video = video_map.get(youtube_video_id)
            if not video:
                continue
            stats = item["statistics"]
            video_id_to_stats[video.id] = {
                "views": int(stats.get("viewCount", 0)),
                "likes": int(stats.get("likeCount", 0)),
                "comments": int(stats.get("commentCount", 0)),
            }
            if video.duration is None:
                content_details = item.get("contentDetails", {})
                iso_duration = content_details.get("duration")
                if iso_duration:
                    video.duration = _parse_iso_duration(iso_duration)

        if not video_id_to_stats:
            return 0

        video_db_ids = list(video_id_to_stats.keys())

        existing_analytics_rows = (
            db.query(VideoAnalytics)
            .filter(VideoAnalytics.video_id.in_(video_db_ids))
            .all()
        )
        existing_analytics = {
            row.video_id: row
            for row in existing_analytics_rows
        }

        existing_video_ids = set(existing_analytics.keys())

        for video_id, stats in video_id_to_stats.items():
            if video_id in existing_video_ids:
                analytics = existing_analytics[video_id]
                analytics.views = stats["views"]
                analytics.likes = stats["likes"]
                analytics.comments = stats["comments"]
            else:
                analytics = VideoAnalytics(
                    video_id=video_id,
                    views=stats["views"],
                    likes=stats["likes"],
                    comments=stats["comments"],
                )
                db.add(analytics)
                existing_video_ids.add(video_id)

        latest_snapshot_rows = (
            db.query(
                VideoAnalyticsSnapshot.video_id,
                VideoAnalyticsSnapshot.views,
                VideoAnalyticsSnapshot.likes,
                VideoAnalyticsSnapshot.comments,
            )
            .filter(VideoAnalyticsSnapshot.video_id.in_(video_db_ids))
            .distinct(VideoAnalyticsSnapshot.video_id)
            .order_by(
                VideoAnalyticsSnapshot.video_id,
                VideoAnalyticsSnapshot.fetched_at.desc(),
            )
            .all()
        )
        latest_snapshots = {
            row.video_id: row
            for row in latest_snapshot_rows
        }

        for video_id, stats in video_id_to_stats.items():
            snapshot = VideoAnalyticsSnapshot(
                video_id=video_id,
                views=stats["views"],
                likes=stats["likes"],
                comments=stats["comments"],
            )
            db.add(snapshot)

        return len(video_id_to_stats)

    @staticmethod
    def sync_analytics(
        db: Session,
        user_id: int,
        channel_id: int | None = None
    ):

        refresh_token = (
            UserRepository.get_refresh_token(
                db,
                user_id
            )
        )

        access_token = (
            GoogleTokenService.refresh_access_token(
                refresh_token
            )
        )

        if channel_id:
            channel = ChannelRepository.get_by_id(db, channel_id)
            channels = [channel] if channel else []
        else:
            channels = ChannelRepository.get_all_by_user_id(db, user_id)

        if not channels:
            logger.warning(
                "No channels found for user_id=%d",
                user_id
            )
            return 0

        total_synced = 0
        for channel in channels:
            synced = SyncService._sync_channel_analytics(
                db,
                access_token,
                channel
            )
            total_synced += synced

        db.commit()

        logger.info(
            "Analytics sync complete: user_id=%d, "
            "channels=%d, total_synced=%d",
            user_id, len(channels), total_synced
        )

        return total_synced

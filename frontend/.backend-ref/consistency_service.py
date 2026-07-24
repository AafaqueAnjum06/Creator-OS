from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.video import Video
from app.models.channel import Channel

from app.core.logger import logger


class ConsistencyService:

    @staticmethod
    def reconcile_channel_video_count(
        db: Session,
        channel: Channel
    ) -> bool:
        actual_count = (
            db.query(func.count(Video.id))
            .filter(Video.channel_id == channel.id)
            .scalar()
        ) or 0

        if channel.video_count != actual_count:
            logger.info(
                "Reconciling channel_id=%d (%s) video_count: "
                "cache=%d actual=%d",
                channel.id, channel.title,
                channel.video_count, actual_count
            )
            channel.video_count = actual_count
            db.flush()
            return True

        return False

    @staticmethod
    def reconcile_all_user_channels(
        db: Session,
        user_id: int
    ) -> list[dict]:
        channels = (
            db.query(Channel)
            .filter(Channel.user_id == user_id)
            .all()
        )

        results = []
        for channel in channels:
            updated = ConsistencyService.reconcile_channel_video_count(
                db, channel
            )
            results.append({
                "channel_id": channel.id,
                "channel_title": channel.title,
                "video_count_cache": channel.video_count,
                "updated": updated
            })

        return results

    @staticmethod
    def get_data_health(
        db: Session,
        user_id: int | None = None
    ) -> dict:
        query = db.query(Channel)
        if user_id:
            query = query.filter(Channel.user_id == user_id)

        channels = query.all()

        total_channels = len(channels)
        total_videos_actual = 0
        total_videos_cache = 0
        mismatches = 0
        details = []

        for channel in channels:
            actual_count = (
                db.query(func.count(Video.id))
                .filter(Video.channel_id == channel.id)
                .scalar()
            ) or 0

            total_videos_actual += actual_count
            total_videos_cache += channel.video_count

            is_mismatch = channel.video_count != actual_count
            if is_mismatch:
                mismatches += 1

            details.append({
                "channel_id": channel.id,
                "channel_title": channel.title,
                "video_count_cache": channel.video_count,
                "video_count_actual": actual_count,
                "mismatch": is_mismatch
            })

        return {
            "channels": total_channels,
            "videos": total_videos_actual,
            "channel_video_cache": total_videos_cache,
            "mismatch": mismatches > 0,
            "mismatch_count": mismatches,
            "details": details
        }

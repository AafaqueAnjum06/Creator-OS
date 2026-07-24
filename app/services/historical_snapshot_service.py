import random
from collections import defaultdict
from datetime import datetime, timedelta, timezone

from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from sqlalchemy.orm import Session

from app.core.logger import logger
from app.models.channel import Channel
from app.models.video import Video
from app.models.video_analytics import VideoAnalytics
from app.models.video_analytics_snapshot import VideoAnalyticsSnapshot
from app.repositories.channel_repository import ChannelRepository
from app.repositories.user_repository import UserRepository
from app.repositories.video_repository import VideoRepository
from app.services.google_token_service import GoogleTokenService
from app.utils.retry import retry_with_backoff

MAX_SNAPSHOTS_PER_VIDEO = 52

PHASE_BOUNDARY_DAYS = [7, 60]

TIER_CONFIGS = {
    "viral": {
        "phase_allocation": [0.40, 0.40, 0.20],
        "growth_exponent": [0.35, 0.65, 1.20],
        "variance": 0.30,
        "confidence_boost": -0.10,
    },
    "normal": {
        "phase_allocation": [0.20, 0.50, 0.30],
        "growth_exponent": [0.60, 1.00, 1.50],
        "variance": 0.15,
        "confidence_boost": 0.00,
    },
    "low": {
        "phase_allocation": [0.10, 0.30, 0.60],
        "growth_exponent": [0.80, 1.20, 1.80],
        "variance": 0.08,
        "confidence_boost": 0.10,
    },
}

ENGAGEMENT_RATES = {
    "viral": {"like_rate": 0.050, "comment_rate": 0.012},
    "normal": {"like_rate": 0.035, "comment_rate": 0.008},
    "low": {"like_rate": 0.020, "comment_rate": 0.005},
}


class HistoricalSnapshotService:

    @staticmethod
    def initialize_for_user(
        db: Session,
        user_id: int,
    ) -> int:
        channels = ChannelRepository.get_all_by_user_id(db, user_id)
        if not channels:
            return 0

        refresh_token = UserRepository.get_refresh_token(db, user_id)
        if not refresh_token:
            logger.warning(
                "No refresh token for user_id=%d, skipping historical snapshots",
                user_id,
            )
            return 0

        access_token = GoogleTokenService.refresh_access_token(refresh_token)

        total_created = 0
        for channel in channels:
            created = HistoricalSnapshotService._initialize_channel(
                db, access_token, channel,
            )
            total_created += created

        if total_created > 0:
            logger.info(
                "Created %d historical snapshots for user_id=%d",
                total_created, user_id,
            )

        return total_created

    @staticmethod
    def _initialize_channel(
        db: Session,
        access_token: str,
        channel: Channel,
    ) -> int:
        videos: list[Video] = VideoRepository.get_by_channel_id(db, channel.id)
        if not videos:
            return 0

        video_ids = [v.id for v in videos]

        has_historical = (
            db.query(VideoAnalyticsSnapshot.id)
            .filter(
                VideoAnalyticsSnapshot.video_id.in_(video_ids),
                VideoAnalyticsSnapshot.snapshot_source != "SYNCED",
            )
            .first()
        )
        if has_historical:
            return 0

        current_stats: dict[int, dict] = {}
        analytics_rows = (
            db.query(VideoAnalytics)
            .filter(VideoAnalytics.video_id.in_(video_ids))
            .all()
        )
        for row in analytics_rows:
            current_stats[row.video_id] = {
                "views": row.views,
                "likes": row.likes,
                "comments": row.comments,
            }

        created = HistoricalSnapshotService._try_youtube_analytics(
            db, access_token, channel, videos, current_stats,
        )
        if created > 0:
            return created

        return HistoricalSnapshotService._estimate_snapshots(
            db, channel, videos, current_stats,
        )

    @staticmethod
    @retry_with_backoff(max_retries=2, exceptions=(HttpError, Exception))
    def _try_youtube_analytics(
        db: Session,
        access_token: str,
        channel: Channel,
        videos: list[Video],
        current_stats: dict[int, dict],
    ) -> int:
        try:
            credentials = Credentials(token=access_token)
            youtube_analytics = build(
                "youtubeAnalytics", "v2", credentials=credentials,
            )

            try:
                now = datetime.now(timezone.utc)
                one_year_ago = now - timedelta(days=365)
                start_date = one_year_ago.strftime("%Y-%m-%d")
                end_date = now.strftime("%Y-%m-%d")

                response = (
                    youtube_analytics.reports()
                    .query(
                        ids=f"channel=={channel.youtube_channel_id}",
                        startDate=start_date,
                        endDate=end_date,
                        metrics="views,likes,comments,estimatedMinutesWatched",
                        dimensions="day,video",
                        sort="day",
                        maxResults=10000,
                    )
                    .execute()
                )
            finally:
                youtube_analytics.close()

            rows = response.get("rows", [])
            if not rows:
                logger.info(
                    "YouTube Analytics returned no rows for channel %s",
                    channel.youtube_channel_id,
                )
                return 0

            video_map = {v.youtube_video_id: v for v in videos}

            daily_by_video: dict[str, list[tuple[str, int, int, int]]] = defaultdict(list)
            for row in rows:
                day = row[0]
                youtube_video_id = row[1]
                views = int(row[2])
                likes = int(row[3])
                comments = int(row[4])
                daily_by_video[youtube_video_id].append((day, views, likes, comments))

            created = 0
            for youtube_video_id, daily_rows in daily_by_video.items():
                video = video_map.get(youtube_video_id)
                if not video:
                    continue

                daily_rows.sort(key=lambda r: r[0])

                cum_views = 0
                cum_likes = 0
                cum_comments = 0

                for day, views, likes, comments in daily_rows:
                    cum_views += views
                    cum_likes += likes
                    cum_comments += comments

                    snapshot_date = datetime.strptime(
                        day, "%Y-%m-%d",
                    ).replace(tzinfo=timezone.utc)

                    snapshot = VideoAnalyticsSnapshot(
                        video_id=video.id,
                        views=cum_views,
                        likes=cum_likes,
                        comments=cum_comments,
                        fetched_at=snapshot_date,
                        snapshot_source="YOUTUBE_ANALYTICS",
                        confidence_score=0.95,
                    )
                    db.add(snapshot)
                    created += 1

            logger.info(
                "YouTube Analytics API: created %d snapshots for channel %s",
                created, channel.youtube_channel_id,
            )

            return created

        except (HttpError, Exception) as e:
            logger.info(
                "YouTube Analytics API unavailable for channel %s: %s",
                channel.youtube_channel_id, str(e),
            )
            return 0

    @staticmethod
    def _estimate_snapshots(
        db: Session,
        channel: Channel,
        videos: list[Video],
        current_stats: dict[int, dict],
    ) -> int:
        now = datetime.now(timezone.utc)
        created = 0

        channel_avg_views_per_day = (
            HistoricalSnapshotService._compute_channel_avg_views_per_day(
                videos, current_stats, now,
            )
        )

        for video in videos:
            if video.id not in current_stats:
                continue

            stats = current_stats[video.id]
            pub = video.published_at.replace(tzinfo=timezone.utc) if video.published_at.tzinfo is None else video.published_at
            total_days = (now - pub).days
            if total_days < 7:
                continue

            tier = HistoricalSnapshotService._classify_tier(
                stats["views"], total_days, channel_avg_views_per_day,
            )

            config = TIER_CONFIGS[tier]
            engagement = ENGAGEMENT_RATES[tier]

            rng = random.Random(video.id)

            num_snapshots = min(
                MAX_SNAPSHOTS_PER_VIDEO,
                total_days // 7,
            )
            if num_snapshots < 1:
                continue

            step_days = total_days / (num_snapshots + 1)

            for i in range(1, num_snapshots + 1):
                days_since_publish = int(i * step_days)
                snapshot_date = video.published_at + timedelta(
                    days=days_since_publish,
                )

                progress = (
                    HistoricalSnapshotService._growth_progress(
                        days_since_publish, total_days, config,
                    )
                )

                variation = rng.uniform(
                    -config["variance"], config["variance"],
                )
                adjusted_progress = max(
                    0.0, min(1.0, progress * (1.0 + variation)),
                )

                estimated_views = int(stats["views"] * adjusted_progress)

                estimated_likes = (
                    HistoricalSnapshotService._estimate_engagement(
                        estimated_views,
                        stats.get("likes", 0),
                        stats["views"],
                        total_days,
                        days_since_publish,
                        engagement["like_rate"],
                    )
                )
                estimated_comments = (
                    HistoricalSnapshotService._estimate_engagement(
                        estimated_views,
                        stats.get("comments", 0),
                        stats["views"],
                        total_days,
                        days_since_publish,
                        engagement["comment_rate"],
                    )
                )

                confidence = round(
                    max(0.0, min(1.0,
                        0.7 + config["confidence_boost"]
                        + 0.2 * adjusted_progress
                    )),
                    2,
                )

                snapshot = VideoAnalyticsSnapshot(
                    video_id=video.id,
                    views=estimated_views,
                    likes=estimated_likes,
                    comments=estimated_comments,
                    fetched_at=snapshot_date,
                    snapshot_source="ESTIMATED",
                    confidence_score=confidence,
                )
                db.add(snapshot)
                created += 1

        return created

    @staticmethod
    def _compute_channel_avg_views_per_day(
        videos: list[Video],
        current_stats: dict[int, dict],
        now: datetime,
    ) -> float:
        total_weighted_views = 0
        total_weighted_days = 0

        for video in videos:
            if video.id not in current_stats:
                continue
            pub = video.published_at.replace(tzinfo=timezone.utc) if video.published_at.tzinfo is None else video.published_at
            days = max(1, (now - pub).days)
            total_weighted_views += current_stats[video.id]["views"]
            total_weighted_days += days

        if total_weighted_days <= 0:
            return 0.0

        return total_weighted_views / total_weighted_days

    @staticmethod
    def _classify_tier(
        views: int,
        total_days: int,
        channel_avg_per_day: float,
    ) -> str:
        if channel_avg_per_day <= 0:
            return "normal"

        video_views_per_day = views / max(1, total_days)
        ratio = video_views_per_day / channel_avg_per_day

        if ratio >= 1.8:
            return "viral"
        elif ratio >= 0.4:
            return "normal"
        else:
            return "low"

    @staticmethod
    def _growth_progress(
        days_since_publish: int,
        total_days: int,
        config: dict,
    ) -> float:
        allocations = config["phase_allocation"]
        exponents = config["growth_exponent"]

        cum_alloc = [
            allocations[0],
            allocations[0] + allocations[1],
            1.0,
        ]

        p1_end = min(PHASE_BOUNDARY_DAYS[0], total_days)
        p2_end = min(PHASE_BOUNDARY_DAYS[1], total_days)

        if total_days <= PHASE_BOUNDARY_DAYS[0]:
            phase_idx = 0
            phase_start = 0
            phase_end = p1_end
            target_start = 0.0
            target_end = 1.0
        elif total_days <= PHASE_BOUNDARY_DAYS[1]:
            if days_since_publish <= p1_end:
                phase_idx = 0
                phase_start = 0
                phase_end = p1_end
                target_start = 0.0
                target_end = cum_alloc[0]
            else:
                phase_idx = 1
                phase_start = p1_end
                phase_end = p2_end
                target_start = cum_alloc[0]
                target_end = 1.0
        else:
            if days_since_publish <= p1_end:
                phase_idx = 0
                phase_start = 0
                phase_end = p1_end
                target_start = 0.0
                target_end = cum_alloc[0]
            elif days_since_publish <= p2_end:
                phase_idx = 1
                phase_start = p1_end
                phase_end = p2_end
                target_start = cum_alloc[0]
                target_end = cum_alloc[1]
            else:
                phase_idx = 2
                phase_start = p2_end
                phase_end = total_days
                target_start = cum_alloc[1]
                target_end = 1.0

        phase_duration = phase_end - phase_start
        elapsed_in_phase = max(0, days_since_publish - phase_start)
        progress_in_phase = (
            elapsed_in_phase / phase_duration
            if phase_duration > 0
            else 1.0
        )

        exponent = exponents[min(phase_idx, 2)]
        phase_progress = progress_in_phase ** exponent

        return target_start + (target_end - target_start) * phase_progress

    @staticmethod
    def _estimate_engagement(
        estimated_views: int,
        real_final_engagement: int,
        real_final_views: int,
        total_days: int,
        days_since_publish: int,
        rate: float,
    ) -> int:
        if real_final_engagement > 0 and real_final_views > 0:
            proportion = days_since_publish / max(1, total_days)
            scaled = int(real_final_engagement * proportion)
            return max(0, scaled)
        else:
            estimated = int(estimated_views * rate)
            return max(0, estimated)

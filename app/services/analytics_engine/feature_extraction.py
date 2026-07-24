import re
import statistics
from collections import Counter, defaultdict
from datetime import datetime, timezone, timedelta

from sqlalchemy import func
from sqlalchemy.orm import Session
from sqlalchemy.orm import joinedload

from app.models.video import Video
from app.models.video_analytics import VideoAnalytics
from app.models.video_analytics_snapshot import VideoAnalyticsSnapshot
from app.models.video_intelligence import VideoIntelligence
from app.models.channel import Channel

from app.core.logger import logger

STOP_WORDS = {
    "the", "a", "an", "is", "are", "was", "were", "be", "been",
    "being", "have", "has", "had", "do", "does", "did", "will",
    "would", "could", "should", "may", "might", "shall", "can",
    "to", "of", "in", "for", "on", "with", "at", "by", "from",
    "up", "about", "into", "over", "after", "before", "between",
    "under", "and", "but", "or", "nor", "not", "so", "yet",
    "both", "either", "neither", "each", "every", "all", "any",
    "few", "more", "most", "other", "some", "such", "no", "only",
    "own", "same", "than", "too", "very", "just", "because",
    "as", "until", "while", "that", "this", "these", "those",
    "it", "its", "you", "your", "we", "our", "they", "their",
    "what", "which", "who", "whom", "when", "where", "why",
    "how", "get", "got", "use", "using", "used", "make",
    "making", "made", "new", "one", "like", "also", "top",
    "best", "great", "way", "need", "vs", "amp",
}

FORMAT_PATTERNS = [
    ("tutorial", ["tutorial", "how to", "guide", "walkthrough", "step by step", "beginner", "tips"]),
    ("review", ["review", "vs", "comparison", "best", "worth it", "honest"]),
    ("listicle", ["top", "best", "worst", "reasons", "ways", "tips", "things"]),
    ("vlog", ["vlog", "day in the life", "weekend", "daily"]),
    ("explainer", ["what is", "why", "how does", "explained", "science"]),
    ("unboxing", ["unboxing", "opening", "first look"]),
    ("challenge", ["challenge", "try not to", "attempt"]),
    ("reaction", ["reaction", "reacting", "reacts", "first time seeing"]),
    ("interview", ["interview", "talks to", "conversation with"]),
    ("live", ["live", "stream", "livestream"]),
    ("shorts", ["#shorts", "shorts"]),
    ("podcast", ["podcast", "#podcast", "episode"]),
    ("news", ["news", "update", "breaking", "recap"]),
]


def _extract_topics(title: str) -> list[str]:
    title_lower = title.lower()
    title_lower = re.sub(r"[^a-z0-9\s]", " ", title_lower)
    words = title_lower.split()
    words = [w.strip() for w in words if len(w.strip()) > 2]
    words = [w for w in words if w not in STOP_WORDS]
    return words


def _detect_format(title: str, intelligence_format: str | None = None) -> str | None:
    if intelligence_format:
        return intelligence_format
    if not title:
        return None
    title_lower = title.lower()
    for fmt_name, patterns in FORMAT_PATTERNS:
        if any(p in title_lower for p in patterns):
            return fmt_name
    return None


def _cluster_topics(keywords: list[str]) -> list[dict]:
    if not keywords:
        return []
    clusters = []
    word_sets = [set(k.lower().split()) for k in keywords]
    assigned = set()
    for i, ws in enumerate(word_sets):
        if i in assigned:
            continue
        cluster = [keywords[i]]
        assigned.add(i)
        for j in range(i + 1, len(word_sets)):
            if j in assigned:
                continue
            overlap = ws & word_sets[j]
            if overlap:
                cluster.append(keywords[j])
                assigned.add(j)
        clusters.append({
            "core_topics": cluster[:3],
            "size": len(cluster),
        })
    clusters.sort(key=lambda c: c["size"], reverse=True)
    return clusters


class FeatureExtractionService:

    @staticmethod
    def _get_channel_ids(
        db: Session,
        user_id: int
    ) -> list[int]:
        rows = (
            db.query(Channel.id)
            .filter(Channel.user_id == user_id)
            .all()
        )
        return [row[0] for row in rows]

    @staticmethod
    def _get_videos_with_analytics(
        db: Session,
        channel_ids: list[int],
    ):
        return (
            db.query(
                Video.id,
                Video.title,
                Video.published_at,
                Video.duration,
                func.coalesce(VideoAnalytics.views, 0).label("views"),
                func.coalesce(VideoAnalytics.likes, 0).label("likes"),
                func.coalesce(VideoAnalytics.comments, 0).label("comments"),
            )
            .outerjoin(VideoAnalytics, Video.id == VideoAnalytics.video_id)
            .filter(Video.channel_id.in_(channel_ids))
            .order_by(Video.published_at.desc())
            .all()
        )

    @staticmethod
    def _get_video_intelligence(
        db: Session, channel_ids: list[int],
    ):
        return (
            db.query(VideoIntelligence)
            .filter(VideoIntelligence.channel_id.in_(channel_ids))
            .all()
        )

    @staticmethod
    def _get_lifecycle_data(
        db: Session, channel_ids: list[int],
    ):
        one_week_ago = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(days=7)
        return (
            db.query(
                VideoAnalyticsSnapshot.video_id,
                func.avg(VideoAnalyticsSnapshot.views).label("snapshot_views"),
                func.count(VideoAnalyticsSnapshot.id).label("snapshot_count"),
            )
            .join(Video, VideoAnalyticsSnapshot.video_id == Video.id)
            .filter(Video.channel_id.in_(channel_ids))
            .filter(VideoAnalyticsSnapshot.fetched_at >= one_week_ago)
            .group_by(VideoAnalyticsSnapshot.video_id)
            .all()
        )

    @staticmethod
    def _compute_duration_performance(rows) -> tuple:
        duration_performance = defaultdict(lambda: {"views": 0, "count": 0})
        for row in rows:
            if row.duration is not None:
                if row.duration < 180:
                    bucket = "under_3min"
                elif row.duration < 300:
                    bucket = "3_5min"
                elif row.duration < 480:
                    bucket = "5_8min"
                elif row.duration < 720:
                    bucket = "8_12min"
                elif row.duration < 1200:
                    bucket = "12_20min"
                elif row.duration < 1800:
                    bucket = "20_30min"
                else:
                    bucket = "over_30min"
                duration_performance[bucket]["views"] += row.views
                duration_performance[bucket]["count"] += 1

        best = max(
            duration_performance,
            key=lambda b: duration_performance[b]["views"] / duration_performance[b]["count"]
            if duration_performance[b]["count"] > 0 else 0,
        ) if duration_performance else None

        return best, dict(duration_performance)

    @staticmethod
    def _compute_topic_performance(rows) -> tuple:
        topic_performance = defaultdict(lambda: {"views": 0, "count": 0})
        for row in rows:
            topics = _extract_topics(row.title)
            for topic in topics:
                topic_performance[topic]["views"] += row.views
                topic_performance[topic]["count"] += 1

        topic_avg_views = {
            topic: data["views"] / data["count"]
            for topic, data in topic_performance.items()
            if data["count"] >= 2
        }

        sorted_topics = sorted(
            topic_avg_views.items(),
            key=lambda x: x[1],
            reverse=True,
        )

        best_topics = [t for t, _ in sorted_topics[:5]] if sorted_topics else []
        worst_topics = [t for t, _ in sorted_topics[-5:]] if len(sorted_topics) > 5 else []
        topic_clusters = _cluster_topics(best_topics)

        return best_topics, worst_topics, topic_clusters

    @staticmethod
    def _compute_weekday_performance(rows) -> list[str]:
        weekday_views = defaultdict(list)
        for row in rows:
            if row.published_at:
                weekday = row.published_at.strftime("%A")
                weekday_views[weekday].append(row.views)

        weekday_avg = {
            day: int(sum(views) / len(views))
            for day, views in weekday_views.items()
        }

        sorted_days = sorted(
            weekday_avg.items(),
            key=lambda x: x[1],
            reverse=True,
        )

        return [day for day, _ in sorted_days[:3]] if sorted_days else []

    @staticmethod
    def _detect_content_formats(rows, video_intelligence_rows) -> tuple:
        format_counts = Counter()
        for vi in video_intelligence_rows:
            if vi.content_format:
                format_counts[vi.content_format] += 1

        detected_formats = set()
        for row in rows:
            fmt = _detect_format(row.title)
            if fmt:
                detected_formats.add(fmt)

        all_formats = list(detected_formats | set(format_counts.keys()))
        primary = max(all_formats, key=lambda f: format_counts.get(f, 0)) if all_formats else None
        return all_formats, primary

    @staticmethod
    def extract_features(
        db: Session,
        user_id: int,
    ) -> dict:

        channel_ids = FeatureExtractionService._get_channel_ids(db, user_id)

        if not channel_ids:
            return FeatureExtractionService._empty_features()

        rows = FeatureExtractionService._get_videos_with_analytics(
            db, channel_ids
        )

        if not rows:
            return FeatureExtractionService._empty_features("insufficient_data")

        views_list = [r.views for r in rows if r.views > 0]
        likes_list = [r.likes for r in rows]
        comments_list = [r.comments for r in rows]

        avg_views = int(sum(views_list) / len(views_list)) if views_list else 0
        sorted_views = sorted(views_list)
        n = len(sorted_views)
        median_views = (
            sorted_views[n // 2] if n % 2 == 1
            else (sorted_views[n // 2 - 1] + sorted_views[n // 2]) // 2
            if n > 0
            else 0
        )

        avg_likes = int(sum(likes_list) / len(likes_list)) if likes_list else 0
        avg_comments = int(sum(comments_list) / len(comments_list)) if comments_list else 0

        total_views = sum(views_list) if views_list else 1
        total_likes = sum(likes_list)
        total_comments = sum(comments_list)
        avg_ctr = round((total_likes / total_views) * 100, 2) if total_views > 0 else 0.0

        durations = [r.duration for r in rows if r.duration is not None]
        avg_video_duration = int(sum(durations) / len(durations)) if durations else 0

        best_duration_bucket, duration_performance = FeatureExtractionService._compute_duration_performance(rows)
        best_topics, worst_topics, topic_clusters = FeatureExtractionService._compute_topic_performance(rows)
        best_upload_days = FeatureExtractionService._compute_weekday_performance(rows)

        growth_pattern = FeatureExtractionService._analyze_growth(rows)

        niche = FeatureExtractionService._detect_niche(best_topics)

        audience_behavior = {
            "avg_likes_per_video": avg_likes,
            "avg_comments_per_video": avg_comments,
            "like_to_view_ratio": avg_ctr,
            "total_videos_analyzed": len(rows),
        }

        video_intelligence_rows = FeatureExtractionService._get_video_intelligence(db, channel_ids)
        all_formats, primary_format = FeatureExtractionService._detect_content_formats(rows, video_intelligence_rows)

        upload_cadence = FeatureExtractionService._analyze_upload_cadence(rows)

        lifecycle = FeatureExtractionService._analyze_lifecycle(db, channel_ids, rows)

        return {
            "niche": niche,
            "avg_views": avg_views,
            "median_views": median_views,
            "avg_ctr": avg_ctr,
            "avg_retention": 0.0,
            "avg_video_duration": avg_video_duration,
            "best_duration_bucket": best_duration_bucket,
            "duration_performance": dict(duration_performance),
            "best_topics": best_topics,
            "worst_topics": worst_topics,
            "best_upload_days": best_upload_days,
            "best_upload_time": None,
            "content_style": niche,
            "growth_pattern": growth_pattern,
            "audience_behavior": audience_behavior,
            "content_formats": all_formats,
            "primary_format": primary_format,
            "topic_clusters": topic_clusters,
            "upload_cadence": upload_cadence,
            "video_lifecycle": lifecycle,
        }

    @staticmethod
    def _empty_features(growth: str = "not_started") -> dict:
        return {
            "niche": None,
            "avg_views": 0,
            "median_views": 0,
            "avg_ctr": 0.0,
            "avg_retention": 0.0,
            "avg_video_duration": 0,
            "best_duration_bucket": None,
            "duration_performance": {},
            "best_topics": [],
            "worst_topics": [],
            "best_upload_days": [],
            "best_upload_time": None,
            "content_style": None,
            "growth_pattern": growth,
            "audience_behavior": {},
            "content_formats": [],
            "primary_format": None,
            "topic_clusters": [],
            "upload_cadence": {},
            "video_lifecycle": {},
        }

    @staticmethod
    def _analyze_upload_cadence(rows) -> dict:
        timestamps = [r.published_at for r in rows if r.published_at]
        if len(timestamps) < 2:
            return {"avg_gap_days": 0, "consistency": "insufficient_data", "streak_detected": False}

        timestamps.sort()
        gaps = [(timestamps[i] - timestamps[i - 1]).total_seconds() / 86400 for i in range(1, len(timestamps))]

        avg_gap = statistics.mean(gaps) if gaps else 0
        cv = statistics.stdev(gaps) / avg_gap if len(gaps) > 1 and avg_gap > 0 else 99

        if len(gaps) >= 3:
            recent_gaps = gaps[-3:]
            recent_avg = statistics.mean(recent_gaps) if recent_gaps else 0
            overall_avg = avg_gap
            streak_detected = recent_avg < overall_avg * 0.8 if overall_avg > 0 else False
        else:
            streak_detected = False

        if avg_gap <= 2:
            frequency = "daily"
        elif avg_gap <= 7:
            frequency = "weekly"
        elif avg_gap <= 14:
            frequency = "biweekly"
        elif avg_gap <= 30:
            frequency = "monthly"
        else:
            frequency = "infrequent"

        if cv < 0.3:
            consistency = "high"
        elif cv < 0.7:
            consistency = "moderate"
        else:
            consistency = "low"

        return {
            "avg_gap_days": round(avg_gap, 1),
            "frequency": frequency,
            "consistency": consistency,
            "streak_detected": streak_detected,
        }

    @staticmethod
    def _analyze_lifecycle(db: Session, channel_ids: list[int], rows) -> dict:
        lifecycle_data = FeatureExtractionService._get_lifecycle_data(db, channel_ids)
        if not lifecycle_data:
            recent_views = [r.views for r in rows[:5] if r.views > 0]
            all_views = [r.views for r in rows if r.views > 0]
            if not recent_views or not all_views:
                return {}
            recent_avg = statistics.mean(recent_views)
            all_avg = statistics.mean(all_views)
            return {
                "recent_boost_ratio": round(recent_avg / all_avg, 2) if all_avg > 0 else 1.0,
                "has_snapshot_data": False,
            }

        avg_views_with_snapshots = statistics.mean(d.snapshot_views for d in lifecycle_data)
        has_active_lifecycle = avg_views_with_snapshots > 0

        return {
            "videos_with_recent_snapshots": len(lifecycle_data),
            "avg_recent_snapshot_views": round(avg_views_with_snapshots, 0),
            "has_active_lifecycle": has_active_lifecycle,
            "has_snapshot_data": True,
        }

    @staticmethod
    def _analyze_growth(rows) -> str:
        if len(rows) < 4:
            return "insufficient_data"

        half = len(rows) // 2
        recent = rows[:half]
        older = rows[half:]

        recent_avg = int(
            sum(r.views for r in recent) / len(recent)
        ) if recent else 0
        older_avg = int(
            sum(r.views for r in older) / len(older)
        ) if older else 0

        if older_avg == 0:
            return "accelerating"

        ratio = recent_avg / older_avg

        if ratio > 1.2:
            return "accelerating"
        elif ratio > 0.8:
            return "stable"
        else:
            return "declining"

    @staticmethod
    def _detect_niche(best_topics: list[str]) -> str | None:
        if not best_topics:
            return None

        topic_text = " ".join(best_topics).lower()

        niche_patterns = [
            ("AI Education", ["ai", "artificial intelligence", "machine learning", "deep learning", "llm", "gpt"]),
            ("Technology", ["tech", "coding", "programming", "software", "app", "web", "developer"]),
            ("Gaming", ["game", "gaming", "minecraft", "fortnite", "roblox", "fps"]),
            ("Education", ["tutorial", "learn", "course", "guide", "lesson", "how to", "tips"]),
            ("Entertainment", ["funny", "comedy", "vlog", "challenge", "prank", "reaction"]),
            ("Music", ["music", "song", "beat", "remix", "cover", "instrumental"]),
            ("Business", ["business", "money", "finance", "invest", "startup", "entrepreneur"]),
            ("Health & Fitness", ["health", "fitness", "workout", "diet", "exercise", "yoga"]),
            ("Travel", ["travel", "vlog", "adventure", "destination", "trip"]),
            ("Automation", ["automation", "workflow", "productivity", "tools", "efficiency"]),
        ]

        for niche_name, keywords in niche_patterns:
            if any(kw in topic_text for kw in keywords):
                return niche_name

        return "General Content Creator"

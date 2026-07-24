import statistics
from collections import defaultdict
from datetime import datetime, timezone
from typing import Any

from sqlalchemy.orm import Session

from app.core.logger import logger
from app.models.channel import Channel
from app.models.video import Video
from app.models.video_analytics import VideoAnalytics
from app.models.video_intelligence import VideoIntelligence
from app.models.video_transcript_intelligence import VideoTranscriptIntelligence
from app.models.creator_knowledge_node import CreatorKnowledgeNode
from app.models.creator_experiment import CreatorExperiment


class EvidenceEngineService:

    @staticmethod
    def get_evidence_for_topic(
        db: Session,
        creator_id: int,
        topic: str,
        limit: int = 5,
    ) -> list[dict]:
        rows = (
            db.query(VideoIntelligence, Video, VideoAnalytics)
            .outerjoin(Video, VideoIntelligence.video_id == Video.id)
            .outerjoin(VideoAnalytics, VideoIntelligence.video_id == VideoAnalytics.video_id)
            .filter(
                VideoIntelligence.user_id == creator_id,
                VideoIntelligence.topic.ilike(f"%{topic}%"),
            )
            .limit(limit)
            .all()
        )

        evidence = []
        for ti, video, analytics in rows:
            evidence.append({
                "video_id": ti.video_id,
                "title": video.title if video else "unknown",
                "views": analytics.views if analytics else 0,
                "likes": analytics.likes if analytics else 0,
                "comments": analytics.comments if analytics else 0,
                "topic": ti.topic,
                "content_format": ti.content_format,
                "style": ti.style,
            })

        return evidence

    @staticmethod
    def get_evidence_for_format(
        db: Session,
        creator_id: int,
        content_format: str,
        limit: int = 5,
    ) -> list[dict]:
        rows = (
            db.query(VideoIntelligence, Video, VideoAnalytics)
            .outerjoin(Video, VideoIntelligence.video_id == Video.id)
            .outerjoin(VideoAnalytics, VideoIntelligence.video_id == VideoAnalytics.video_id)
            .filter(
                VideoIntelligence.user_id == creator_id,
                VideoIntelligence.content_format == content_format,
            )
            .limit(limit)
            .all()
        )

        evidence = []
        for ti, video, analytics in rows:
            evidence.append({
                "video_id": ti.video_id,
                "title": video.title if video else "unknown",
                "views": analytics.views if analytics else 0,
                "likes": analytics.likes if analytics else 0,
                "comments": analytics.comments if analytics else 0,
                "topic": ti.topic,
                "content_format": ti.content_format,
            })

        return evidence

    @staticmethod
    def get_evidence_for_duration_range(
        db: Session,
        creator_id: int,
        min_duration: int,
        max_duration: int,
        limit: int = 5,
    ) -> list[dict]:
        rows = (
            db.query(Video, VideoAnalytics)
            .join(Video.channel)
            .outerjoin(VideoAnalytics, Video.id == VideoAnalytics.video_id)
            .filter(
                Channel.user_id == creator_id,
                Video.duration >= min_duration,
                Video.duration <= max_duration,
            )
            .limit(limit)
            .all()
        )

        evidence = []
        for v, analytics in rows:
            evidence.append({
                "video_id": v.id,
                "title": v.title or "unknown",
                "views": analytics.views if analytics else 0,
                "likes": analytics.likes if analytics else 0,
                "comments": analytics.comments if analytics else 0,
                "duration": v.duration,
            })

        return evidence

    @staticmethod
    def get_top_performers(
        db: Session,
        creator_id: int,
        metric: str = "views",
        limit: int = 5,
    ) -> list[dict]:
        rows = (
            db.query(Video, VideoAnalytics)
            .join(Video.channel)
            .outerjoin(VideoAnalytics, Video.id == VideoAnalytics.video_id)
            .filter(Channel.user_id == creator_id)
            .all()
        )

        with_metrics = []
        for v, analytics in rows:
            if analytics:
                val = getattr(analytics, metric, 0) or 0
                with_metrics.append({
                    "video_id": v.id,
                    "title": v.title or "unknown",
                    metric: val,
                    "views": analytics.views or 0,
                    "likes": analytics.likes or 0,
                    "comments": analytics.comments or 0,
                    "published_at": v.published_at,
                })

        with_metrics.sort(key=lambda x: x.get(metric, 0), reverse=True)
        return with_metrics[:limit]

    @staticmethod
    def get_bottom_performers(
        db: Session,
        creator_id: int,
        metric: str = "views",
        limit: int = 5,
    ) -> list[dict]:
        rows = (
            db.query(Video, VideoAnalytics)
            .join(Video.channel)
            .outerjoin(VideoAnalytics, Video.id == VideoAnalytics.video_id)
            .filter(Channel.user_id == creator_id)
            .all()
        )

        with_metrics = []
        for v, analytics in rows:
            if analytics:
                val = getattr(analytics, metric, 0) or 0
                with_metrics.append({
                    "video_id": v.id,
                    "title": v.title or "unknown",
                    metric: val,
                    "views": analytics.views or 0,
                    "likes": analytics.likes or 0,
                    "comments": analytics.comments or 0,
                    "published_at": v.published_at,
                })

        with_metrics.sort(key=lambda x: x.get(metric, 0))
        return with_metrics[:limit]

    @staticmethod
    def get_knowledge_evidence(
        db: Session,
        creator_id: int,
        knowledge_type: str | None = None,
        limit: int = 10,
    ) -> list[dict]:
        query = db.query(CreatorKnowledgeNode).filter(
            CreatorKnowledgeNode.creator_id == creator_id,
        )
        if knowledge_type:
            query = query.filter(CreatorKnowledgeNode.knowledge_type == knowledge_type)
        query = query.order_by(CreatorKnowledgeNode.confidence_score.desc())
        nodes = query.limit(limit).all()

        all_video_ids = list({vid for n in nodes for vid in (n.supporting_video_ids or [])[:3]})
        videos_map = {}
        analytics_map = {}
        if all_video_ids:
            video_rows = db.query(Video).filter(Video.id.in_(all_video_ids)).all()
            videos_map = {v.id: v for v in video_rows}
            analytics_rows = (
                db.query(VideoAnalytics)
                .filter(VideoAnalytics.video_id.in_(all_video_ids))
                .all()
            )
            analytics_map = {a.video_id: a for a in analytics_rows}

        evidence = []
        for n in nodes:
            supporting_videos = []
            for vid in (n.supporting_video_ids or [])[:3]:
                video = videos_map.get(vid)
                analytics = analytics_map.get(vid)
                if video:
                    supporting_videos.append({
                        "video_id": vid,
                        "title": video.title or "unknown",
                        "views": analytics.views if analytics else 0,
                    })
            evidence.append({
                "knowledge_id": n.id,
                "type": n.knowledge_type,
                "claim": n.claim,
                "confidence": n.confidence_score,
                "impact": n.impact_score,
                "evidence_count": n.evidence_count,
                "supporting_videos": supporting_videos,
            })

        return evidence

    @staticmethod
    def get_experiment_evidence(
        db: Session,
        creator_id: int,
        limit: int = 10,
    ) -> list[dict]:
        experiments = (
            db.query(CreatorExperiment, Video)
            .outerjoin(Video, CreatorExperiment.video_id == Video.id)
            .filter(CreatorExperiment.creator_id == creator_id)
            .order_by(CreatorExperiment.created_at.desc())
            .limit(limit)
            .all()
        )

        evidence = []
        for e, video in experiments:
            evidence.append({
                "experiment_id": e.id,
                "type": e.experiment_type,
                "hypothesis": e.hypothesis,
                "status": e.status,
                "validation": e.validation,
                "confidence": e.confidence_score,
                "video_title": video.title if video else None,
                "learning_summary": e.learning_summary,
            })

        return evidence

    @staticmethod
    def get_baseline_metrics(
        db: Session,
        creator_id: int,
    ) -> dict:
        rows = (
            db.query(Video, VideoAnalytics)
            .join(Video.channel)
            .outerjoin(VideoAnalytics, Video.id == VideoAnalytics.video_id)
            .filter(Channel.user_id == creator_id)
            .all()
        )

        if not rows:
            return {}

        all_views = []
        all_likes = []
        all_comments = []
        all_durations = []

        for v, analytics in rows:
            if analytics:
                if analytics.views:
                    all_views.append(analytics.views)
                if analytics.likes:
                    all_likes.append(analytics.likes)
                if analytics.comments:
                    all_comments.append(analytics.comments)
            if v.duration:
                all_durations.append(v.duration)

        return {
            "total_videos": len(rows),
            "avg_views": int(statistics.mean(all_views)) if all_views else 0,
            "median_views": int(statistics.median(all_views)) if all_views else 0,
            "max_views": max(all_views) if all_views else 0,
            "avg_likes": int(statistics.mean(all_likes)) if all_likes else 0,
            "avg_comments": int(statistics.mean(all_comments)) if all_comments else 0,
            "avg_duration": int(statistics.mean(all_durations)) if all_durations else 0,
        }

    @staticmethod
    def get_recent_performance_trend(
        db: Session,
        creator_id: int,
        window: int = 10,
    ) -> dict:
        rows = (
            db.query(Video, VideoAnalytics)
            .join(Video.channel)
            .outerjoin(VideoAnalytics, Video.id == VideoAnalytics.video_id)
            .filter(Channel.user_id == creator_id)
            .order_by(Video.published_at.desc())
            .limit(window)
            .all()
        )

        if len(rows) < 3:
            return {"trend": "insufficient_data"}

        recent = []
        for v, analytics in reversed(rows):
            if analytics:
                recent.append({
                    "title": v.title,
                    "views": analytics.views or 0,
                    "days_ago": (datetime.now(timezone.utc) - v.published_at.replace(tzinfo=timezone.utc)).days if v.published_at else 0,
                })

        if len(recent) < 3:
            return {"trend": "insufficient_data"}

        half = len(recent) // 2
        first_half = statistics.mean([r["views"] for r in recent[:half]]) if half > 0 else 0
        second_half = statistics.mean([r["views"] for r in recent[half:]]) if half > 0 else 0

        if first_half == 0:
            change_pct = 0
        else:
            change_pct = (second_half - first_half) / first_half * 100

        return {
            "trend": "up" if change_pct > 10 else "down" if change_pct < -10 else "stable",
            "change_pct": round(change_pct, 1),
            "recent_avg": int(second_half),
            "older_avg": int(first_half),
            "samples": len(recent),
        }

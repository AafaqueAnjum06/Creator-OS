import statistics
from collections import defaultdict
from datetime import datetime, timezone
from typing import Any

from sqlalchemy.orm import Session

from app.core.logger import logger
from app.models.video import Video
from app.models.video_analytics import VideoAnalytics
from app.models.video_intelligence import VideoIntelligence
from app.models.video_transcript_intelligence import VideoTranscriptIntelligence
from app.models.creator_knowledge_node import CreatorKnowledgeNode
from app.models.creator_experiment import CreatorExperiment
from app.repositories.creator_knowledge_repository import CreatorKnowledgeRepository
from app.repositories.channel_repository import ChannelRepository

EVIDENCE_VERSION = "2.0"


class EvidenceNode:
    def __init__(self, evidence_type: str, claim: str, supporting_videos: list, metrics: dict,
                 baseline_comparison: dict | None, confidence: float, source: str):
        self.evidence_type = evidence_type
        self.claim = claim
        self.supporting_videos = supporting_videos
        self.metrics = metrics
        self.baseline_comparison = baseline_comparison or {}
        self.confidence = confidence
        self.source = source
        self.timestamp = datetime.now(timezone.utc)


class EvidenceEngineV2Service:

    @staticmethod
    def gather_evidence_for_recommendation(db: Session, creator_id: int, recommendation_type: str, context: dict) -> list[EvidenceNode]:
        evidence = []

        topic = context.get("topic", "")
        if topic:
            evidence.extend(EvidenceEngineV2Service._get_topic_evidence(db, creator_id, topic))

        content_format = context.get("content_format", "")
        if content_format:
            evidence.extend(EvidenceEngineV2Service._get_format_evidence(db, creator_id, content_format))

        evidence.extend(EvidenceEngineV2Service._get_baseline_evidence(db, creator_id))
        evidence.extend(EvidenceEngineV2Service._get_knowledge_graph_evidence(db, creator_id))
        evidence.extend(EvidenceEngineV2Service._get_experiment_evidence(db, creator_id))
        evidence.extend(EvidenceEngineV2Service._get_comparison_evidence(db, creator_id, context))

        return evidence

    @staticmethod
    def _get_topic_evidence(db: Session, creator_id: int, topic: str) -> list[EvidenceNode]:
        nodes = []
        intelligences = db.query(VideoIntelligence).filter(VideoIntelligence.user_id == creator_id, VideoIntelligence.topic.ilike(f"%{topic}%")).limit(10).all()
        if not intelligences: return nodes

        video_ids = [ti.video_id for ti in intelligences]
        video_map = {v.id: v for v in db.query(Video).filter(Video.id.in_(video_ids)).all()}
        analytics_map = {a.video_id: a for a in db.query(VideoAnalytics).filter(VideoAnalytics.video_id.in_(video_ids)).all()}

        supporting_videos = []
        for ti in intelligences:
            video = video_map.get(ti.video_id)
            analytics = analytics_map.get(ti.video_id)
            if video:
                supporting_videos.append({"video_id": ti.video_id, "title": video.title, "views": analytics.views if analytics else 0, "likes": analytics.likes if analytics else 0, "topic": ti.topic, "format": ti.content_format})

        views = [v["views"] for v in supporting_videos if v["views"] > 0]
        avg_views = statistics.mean(views) if views else 0

        baseline = EvidenceEngineV2Service._get_baseline_stats(db, creator_id)
        comparison = {}
        if baseline.get("avg_views", 0) > 0:
            comparison = {"topic_avg": int(avg_views), "channel_avg": baseline["avg_views"], "ratio": round(avg_views / max(baseline["avg_views"], 1), 2)}

        nodes.append(EvidenceNode(
            evidence_type="topic_performance",
            claim=f"Topic '{topic}' averages {int(avg_views)} views across {len(supporting_videos)} videos",
            supporting_videos=supporting_videos[:5],
            metrics={"avg_views": int(avg_views), "video_count": len(supporting_videos)},
            baseline_comparison=comparison,
            confidence=min(0.5 + len(supporting_videos) * 0.05, 0.95),
            source="deterministic_topic_analysis",
        ))
        return nodes

    @staticmethod
    def _get_format_evidence(db: Session, creator_id: int, content_format: str) -> list[EvidenceNode]:
        intelligences = db.query(VideoIntelligence).filter(VideoIntelligence.user_id == creator_id, VideoIntelligence.content_format == content_format).limit(10).all()
        if not intelligences: return []

        video_ids = [ti.video_id for ti in intelligences]
        video_map = {v.id: v for v in db.query(Video).filter(Video.id.in_(video_ids)).all()}
        analytics_map = {a.video_id: a for a in db.query(VideoAnalytics).filter(VideoAnalytics.video_id.in_(video_ids)).all()}

        videos_data = []
        for ti in intelligences:
            video = video_map.get(ti.video_id)
            analytics = analytics_map.get(ti.video_id)
            if video:
                videos_data.append({"title": video.title, "views": analytics.views if analytics else 0})

        views = [v["views"] for v in videos_data if v["views"] > 0]
        avg_views = statistics.mean(views) if views else 0
        return [EvidenceNode("format_performance", f"'{content_format}' format averages {int(avg_views)} views", videos_data[:5], {"avg_views": int(avg_views), "count": len(videos_data)}, None, min(0.5 + len(videos_data) * 0.05, 0.9), "format_analysis")]

    @staticmethod
    def _get_baseline_evidence(db: Session, creator_id: int) -> list[EvidenceNode]:
        videos = EvidenceEngineV2Service._get_videos_for_creator(db, creator_id)
        if not videos: return []
        video_ids = [v.id for v in videos]
        analytics_map = {a.video_id: a for a in db.query(VideoAnalytics).filter(VideoAnalytics.video_id.in_(video_ids)).all()}
        all_views = []
        for v in videos:
            a = analytics_map.get(v.id)
            if a and a.views: all_views.append(a.views)
        if not all_views: return []
        return [EvidenceNode("channel_baseline", f"Channel averages {int(statistics.mean(all_views))} views per video", [], {"avg_views": int(statistics.mean(all_views)), "median_views": int(statistics.median(all_views)), "total_videos": len(videos)}, None, min(0.5 + len(videos) * 0.02, 0.95), "channel_statistics")]

    @staticmethod
    def _get_knowledge_graph_evidence(db: Session, creator_id: int) -> list[EvidenceNode]:
        nodes = CreatorKnowledgeRepository.get_active_knowledge(db, creator_id, min_confidence=0.5, limit=10)
        evidence_nodes = []
        all_video_ids = list({vid for n in nodes for vid in (n.supporting_video_ids or [])[:3]})
        video_map = {v.id: v for v in db.query(Video).filter(Video.id.in_(all_video_ids)).all()} if all_video_ids else {}
        analytics_map = {a.video_id: a for a in db.query(VideoAnalytics).filter(VideoAnalytics.video_id.in_(all_video_ids)).all()} if all_video_ids else {}
        for n in nodes:
            supporting = []
            for vid in (n.supporting_video_ids or [])[:3]:
                video = video_map.get(vid)
                a = analytics_map.get(vid)
                if video: supporting.append({"video_id": vid, "title": video.title, "views": a.views if a else 0})
            evidence_nodes.append(EvidenceNode("knowledge_pattern", f"Pattern: {n.claim} (confidence: {n.confidence_score:.0%})", supporting, {"confidence": n.confidence_score, "impact": n.impact_score, "evidence_count": n.evidence_count}, None, n.confidence_score, "knowledge_graph"))
        return evidence_nodes

    @staticmethod
    def _get_experiment_evidence(db: Session, creator_id: int) -> list[EvidenceNode]:
        experiments = db.query(CreatorExperiment).filter(CreatorExperiment.creator_id == creator_id).order_by(CreatorExperiment.created_at.desc()).limit(10).all()
        nodes = []
        for e in experiments:
            if e.validation == "validated":
                nodes.append(EvidenceNode("experiment_outcome", f"Validated: {e.hypothesis[:100]} (confidence: {e.confidence_score:.0%})", [], {"status": e.status, "confidence": e.confidence_score, "validation": e.validation}, None, e.confidence_score, "experiment_tracking"))
        return nodes

    @staticmethod
    def _get_comparison_evidence(db: Session, creator_id: int, context: dict) -> list[EvidenceNode]:
        return []

    @staticmethod
    def _get_baseline_stats(db: Session, creator_id: int) -> dict:
        videos = EvidenceEngineV2Service._get_videos_for_creator(db, creator_id)
        if not videos: return {}
        video_ids = [v.id for v in videos]
        analytics_map = {a.video_id: a for a in db.query(VideoAnalytics).filter(VideoAnalytics.video_id.in_(video_ids)).all()}
        all_views = []
        for v in videos:
            a = analytics_map.get(v.id)
            if a and a.views: all_views.append(a.views)
        return {"avg_views": int(statistics.mean(all_views)) if all_views else 0, "total_videos": len(videos)} if all_views else {}

    @staticmethod
    def _get_videos_for_creator(db: Session, creator_id: int) -> list:
        channels = ChannelRepository.get_all_by_user_id(db, creator_id)
        if not channels:
            return []
        channel_ids = [c.id for c in channels]
        return db.query(Video).filter(Video.channel_id.in_(channel_ids)).all()

    @staticmethod
    def get_baseline_metrics(db: Session, creator_id: int) -> dict:
        videos = EvidenceEngineV2Service._get_videos_for_creator(db, creator_id)
        if not videos:
            return {}
        video_ids = [v.id for v in videos]
        analytics_map = {a.video_id: a for a in db.query(VideoAnalytics).filter(VideoAnalytics.video_id.in_(video_ids)).all()}
        all_views = []
        all_likes = []
        all_comments = []
        all_durations = []
        for v in videos:
            analytics = analytics_map.get(v.id)
            if analytics:
                if analytics.views: all_views.append(analytics.views)
                if analytics.likes: all_likes.append(analytics.likes)
                if analytics.comments: all_comments.append(analytics.comments)
            if v.duration: all_durations.append(v.duration)
        return {
            "total_videos": len(videos),
            "avg_views": int(statistics.mean(all_views)) if all_views else 0,
            "median_views": int(statistics.median(all_views)) if all_views else 0,
            "max_views": max(all_views) if all_views else 0,
            "avg_likes": int(statistics.mean(all_likes)) if all_likes else 0,
            "avg_comments": int(statistics.mean(all_comments)) if all_comments else 0,
            "avg_duration": int(statistics.mean(all_durations)) if all_durations else 0,
        }

    @staticmethod
    def get_recent_performance_trend(db: Session, creator_id: int, window: int = 10) -> dict:
        videos = EvidenceEngineV2Service._get_videos_for_creator(db, creator_id)
        videos = sorted(videos, key=lambda v: v.published_at or datetime.min, reverse=True)[:window]
        if len(videos) < 3:
            return {"trend": "insufficient_data"}
        video_ids = [v.id for v in videos]
        analytics_map = {a.video_id: a for a in db.query(VideoAnalytics).filter(VideoAnalytics.video_id.in_(video_ids)).all()}
        recent = []
        for v in reversed(videos):
            analytics = analytics_map.get(v.id)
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

    @staticmethod
    def format_evidence_for_llm(evidence_nodes: list[EvidenceNode]) -> str:
        parts = []
        for e in evidence_nodes:
            parts.append(f"[{e.evidence_type}] {e.claim} (confidence: {e.confidence:.0%})")
            if e.supporting_videos:
                titles = [v["title"] for v in e.supporting_videos[:3]]
                parts.append(f"  Supporting: {'; '.join(titles)}")
        return "\n".join(parts)

    @staticmethod
    def check_evidence_completeness(evidence_nodes: list[EvidenceNode], required_types: list[str]) -> dict:
        found_types = set(e.evidence_type for e in evidence_nodes)
        missing = [t for t in required_types if t not in found_types]
        return {"complete": len(missing) == 0, "missing_types": missing, "total_evidence": len(evidence_nodes)}

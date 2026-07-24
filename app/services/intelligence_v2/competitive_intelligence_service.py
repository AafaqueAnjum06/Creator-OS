import statistics
from collections import defaultdict
from datetime import datetime, timezone
from typing import Any

from sqlalchemy.orm import Session

from app.core.logger import logger
from app.repositories.intelligence_v2.competitive_repository import CompetitiveRepository

COMPETITIVE_VERSION = "2.1"


class CompetitiveIntelligenceService:

    @staticmethod
    def register_creator(
        db: Session,
        creator_id: int,
        name: str,
        niche: str,
        avg_views: float = 0.0,
        avg_ctr: float = 0.0,
        avg_retention: float = 0.0,
        upload_frequency: float = 0.0,
        total_subs: int = 0,
        total_videos: int = 0,
        total_views: int = 0,
        topics: list[str] | None = None,
        formats: list[str] | None = None,
        hook_styles: list[str] | None = None,
    ) -> dict:
        CompetitiveRepository.upsert(
            db=db,
            creator_id=creator_id,
            name=name,
            niche=niche,
            avg_views=avg_views,
            avg_ctr=avg_ctr,
            avg_retention=avg_retention,
            upload_frequency=upload_frequency,
            total_subs=total_subs,
            total_videos=total_videos,
            total_views=total_views,
            topics=topics or [],
            formats=formats or [],
            hook_styles=hook_styles or [],
        )
        logger.info("CompetitiveIntelligence: registered creator_id=%d", creator_id)
        return {"registered": True, "creator_id": creator_id}

    @staticmethod
    def find_nearest_neighbors(db: Session, creator_id: int, n: int = 5) -> list[dict]:
        target = CompetitiveRepository.get_by_creator_id(db, creator_id)
        if not target:
            return []

        all_profiles = CompetitiveRepository.get_all(db)
        scored = []
        for profile in all_profiles:
            if profile.creator_id == creator_id:
                continue
            similarity = CompetitiveIntelligenceService._compute_similarity(target, profile)
            scored.append({
                "creator_id": profile.creator_id,
                "name": profile.name,
                "similarity": similarity,
                "niche": profile.niche,
                "total_subs": profile.total_subs,
            })

        scored.sort(key=lambda x: x["similarity"], reverse=True)
        return scored[:n]

    @staticmethod
    def _compute_similarity(a, b) -> float:
        a_topics = set(a.topics or [])
        b_topics = set(b.topics or [])
        a_formats = set(a.formats or [])
        b_formats = set(b.formats or [])

        niche_score = 1.0 if a.niche == b.niche else 0.3
        topic_overlap = len(a_topics & b_topics) / max(len(a_topics | b_topics), 1)
        format_overlap = len(a_formats & b_formats) / max(len(a_formats | b_formats), 1)
        view_ratio = min(a.avg_views, b.avg_views) / max(max(a.avg_views, b.avg_views), 1)
        sub_ratio = min(a.total_subs, b.total_subs) / max(max(a.total_subs, b.total_subs), 1)
        return round(niche_score * 0.3 + topic_overlap * 0.25 + format_overlap * 0.2 + view_ratio * 0.15 + sub_ratio * 0.1, 3)

    @staticmethod
    def compute_competitive_position(db: Session, creator_id: int, competitors: list[int]) -> dict:
        target = CompetitiveRepository.get_by_creator_id(db, creator_id)
        if not target:
            return {"error": "target_not_found"}

        competitor_profiles = [
            CompetitiveRepository.get_by_creator_id(db, cid)
            for cid in competitors
        ]
        competitor_profiles = [p for p in competitor_profiles if p is not None]
        if not competitor_profiles:
            return {"error": "no_competitors_found"}

        comp_avg_views = statistics.mean([p.avg_views for p in competitor_profiles]) if competitor_profiles else 0
        comp_avg_subs = statistics.mean([p.total_subs for p in competitor_profiles]) if competitor_profiles else 0
        comp_avg_freq = statistics.mean([p.upload_frequency for p in competitor_profiles]) if competitor_profiles else 0

        ctr_gap = target.avg_ctr - (statistics.mean([p.avg_ctr for p in competitor_profiles]) if competitor_profiles else 0)
        retention_gap = target.avg_retention - (statistics.mean([p.avg_retention for p in competitor_profiles]) if competitor_profiles else 0)

        all_views = [p.avg_views for p in competitor_profiles] + [target.avg_views]
        all_views_sorted = sorted(all_views)
        percentile = all_views_sorted.index(target.avg_views) / max(len(all_views_sorted) - 1, 1) * 100 if len(all_views_sorted) > 1 else 50

        missed_opportunities = []
        for cp in competitor_profiles:
            if cp.avg_views > target.avg_views * 1.2:
                for topic in (cp.topics or []):
                    if topic not in (target.topics or []):
                        missed_opportunities.append({
                            "topic": topic,
                            "competitor": cp.name,
                            "estimated_views": int(cp.avg_views),
                        })

        estimated_lost_views = sum(mo["estimated_views"] for mo in missed_opportunities[:5])
        estimated_sub_loss = int(
            estimated_lost_views * (target.total_subs / max(target.total_views, 1)) * 0.5
        ) if target.total_views else 0

        return {
            "position": {
                "percentile": round(percentile, 1),
                "vs_competitors": {
                    "views_gap": int(target.avg_views - comp_avg_views),
                    "subs_gap": int(target.total_subs - comp_avg_subs),
                    "frequency_gap": round(target.upload_frequency - comp_avg_freq, 2),
                    "ctr_advantage": round(ctr_gap, 4),
                    "retention_advantage": round(retention_gap, 4),
                },
            },
            "missed_opportunities": missed_opportunities[:10],
            "estimated_lost_views": estimated_lost_views,
            "estimated_subscriber_loss": estimated_sub_loss,
            "competitive_advantages": ["CTR" if ctr_gap > 0 else None, "Retention" if retention_gap > 0 else None],
            "performance_gaps": [
                "Views" if target.avg_views < comp_avg_views else None,
                "Subscribers" if target.total_subs < comp_avg_subs else None,
            ],
        }

    @staticmethod
    def compute_ranking(db: Session, creator_id: int, metric: str = "avg_views") -> dict:
        all_profiles = CompetitiveRepository.get_all(db)
        if not all_profiles:
            return {"error": "no_data"}

        sorted_by_metric = sorted(
            all_profiles,
            key=lambda p: getattr(p, metric, 0) if hasattr(p, metric) else 0,
            reverse=True,
        )
        target = CompetitiveRepository.get_by_creator_id(db, creator_id)
        if not target:
            return {"error": "not_found"}

        try:
            rank = sorted_by_metric.index(target) + 1
        except ValueError:
            return {"error": "not_found"}

        return {
            "rank": rank,
            "total": len(sorted_by_metric),
            "percentile": round((1 - rank / len(sorted_by_metric)) * 100, 1),
            "metric": metric,
        }

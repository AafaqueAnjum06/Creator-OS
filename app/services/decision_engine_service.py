import statistics
from collections import defaultdict
from datetime import datetime, timezone, timedelta
from typing import Any

from sqlalchemy.orm import Session

from app.core.logger import logger
from app.models.video import Video
from app.models.video_analytics import VideoAnalytics
from app.models.channel import Channel
from app.models.creator_features import CreatorFeatures
from app.models.video_intelligence import VideoIntelligence
from app.models.creator_knowledge_node import CreatorKnowledgeNode
from app.repositories.creator_decision_scores_repository import CreatorDecisionScoresRepository
from app.repositories.channel_repository import ChannelRepository
from app.repositories.video_intelligence_repository import VideoIntelligenceRepository
from app.repositories.creator_knowledge_repository import CreatorKnowledgeRepository


class DecisionEngineService:

    @staticmethod
    def compute_all_scores(
        db: Session,
        creator_id: int,
    ) -> dict:
        scores = {}

        channels = ChannelRepository.get_all_by_user_id(db, creator_id)
        videos = DecisionEngineService._get_videos_with_analytics(db, channels)
        features = DecisionEngineService._get_features(db, creator_id)
        intelligence = VideoIntelligenceRepository.get_by_user_id(db, creator_id, limit=500)
        knowledge = CreatorKnowledgeRepository.get_by_creator_id(db, creator_id, limit=200)

        if not videos:
            scores = DecisionEngineService._empty_scores()
            CreatorDecisionScoresRepository.upsert(db, creator_id=creator_id, scores=scores)
            return scores

        scores["topic_opportunity"] = DecisionEngineService._compute_topic_opportunity(videos, intelligence)
        scores["series_opportunity"] = DecisionEngineService._compute_series_opportunity(intelligence)
        scores["publishing_time"] = DecisionEngineService._compute_publishing_time_score(videos)
        scores["retention_opportunity"] = DecisionEngineService._compute_retention_opportunity(videos)
        scores["ctr_opportunity"] = DecisionEngineService._compute_ctr_opportunity(videos)
        scores["content_gap"] = DecisionEngineService._compute_content_gap_score(videos, intelligence)
        scores["audience_expansion"] = DecisionEngineService._compute_audience_expansion_score(videos, intelligence)
        scores["growth_risk"] = DecisionEngineService._compute_growth_risk_score(videos)
        scores["burnout_risk"] = DecisionEngineService._compute_burnout_risk(videos)
        scores["upload_consistency"] = DecisionEngineService._compute_upload_consistency_score(videos)
        scores["novelty"] = DecisionEngineService._compute_novelty_score(videos, intelligence)
        scores["evergreen"] = DecisionEngineService._compute_evergreen_score(videos)
        scores["momentum"] = DecisionEngineService._compute_momentum_score(videos)
        scores["virality_probability"] = DecisionEngineService._compute_virality_probability(videos)
        scores["subscriber_gain_estimate"] = DecisionEngineService._compute_subscriber_gain_estimate(videos, channels)
        scores["revenue_potential"] = DecisionEngineService._compute_revenue_potential(videos)
        scores["trend_sustainability"] = DecisionEngineService._compute_trend_sustainability(videos)
        scores["experiment_opportunity"] = DecisionEngineService._compute_experiment_opportunity(videos, intelligence)
        scores["topic_saturation"] = DecisionEngineService._compute_topic_saturation(videos, intelligence)
        scores["audience_maturity"] = DecisionEngineService._compute_audience_maturity(videos, channels)
        scores["content_decay_rate"] = DecisionEngineService._compute_content_decay_rate(videos)

        CreatorDecisionScoresRepository.upsert(db, creator_id=creator_id, scores=scores)

        logger.info(
            "DecisionEngine: computed %d scores for creator_id=%d",
            len(scores), creator_id,
        )

        return scores

    @staticmethod
    def _empty_scores() -> dict:
        return {k: 0.0 for k in [
            "topic_opportunity", "series_opportunity", "publishing_time",
            "retention_opportunity", "ctr_opportunity", "content_gap",
            "audience_expansion", "growth_risk", "burnout_risk",
            "upload_consistency", "novelty", "evergreen", "momentum",
            "virality_probability", "subscriber_gain_estimate", "revenue_potential",
            "trend_sustainability", "experiment_opportunity", "topic_saturation",
            "audience_maturity", "content_decay_rate",
        ]}

    @staticmethod
    def _get_videos_with_analytics(
        db: Session,
        channels: list,
    ) -> list[dict]:
        channel_ids = [c.id for c in channels]
        if not channel_ids:
            return []
        rows = (
            db.query(Video, VideoAnalytics)
            .outerjoin(VideoAnalytics, Video.id == VideoAnalytics.video_id)
            .filter(Video.channel_id.in_(channel_ids))
            .all()
        )
        videos_data = [
            {
                "id": v.id,
                "title": v.title or "",
                "published_at": v.published_at,
                "duration": v.duration or 0,
                "views": a.views if a else 0,
                "likes": a.likes if a else 0,
                "comments": a.comments if a else 0,
            }
            for v, a in rows
        ]
        videos_data.sort(key=lambda x: x["published_at"] or datetime.min)
        return videos_data

    @staticmethod
    def _get_features(db: Session, creator_id: int) -> dict:
        features = (
            db.query(CreatorFeatures)
            .filter(CreatorFeatures.user_id == creator_id)
            .first()
        )
        if not features:
            return {}
        return {
            "avg_views": features.avg_views or 0,
            "median_views": features.median_views or 0,
            "avg_ctr": features.avg_ctr or 0.0,
            "best_topics": features.best_topics or [],
            "worst_topics": features.worst_topics or [],
            "avg_video_duration": features.avg_video_duration or 0,
            "niche": features.niche or "",
        }

    @staticmethod
    def _compute_topic_opportunity(
        videos: list[dict],
        intelligence: list,
    ) -> dict:
        if len(videos) < 3:
            return {"score": 0.0, "explanation": "insufficient_data", "top_opportunities": []}

        topic_perf = defaultdict(lambda: {"views": [], "count": 0, "recency": []})
        now = datetime.now(timezone.utc)

        for v in videos:
            if not v["title"]:
                continue
            title_lower = v["title"].lower()
            for ti in intelligence:
                topic = (ti.topic or "").lower().strip()
                if topic and topic in title_lower:
                    topic_perf[topic]["views"].append(v["views"])
                    topic_perf[topic]["count"] += 1
                    days_ago = (now - v["published_at"].replace(tzinfo=timezone.utc)).days if v["published_at"] else 180
                    topic_perf[topic]["recency"].append(max(0, 1 - days_ago / 180))

        avg_views = statistics.mean([v["views"] for v in videos]) if videos else 1

        opportunities = []
        for topic, data in topic_perf.items():
            if data["count"] < 2:
                continue
            mean_views = statistics.mean(data["views"]) if data["views"] else 0
            perf_ratio = mean_views / max(avg_views, 1)
            avg_recency = statistics.mean(data["recency"]) if data["recency"] else 0
            volume = min(data["count"] / 10, 1.0)
            score = min(perf_ratio * 0.5 + avg_recency * 0.3 + volume * 0.2, 1.0)
            if score > 0.3:
                opportunities.append({
                    "topic": topic,
                    "score": round(score, 3),
                    "avg_views": int(mean_views),
                    "vs_average": round(perf_ratio, 2),
                    "video_count": data["count"],
                })

        opportunities.sort(key=lambda x: x["score"], reverse=True)

        return {
            "score": round(opportunities[0]["score"], 3) if opportunities else 0.0,
            "explanation": f"Found {len(opportunities)} topic opportunities",
            "top_opportunities": opportunities[:5],
        }

    @staticmethod
    def _compute_series_opportunity(intelligence: list) -> dict:
        if not intelligence:
            return {"score": 0.0, "explanation": "insufficient_data", "series_candidates": []}

        topic_counts = defaultdict(int)
        for ti in intelligence:
            topic = (ti.topic or "").strip().lower()
            if topic:
                topic_counts[topic] += 1

        candidates = [
            {"topic": t, "existing_videos": c, "series_readiness": min(c / 3, 1.0)}
            for t, c in topic_counts.items()
            if c >= 2
        ]
        candidates.sort(key=lambda x: x["existing_videos"], reverse=True)

        score = min(len(candidates) / 10, 1.0) if candidates else 0.0

        return {
            "score": round(score, 3),
            "explanation": f"{len(candidates)} topics ready for series expansion",
            "series_candidates": candidates[:5],
        }

    @staticmethod
    def _compute_publishing_time_score(videos: list[dict]) -> dict:
        if len(videos) < 5:
            return {"score": 0.0, "explanation": "insufficient_data", "best_day": None, "best_hour": None}

        day_perf = defaultdict(list)
        for v in videos:
            if v["published_at"]:
                day = v["published_at"].strftime("%A")
                day_perf[day].append(v["views"])

        day_avg = {d: statistics.mean(vs) for d, vs in day_perf.items() if vs}
        if not day_avg:
            return {"score": 0.0, "explanation": "no_day_data"}

        overall_avg = statistics.mean(v["views"] for v in videos)
        best_day = max(day_avg, key=day_avg.get)
        best_day_ratio = day_avg[best_day] / max(overall_avg, 1)

        consistency_count = sum(1 for d, v in day_perf.items() if len(v) >= 2)
        score = min(best_day_ratio * 0.5 + consistency_count / 7 * 0.5, 1.0)

        return {
            "score": round(score, 3),
            "explanation": f"Best day: {best_day} ({best_day_ratio:.2f}x average)",
            "best_day": best_day,
            "best_hour": None,
            "day_performance": {d: int(a) for d, a in day_avg.items()},
        }

    @staticmethod
    def _compute_retention_opportunity(videos: list[dict]) -> dict:
        long_videos = [v for v in videos if v["duration"] and v["duration"] >= 480]
        short_videos = [v for v in videos if v["duration"] and v["duration"] < 480]

        if not long_videos or not short_videos:
            return {"score": 0.0, "explanation": "insufficient_data", "optimal_duration": None}

        long_avg = statistics.mean([v["views"] for v in long_videos]) if long_videos else 0
        short_avg = statistics.mean([v["views"] for v in short_videos]) if short_videos else 0
        ratio = long_avg / max(short_avg, 1)
        score = min(abs(ratio - 1) * 2, 1.0)

        return {
            "score": round(score, 3),
            "explanation": f"Long videos perform {ratio:.2f}x short videos",
            "optimal_duration": "long" if ratio > 1.1 else "short" if ratio < 0.9 else "mixed",
            "long_avg": int(long_avg),
            "short_avg": int(short_avg),
        }

    @staticmethod
    def _compute_ctr_opportunity(videos: list[dict]) -> dict:
        if len(videos) < 3:
            return {"score": 0.0, "explanation": "insufficient_data"}

        high_ctr = []
        low_ctr = []
        for v in videos:
            if v["views"] > 0:
                ctr = (v["likes"] / v["views"]) * 100 if v["views"] > 0 else 0
                if v["views"] > statistics.median([x["views"] for x in videos if x["views"] > 0]):
                    high_ctr.append(ctr)
                else:
                    low_ctr.append(ctr)

        avg_high = statistics.mean(high_ctr) if high_ctr else 0
        avg_low = statistics.mean(low_ctr) if low_ctr else 0
        gap = avg_high - avg_low
        score = min(max(gap / 5, 0), 1.0)

        return {
            "score": round(score, 3),
            "explanation": f"CTR gap between top/bottom videos: {gap:.1f}%",
            "avg_high_ctr": round(avg_high, 2),
            "avg_low_ctr": round(avg_low, 2),
        }

    @staticmethod
    def _compute_content_gap_score(
        videos: list[dict],
        intelligence: list,
    ) -> dict:
        if not intelligence:
            return {"score": 0.0, "explanation": "insufficient_data", "gaps": []}

        covered_topics = set()
        for ti in intelligence:
            t = (ti.topic or "").strip().lower()
            if t:
                covered_topics.add(t)
            for st in (ti.sub_topics or []):
                s = st.strip().lower()
                if s:
                    covered_topics.add(s)

        formats_used = set()
        for ti in intelligence:
            f = (ti.content_format or "").strip().lower()
            if f:
                formats_used.add(f)

        common_formats = {"tutorial", "review", "vlog", "comparison", "list", "case_study", "interview", "behind_the_scenes"}
        missing_formats = common_formats - formats_used

        score = min(len(missing_formats) / len(common_formats), 1.0)

        return {
            "score": round(score, 3),
            "explanation": f"{len(missing_formats)} untried content formats",
            "gaps": {
                "missing_formats": sorted(missing_formats),
                "covered_topics_count": len(covered_topics),
            },
        }

    @staticmethod
    def _compute_audience_expansion_score(
        videos: list[dict],
        intelligence: list,
    ) -> dict:
        if not intelligence:
            return {"score": 0.0, "explanation": "insufficient_data"}

        audiences_seen = set()
        difficulties_seen = set()
        for ti in intelligence:
            aud = (ti.target_audience or "").strip().lower()
            if aud:
                audiences_seen.add(aud)
            diff = (ti.difficulty_level or "").strip().lower()
            if diff:
                difficulties_seen.add(diff)

        audience_diversity = len(audiences_seen)
        difficulty_diversity = len(difficulties_seen)

        score = min((audience_diversity + difficulty_diversity) / 10, 1.0)
        expansion_potential = max(0, 1.0 - score)

        return {
            "score": round(expansion_potential, 3),
            "explanation": f"Audience: {audience_diversity} segments, {difficulty_diversity} difficulty levels",
            "audience_segments": sorted(audiences_seen)[:5],
            "difficulty_levels": sorted(difficulties_seen),
        }

    @staticmethod
    def _compute_growth_risk_score(videos: list[dict]) -> dict:
        if len(videos) < 6:
            return {"score": 0.0, "explanation": "insufficient_data"}

        half = len(videos) // 2
        recent = videos[-half:]
        older = videos[:half]

        recent_avg = statistics.mean([v["views"] for v in recent]) if recent else 0
        older_avg = statistics.mean([v["views"] for v in older]) if older else 0

        if older_avg == 0:
            views_trend = 1.0
        else:
            views_trend = recent_avg / older_avg - 1

        recent_views = [v["views"] for v in recent]
        variance = statistics.stdev(recent_views) / max(statistics.mean(recent_views), 1) if len(recent_views) > 1 else 0

        risk = 0.0
        factors = []

        if views_trend < -0.2:
            risk += 0.4
            factors.append(f"views declining ({views_trend:.0%})")
        elif views_trend < -0.1:
            risk += 0.2
            factors.append(f"slight decline ({views_trend:.0%})")

        if variance > 1.0:
            risk += 0.2
            factors.append("high variance")
        elif variance > 0.5:
            risk += 0.1
            factors.append("moderate variance")

        recent_dates = [v["published_at"] for v in recent if v["published_at"]]
        if len(recent_dates) >= 2:
            gaps = []
            for i in range(1, len(recent_dates)):
                gap = (recent_dates[i] - recent_dates[i-1]).days
                gaps.append(gap)
            avg_gap = statistics.mean(gaps) if gaps else 0
            if avg_gap > 30:
                risk += 0.2
                factors.append(f"infrequent uploads (every {avg_gap:.0f}d)")

        risk = min(risk, 1.0)

        return {
            "score": round(risk, 3),
            "explanation": "; ".join(factors) if factors else "low risk",
            "views_trend": round(views_trend, 3),
            "variance": round(variance, 3),
        }

    @staticmethod
    def _compute_burnout_risk(videos: list[dict]) -> dict:
        if len(videos) < 5:
            return {"score": 0.0, "explanation": "insufficient_data"}

        dates = [v["published_at"] for v in videos if v["published_at"]]
        if len(dates) < 3:
            return {"score": 0.0, "explanation": "insufficient_data"}

        gaps = []
        for i in range(1, len(dates)):
            gap = (dates[i] - dates[i-1]).days
            gaps.append(gap)

        if not gaps:
            return {"score": 0.0, "explanation": "insufficient_data"}

        recent_gaps = gaps[-5:] if len(gaps) >= 5 else gaps
        avg_recent_gap = statistics.mean(recent_gaps)

        old_gaps = gaps[:5] if len(gaps) >= 5 else gaps
        avg_old_gap = statistics.mean(old_gaps) if old_gaps else avg_recent_gap

        if avg_old_gap == 0:
            gap_change = 0
        else:
            gap_change = (avg_recent_gap - avg_old_gap) / avg_old_gap

        risk = 0.0
        factors = []

        if gap_change > 0.5:
            risk += 0.4
            factors.append(f"gaps increasing ({gap_change:.0%})")
        elif gap_change > 0.2:
            risk += 0.2
            factors.append("slight gap increase")

        if avg_recent_gap > 21:
            risk += 0.3
            factors.append(f"infrequent ({avg_recent_gap:.0f}d avg gap)")

        views_trend = []
        for v in videos[-10:] if len(videos) >= 10 else videos:
            views_trend.append(v["views"])
        if len(views_trend) >= 4:
            half_t = len(views_trend) // 2
            recent_t = statistics.mean(views_trend[-half_t:]) if half_t > 0 else 0
            older_t = statistics.mean(views_trend[:half_t]) if half_t > 0 else 0
            if older_t > 0 and recent_t < older_t * 0.5:
                risk += 0.3
                factors.append("views dropping")

        risk = min(risk, 1.0)

        return {
            "score": round(risk, 3),
            "explanation": "; ".join(factors) if factors else "low burnout risk",
            "avg_gap_days": round(avg_recent_gap, 1),
            "gap_trend": round(gap_change, 3),
        }

    @staticmethod
    def _compute_upload_consistency_score(videos: list[dict]) -> dict:
        if len(videos) < 3:
            return {"score": 0.0, "explanation": "insufficient_data"}

        dates = [v["published_at"] for v in videos if v["published_at"]]
        if len(dates) < 2:
            return {"score": 0.0, "explanation": "insufficient_data"}

        days_span = (dates[-1] - dates[0]).days
        if days_span < 7:
            expected = len(dates)
        else:
            expected = days_span / 7.0

        ratio = len(dates) / max(expected, 1)
        score = min(ratio, 1.0)

        gaps = []
        for i in range(1, len(dates)):
            gaps.append((dates[i] - dates[i-1]).days)
        avg_gap = statistics.mean(gaps) if gaps else 0
        gap_std = statistics.stdev(gaps) if len(gaps) > 1 else 0
        consistency_penalty = min(gap_std / 14, 0.3)
        final_score = max(0, score - consistency_penalty)

        return {
            "score": round(final_score, 3),
            "explanation": f"{len(dates)} videos over {days_span}d, avg gap {avg_gap:.1f}d",
            "videos_per_week": round(len(dates) / max(days_span / 7, 1), 2),
            "avg_gap_days": round(avg_gap, 1),
            "gap_consistency": round(1 - min(gap_std / 14, 1), 3),
        }

    @staticmethod
    def _compute_novelty_score(
        videos: list[dict],
        intelligence: list,
    ) -> dict:
        if not intelligence:
            return {"score": 0.0, "explanation": "insufficient_data"}

        topic_dates = defaultdict(list)
        for ti in intelligence:
            topic = (ti.topic or "").strip().lower()
            if topic:
                matching = [v for v in videos if v["id"] == ti.video_id]
                if matching:
                    topic_dates[topic].append(matching[0]["published_at"])

        now = datetime.now(timezone.utc)
        max_freshness = 0
        for topic, dates in topic_dates.items():
            if dates:
                latest = max(d for d in dates if d)
                days_since = (now - latest.replace(tzinfo=timezone.utc)).days
                freshness = max(0, 1 - days_since / 90)
                max_freshness = max(max_freshness, freshness)

        score = 1 - max_freshness

        return {
            "score": round(score, 3),
            "explanation": f"Most recent topic was {int((1-max_freshness)*90)}d ago" if max_freshness > 0 else "no topics",
            "days_since_fresh_topic": int((1 - max_freshness) * 90) if max_freshness > 0 else None,
        }

    @staticmethod
    def _compute_evergreen_score(videos: list[dict]) -> dict:
        if len(videos) < 5:
            return {"score": 0.0, "explanation": "insufficient_data"}

        sorted_videos = sorted(videos, key=lambda x: x["published_at"] or datetime.min)
        old_videos = sorted_videos[:len(sorted_videos)//2]
        recent_videos = sorted_videos[len(sorted_videos)//2:]

        if not old_videos:
            return {"score": 0.0, "explanation": "insufficient_data"}

        now = datetime.now(timezone.utc)
        old_90d = []
        for v in old_videos:
            if v["published_at"]:
                age_days = (now - v["published_at"].replace(tzinfo=timezone.utc)).days
                if age_days >= 90:
                    old_90d.append(v)

        if not old_90d:
            return {"score": 0.0, "explanation": "no_videos_old_enough"}

        old_avg = statistics.mean([v["views"] for v in old_90d]) if old_90d else 0
        recent_avg = statistics.mean([v["views"] for v in recent_videos]) if recent_videos else 1

        ratio = old_avg / max(recent_avg, 1)
        evergreen_score = min(ratio, 1.0)

        views_still_coming = sum(1 for v in old_90d if v["views"] > 0)
        engagement_ratio = views_still_coming / max(len(old_90d), 1)

        return {
            "score": round(evergreen_score * engagement_ratio, 3),
            "explanation": f"Old videos get {ratio:.2f}x recent video views",
            "old_vs_recent_ratio": round(ratio, 2),
            "videos_with_ongoing_views": f"{views_still_coming}/{len(old_90d)}",
        }

    @staticmethod
    def _compute_momentum_score(videos: list[dict]) -> dict:
        if len(videos) < 6:
            return {"score": 0.0, "explanation": "insufficient_data"}

        recent_5 = videos[-5:] if len(videos) >= 5 else videos
        older_5 = videos[:5] if len(videos) >= 5 else videos

        recent_avg = statistics.mean([v["views"] for v in recent_5]) if recent_5 else 0
        older_avg = statistics.mean([v["views"] for v in older_5]) if older_5 else 1

        if older_avg == 0:
            return {"score": 0.5, "explanation": "no_older_reference"}

        momentum = (recent_avg - older_avg) / older_avg

        if len(recent_5) >= 3:
            recent_views_vals = [v["views"] for v in recent_5]
            if len(recent_views_vals) >= 3:
                first_half = statistics.mean(recent_views_vals[:len(recent_views_vals)//2])
                second_half = statistics.mean(recent_views_vals[len(recent_views_vals)//2:])
                short_term = (second_half - first_half) / max(first_half, 1)
            else:
                short_term = 0
        else:
            short_term = 0

        combined = momentum * 0.6 + short_term * 0.4
        score = max(0, min(1, (combined + 1) / 2))

        return {
            "score": round(score, 3),
            "explanation": f"Recent 5 avg {int(recent_avg)} vs older 5 avg {int(older_avg)}",
            "momentum_pct": round(momentum, 3),
            "short_term_trend": round(short_term, 3),
        }

    @staticmethod
    def _compute_virality_probability(videos: list[dict]) -> dict:
        if len(videos) < 5:
            return {"score": 0.0, "explanation": "insufficient_data"}

        views_list = [v["views"] for v in videos if v["views"] > 0]
        if not views_list:
            return {"score": 0.0, "explanation": "no_views_data"}

        avg_v = statistics.mean(views_list)
        median_v = statistics.median(views_list)
        max_v = max(views_list)
        std_v = statistics.stdev(views_list) if len(views_list) > 1 else 0

        if avg_v == 0:
            return {"score": 0.0, "explanation": "no_views"}

        outliers = sum(1 for v in views_list if v > avg_v * 3)
        outlier_ratio = outliers / len(views_list)

        skew = (avg_v - median_v) / max(std_v, 1)

        viral_potential = min(outlier_ratio * 1.5 + max(skew - 1, 0) * 0.3, 1.0)

        return {
            "score": round(viral_potential, 3),
            "explanation": f"{outliers} outliers ({outlier_ratio:.0%}), skew {skew:.2f}",
            "max_vs_avg_ratio": round(max_v / max(avg_v, 1), 2),
            "outlier_count": outliers,
            "skew": round(skew, 2),
        }

    @staticmethod
    def _compute_subscriber_gain_estimate(
        videos: list[dict],
        channels: list,
    ) -> dict:
        total_subscribers = sum(c.subscriber_count or 0 for c in channels)
        total_views = sum(v["views"] for v in videos)

        if total_views == 0:
            return {"score": 0.0, "explanation": "no_view_data"}

        sub_per_view = total_subscribers / max(total_views, 1)
        avg_views_per_video = statistics.mean([v["views"] for v in videos]) if videos else 0
        estimated_sub_gain = int(avg_views_per_video * sub_per_view * 0.3)

        score = min(estimated_sub_gain / 1000, 1.0)

        return {
            "score": round(score, 3),
            "explanation": f"~{estimated_sub_gain} subs per video (est.)",
            "estimated_per_video": max(estimated_sub_gain, 0),
            "sub_per_view_ratio": round(sub_per_view, 6),
        }

    @staticmethod
    def _compute_revenue_potential(videos: list[dict]) -> dict:
        total_views = sum(v["views"] for v in videos)
        if total_views == 0:
            return {"score": 0.0, "explanation": "no_view_data"}

        long_form = [v for v in videos if v["duration"] and v["duration"] >= 480]
        short_form = [v for v in videos if v["duration"] and v["duration"] < 480]

        long_views = sum(v["views"] for v in long_form) if long_form else 0
        total_long_views = long_views

        estimated_cpm = 2.0
        estimated_rpm = 1.0
        estimated_revenue = (total_long_views / 1000) * estimated_rpm

        avg_revenue_per_video = estimated_revenue / max(len(long_form), 1) if long_form else 0
        score = min(estimated_revenue / 1000, 1.0)

        return {
            "score": round(score, 3),
            "explanation": f"Est. ${estimated_revenue:.0f} from {len(long_form)} long-form videos",
            "estimated_revenue": round(estimated_revenue, 0),
            "estimated_cpm": estimated_cpm,
            "estimated_rpm": estimated_rpm,
            "long_form_videos": len(long_form),
        }

    @staticmethod
    def _compute_trend_sustainability(videos: list[dict]) -> dict:
        if len(videos) < 8:
            return {"score": 0.5, "explanation": "insufficient_data"}

        quarters = len(videos) // 4
        quarter_avgs = []
        for i in range(quarters):
            q = videos[i*4:(i+1)*4]
            q_avg = statistics.mean([v["views"] for v in q]) if q else 0
            quarter_avgs.append(q_avg)

        if len(quarter_avgs) < 2:
            return {"score": 0.5, "explanation": "insufficient_quarters"}

        trends = []
        for i in range(1, len(quarter_avgs)):
            if quarter_avgs[i-1] > 0:
                trends.append((quarter_avgs[i] - quarter_avgs[i-1]) / quarter_avgs[i-1])

        if not trends:
            return {"score": 0.5, "explanation": "no_trends"}

        avg_trend = statistics.mean(trends)
        trend_std = statistics.stdev(trends) if len(trends) > 1 else 0

        stability = 1 - min(trend_std, 1)
        direction_score = max(0, min(1, (avg_trend + 0.5) / 1.5))

        score = stability * 0.4 + direction_score * 0.6

        return {
            "score": round(score, 3),
            "explanation": f"Avg quarterly trend: {avg_trend:.1%}, stability: {stability:.0%}",
            "avg_quarterly_trend": round(avg_trend, 3),
            "stability": round(stability, 3),
            "quarter_count": len(quarter_avgs),
        }

    @staticmethod
    def _compute_experiment_opportunity(
        videos: list[dict],
        intelligence: list,
    ) -> dict:
        if len(videos) < 3:
            return {"score": 0.0, "explanation": "insufficient_data"}

        experiment_domains = []

        formats_used = set()
        for ti in intelligence:
            f = (ti.content_format or "").strip().lower()
            if f:
                formats_used.add(f)

        common = {"tutorial", "review", "vlog", "list", "comparison"}
        untried = common - formats_used
        if untried:
            experiment_domains.append(f"Try formats: {', '.join(sorted(untried))}")

        durations = [v["duration"] for v in videos if v["duration"]]
        if durations:
            avg_dur = statistics.mean(durations)
            if avg_dur < 480:
                experiment_domains.append("Test longer-form content")
            elif avg_dur > 1200:
                experiment_domains.append("Test shorter-form content")

        dates = [v["published_at"] for v in videos if v["published_at"]]
        days_seen = set()
        for d in dates:
            days_seen.add(d.strftime("%A"))
        missing_days = {"Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"} - days_seen
        if missing_days:
            experiment_domains.append(f"Test upload day: {', '.join(sorted(missing_days)[:2])}")

        score = min(len(experiment_domains) / 5, 1.0)

        return {
            "score": round(score, 3),
            "explanation": f"{len(experiment_domains)} experiment opportunities identified",
            "experiment_ideas": experiment_domains[:5],
        }

    @staticmethod
    def _compute_topic_saturation(
        videos: list[dict],
        intelligence: list,
    ) -> dict:
        if not intelligence:
            return {"score": 0.0, "explanation": "insufficient_data"}

        topic_videos = defaultdict(list)
        for ti in intelligence:
            topic = (ti.topic or "").strip().lower()
            if topic:
                topic_videos[topic].append(ti.video_id)

        saturated = []
        for topic, vids in topic_videos.items():
            if len(vids) >= 5:
                matching = [v for v in videos if v["id"] in vids]
                if matching:
                    views_list = [v["views"] for v in matching]
                    if len(views_list) >= 3:
                        first_half = statistics.mean(views_list[:len(views_list)//2])
                        second_half = statistics.mean(views_list[len(views_list)//2:])
                        if first_half > 0 and second_half < first_half * 0.7:
                            saturated.append({
                                "topic": topic,
                                "decline": round(1 - second_half / first_half, 3),
                                "video_count": len(vids),
                            })

        score = min(len(saturated) / 5, 1.0)

        return {
            "score": round(score, 3),
            "explanation": f"{len(saturated)} topics showing saturation",
            "saturated_topics": saturated[:5],
        }

    @staticmethod
    def _compute_audience_maturity(
        videos: list[dict],
        channels: list,
    ) -> dict:
        if not channels:
            return {"score": 0.0, "explanation": "no_channel_data"}

        total_subs = sum(c.subscriber_count or 0 for c in channels)
        total_vids = len(videos)

        if total_vids == 0:
            return {"score": 0.0, "explanation": "no_videos"}

        subs_per_video = total_subs / total_vids
        avg_views = statistics.mean([v["views"] for v in videos]) if videos else 0

        view_to_sub_ratio = avg_views / max(total_subs, 1)

        maturity = 0.0
        factors = []

        if total_subs >= 100000:
            maturity += 0.4
            factors.append("100k+ subs")
        elif total_subs >= 10000:
            maturity += 0.3
            factors.append("10k+ subs")
        elif total_subs >= 1000:
            maturity += 0.2
            factors.append("1k+ subs")
        else:
            maturity += 0.1
            factors.append("under 1k subs")

        if subs_per_video >= 100:
            maturity += 0.2
        elif subs_per_video >= 10:
            maturity += 0.1

        if view_to_sub_ratio > 0.1:
            maturity += 0.2
            factors.append("strong engagement")
        elif view_to_sub_ratio > 0.05:
            maturity += 0.1

        if total_vids >= 100:
            maturity += 0.2
            factors.append("100+ videos")
        elif total_vids >= 30:
            maturity += 0.1

        return {
            "score": round(min(maturity, 1.0), 3),
            "explanation": "; ".join(factors) if factors else "early stage",
            "total_subscribers": total_subs,
            "total_videos": total_vids,
            "view_to_sub_ratio": round(view_to_sub_ratio, 4),
        }

    @staticmethod
    def _compute_content_decay_rate(videos: list[dict]) -> dict:
        if len(videos) < 10:
            return {"score": 0.0, "explanation": "insufficient_data"}

        now = datetime.now(timezone.utc)
        decay_data = []

        for v in videos:
            if v["published_at"] and v["views"] > 0:
                age_days = max((now - v["published_at"].replace(tzinfo=timezone.utc)).days, 1)
                views_per_day = v["views"] / age_days
                decay_data.append({
                    "age_days": age_days,
                    "views_per_day": views_per_day,
                    "views": v["views"],
                })

        if len(decay_data) < 5:
            return {"score": 0.0, "explanation": "insufficient_data"}

        decay_data.sort(key=lambda x: x["age_days"])

        young = [d for d in decay_data if d["age_days"] < 30]
        old = [d for d in decay_data if d["age_days"] >= 90]

        if not young or not old:
            return {"score": 0.5, "explanation": "need_older_and_newer_videos"}

        young_avg_vpd = statistics.mean([d["views_per_day"] for d in young])
        old_avg_vpd = statistics.mean([d["views_per_day"] for d in old])

        if young_avg_vpd == 0:
            decay_rate = 0
        else:
            decay_rate = 1 - (old_avg_vpd / young_avg_vpd)

        score = max(0, min(decay_rate, 1.0))

        return {
            "score": round(score, 3),
            "explanation": f"Videos lose {decay_rate:.0%} daily views after 90 days",
            "decay_rate": round(decay_rate, 3),
            "young_vpd": round(young_avg_vpd, 1),
            "old_vpd": round(old_avg_vpd, 1),
        }

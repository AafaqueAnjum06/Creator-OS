import statistics
from collections import defaultdict
from datetime import datetime, timezone, timedelta
from typing import Any

from sqlalchemy.orm import Session

from app.core.logger import logger
from app.models.video import Video
from app.models.video_analytics import VideoAnalytics
from app.models.video_intelligence import VideoIntelligence
from app.models.channel import Channel
from app.repositories.channel_repository import ChannelRepository
from app.repositories.video_repository import VideoRepository
from app.repositories.analytics_repository import AnalyticsRepository
from app.repositories.creator_decision_scores_repository import CreatorDecisionScoresRepository
from app.services.evidence_engine_service import EvidenceEngineService


class PredictionEngineService:

    @staticmethod
    def predict_next_upload(
        db: Session,
        creator_id: int,
    ) -> dict:
        baseline = EvidenceEngineService.get_baseline_metrics(db, creator_id)
        trend = EvidenceEngineService.get_recent_performance_trend(db, creator_id)
        scores_record = CreatorDecisionScoresRepository.get_by_creator_id(db, creator_id)
        scores = scores_record.scores if scores_record else {}

        if baseline.get("total_videos", 0) < 3:
            return {"error": "insufficient_data", "message": "Need at least 3 videos to predict"}

        avg_views = baseline.get("avg_views", 0)
        median_views = baseline.get("median_views", 0)

        trend_factor = 1.0
        if trend.get("trend") == "up":
            trend_factor = 1.0 + abs(trend.get("change_pct", 0)) / 200
        elif trend.get("trend") == "down":
            trend_factor = 1.0 - abs(trend.get("change_pct", 0)) / 200

        momentum = scores.get("momentum", {})
        if isinstance(momentum, dict):
            momentum_score = momentum.get("score", 0.5)
            momentum_factor = 0.8 + momentum_score * 0.4
        else:
            momentum_factor = 1.0

        predicted_views = int(avg_views * trend_factor * momentum_factor)
        lower_bound = int(predicted_views * 0.6)
        upper_bound = int(predicted_views * 1.6)

        like_rate = baseline.get("avg_likes", 0) / max(avg_views, 1)
        predicted_likes = int(predicted_views * like_rate)

        return {
            "prediction_type": "next_upload_performance",
            "predicted_views": predicted_views,
            "confidence_interval": {
                "low": lower_bound,
                "high": upper_bound,
            },
            "predicted_likes": predicted_likes,
            "predicted_ctr": round(like_rate * 100, 2),
            "factors": {
                "baseline_avg_views": avg_views,
                "baseline_median_views": median_views,
                "trend_factor": round(trend_factor, 3),
                "momentum_factor": round(momentum_factor, 3),
                "trend_direction": trend.get("trend", "stable"),
                "recent_trend_pct": trend.get("change_pct", 0),
            },
            "confidence": round(min(0.5 + (trend_factor - 0.8) * 0.5, 0.85), 3),
            "explanation": (
                f"Based on {baseline.get('total_videos', 0)} videos, "
                f"trend is {trend.get('trend', 'stable')} ({trend.get('change_pct', 0):+.1f}%), "
                f"momentum {momentum.get('score', 0.5):.0%}. "
                f"Expected range: {lower_bound:,} to {upper_bound:,} views."
            ),
        }

    @staticmethod
    def predict_next_month(
        db: Session,
        creator_id: int,
    ) -> dict:
        baseline = EvidenceEngineService.get_baseline_metrics(db, creator_id)
        trend = EvidenceEngineService.get_recent_performance_trend(db, creator_id)
        scores_record = CreatorDecisionScoresRepository.get_by_creator_id(db, creator_id)
        scores = scores_record.scores if scores_record else {}
        channels = ChannelRepository.get_all_by_user_id(db, creator_id)

        total_subs = sum(c.subscriber_count or 0 for c in channels)
        total_videos = baseline.get("total_videos", 0)

        if total_videos < 3:
            return {"error": "insufficient_data"}

        consistency = scores.get("upload_consistency", {})
        if isinstance(consistency, dict):
            vids_per_week = consistency.get("videos_per_week", 1.0)
        else:
            vids_per_week = 1.0

        predicted_uploads_per_month = max(1, round(vids_per_week * 4))

        avg_views = baseline.get("avg_views", 0)
        momentum = scores.get("momentum", {})
        momentum_factor = 0.8 + (momentum.get("score", 0.5) if isinstance(momentum, dict) else 0.5) * 0.4

        predicted_total_views = int(avg_views * predicted_uploads_per_month * momentum_factor)

        sub_per_view = 0
        for c in channels:
            total_v = c.view_count or 0
            if total_v > 0:
                sub_per_view = max(sub_per_view, (c.subscriber_count or 0) / total_v)

        predicted_sub_gain = int(predicted_total_views * sub_per_view * 0.5)

        return {
            "prediction_type": "next_month_forecast",
            "predicted_uploads": predicted_uploads_per_month,
            "predicted_total_views": predicted_total_views,
            "predicted_subscriber_gain": max(predicted_sub_gain, 0),
            "predicted_revenue": round(predicted_total_views / 1000 * 1.0, 2),
            "confidence_interval": {
                "views_low": int(predicted_total_views * 0.5),
                "views_high": int(predicted_total_views * 1.8),
                "subs_low": max(int(predicted_sub_gain * 0.3), 0),
                "subs_high": max(int(predicted_sub_gain * 2.0), 0),
            },
            "factors": {
                "current_avg_views": avg_views,
                "uploads_per_week": vids_per_week,
                "momentum_score": momentum.get("score", 0.5) if isinstance(momentum, dict) else 0.5,
                "current_subscribers": total_subs,
            },
            "confidence": round(0.5 + (total_videos / 100) * 0.3, 3),
            "explanation": (
                f"At {vids_per_week:.1f} uploads/week, expect ~{predicted_uploads_per_month} videos. "
                f"With {avg_views:,} avg views and {momentum_factor:.2f}x momentum factor, "
                f"estimated {predicted_total_views:,} total views and "
                f"{max(predicted_sub_gain, 0):,} new subscribers."
            ),
        }

    @staticmethod
    def predict_topic_performance(
        db: Session,
        creator_id: int,
        topic: str,
    ) -> dict:
        intelligences = (
            db.query(VideoIntelligence)
            .filter(
                VideoIntelligence.user_id == creator_id,
                VideoIntelligence.topic.ilike(f"%{topic}%"),
            )
            .all()
        )

        if not intelligences:
            return {"error": "no_topic_data", "message": f"No videos found for topic '{topic}'"}

        video_ids = [ti.video_id for ti in intelligences]
        videos = db.query(Video).filter(Video.id.in_(video_ids)).all()
        video_map = {v.id: v for v in videos}

        views_list = []
        for ti in intelligences:
            analytics = (
                db.query(VideoAnalytics)
                .filter(VideoAnalytics.video_id == ti.video_id)
                .first()
            )
            if analytics and analytics.views:
                views_list.append(analytics.views)

        if not views_list:
            return {"error": "no_analytics"}

        avg_topic_views = statistics.mean(views_list)
        median_topic_views = statistics.median(views_list)
        max_topic_views = max(views_list)

        has_recent = False
        for ti in intelligences:
            v = video_map.get(ti.video_id)
            if v and v.published_at:
                days_ago = (datetime.now(timezone.utc) - v.published_at.replace(tzinfo=timezone.utc)).days
                if days_ago < 60:
                    has_recent = True
                    break

        recency_factor = 1.2 if has_recent else 0.9

        return {
            "prediction_type": "topic_performance",
            "topic": topic,
            "predicted_views": int(avg_topic_views * recency_factor),
            "confidence_interval": {
                "low": int(median_topic_views * 0.7),
                "high": int(max_topic_views * 1.1),
            },
            "historical_data": {
                "avg_views": int(avg_topic_views),
                "median_views": int(median_topic_views),
                "best_views": max_topic_views,
                "video_count": len(views_list),
            },
            "has_recent_content": has_recent,
            "confidence": round(min(0.5 + len(views_list) * 0.05, 0.9), 3),
            "explanation": (
                f"Topic '{topic}' averages {int(avg_topic_views):,} views "
                f"across {len(views_list)} videos. "
                f"{'Recent content exists' if has_recent else 'No recent content'} — "
                f"{'topic is still relevant' if has_recent else 'may need refresh'}."
            ),
        }

    @staticmethod
    def predict_growth_trajectory(
        db: Session,
        creator_id: int,
        months: int = 6,
    ) -> dict:
        channels = ChannelRepository.get_all_by_user_id(db, creator_id)
        total_subs = sum(c.subscriber_count or 0 for c in channels)
        total_views_all = sum(c.view_count or 0 for c in channels)

        videos = (
            db.query(Video)
            .join(Video.channel).filter(Channel.user_id == creator_id)
            .order_by(Video.published_at.asc())
            .all()
        )

        if len(videos) < 5:
            return {"error": "insufficient_data"}

        monthly_views = defaultdict(int)
        monthly_subs = defaultdict(int)

        for v in videos:
            if v.published_at:
                month_key = v.published_at.strftime("%Y-%m")
                analytics = (
                    db.query(VideoAnalytics)
                    .filter(VideoAnalytics.video_id == v.id)
                    .first()
                )
                if analytics:
                    monthly_views[month_key] += analytics.views or 0

        if not monthly_views:
            return {"error": "no_monthly_data"}

        sorted_months = sorted(monthly_views.keys())
        if len(sorted_months) < 2:
            return {"error": "insufficient_monthly_history"}

        monthly_view_list = [monthly_views[m] for m in sorted_months]
        if len(monthly_view_list) >= 4:
            growth_rates = []
            for i in range(1, len(monthly_view_list)):
                prev = monthly_view_list[i-1]
                if prev > 0:
                    growth_rates.append((monthly_view_list[i] - prev) / prev)
            avg_monthly_growth = statistics.mean(growth_rates) if growth_rates else 0
        else:
            avg_monthly_growth = 0

        projections = []
        projected_subs = total_subs
        projected_views = total_views_all

        sub_rate = total_subs / max(total_views_all, 1) if total_views_all > 0 else 0.001

        for m in range(1, months + 1):
            projected_views = int(projected_views * (1 + avg_monthly_growth))
            new_subs = int(projected_views * sub_rate * 0.3)
            projected_subs += new_subs
            projections.append({
                "month": m,
                "projected_total_views": projected_views,
                "projected_subscribers": projected_subs,
                "new_subscribers_this_month": new_subs,
            })

        return {
            "prediction_type": "growth_trajectory",
            "months_projected": months,
            "current_subscribers": total_subs,
            "current_total_views": total_views_all,
            "avg_monthly_views": int(statistics.mean(monthly_view_list)),
            "avg_monthly_growth_rate": round(avg_monthly_growth, 4),
            "projections": projections,
            "confidence": round(min(0.3 + len(sorted_months) * 0.02, 0.7), 3),
            "explanation": (
                f"Based on {len(sorted_months)} months of data, "
                f"monthly growth averages {avg_monthly_growth:.1%}. "
                f"At this rate, projected {projected_subs:,} subscribers in {months} months."
            ),
        }

import statistics
from collections import defaultdict
from datetime import datetime, timezone
from typing import Any

from sqlalchemy.orm import Session

from app.core.logger import logger
from app.models.video import Video
from app.models.video_analytics import VideoAnalytics
from app.models.video_intelligence import VideoIntelligence
from app.repositories.channel_repository import ChannelRepository
from app.repositories.creator_decision_scores_repository import CreatorDecisionScoresRepository
from app.services.intelligence_v2.evidence_engine_v2_service import EvidenceEngineV2Service
from app.services.intelligence_v2.prediction_validation_service import PredictionValidationService

PREDICTION_PLATFORM_VERSION = "2.1"


class PredictionPlatformService:

    @staticmethod
    def predict_next_upload(db: Session, creator_id: int) -> dict:
        baseline = EvidenceEngineV2Service.get_baseline_metrics(db, creator_id)
        trend = EvidenceEngineV2Service.get_recent_performance_trend(db, creator_id)
        scores_record = CreatorDecisionScoresRepository.get_by_creator_id(db, creator_id)
        scores = scores_record.scores if scores_record else {}

        if baseline.get("total_videos", 0) < 3:
            return {"error": "insufficient_data", "message": "Need at least 3 videos to predict"}

        avg_views = baseline.get("avg_views", 0)
        trend_factor = 1.0
        if trend.get("trend") == "up":
            trend_factor = 1.0 + abs(trend.get("change_pct", 0)) / 200
        elif trend.get("trend") == "down":
            trend_factor = 1.0 - abs(trend.get("change_pct", 0)) / 200

        momentum = scores.get("momentum", {})
        momentum_score = momentum.get("score", 0.5) if isinstance(momentum, dict) else 0.5
        momentum_factor = 0.8 + momentum_score * 0.4

        predicted_views = int(avg_views * trend_factor * momentum_factor)
        lower_bound = int(predicted_views * 0.6)
        upper_bound = int(predicted_views * 1.6)

        like_rate = baseline.get("avg_likes", 0) / max(avg_views, 1)
        predicted_likes = int(predicted_views * like_rate)

        factors = {
            "baseline_avg_views": avg_views,
            "trend_factor": round(trend_factor, 3),
            "momentum_factor": round(momentum_factor, 3),
            "trend_direction": trend.get("trend", "stable"),
            "recent_trend_pct": trend.get("change_pct", 0),
        }

        confidence = round(min(0.5 + (trend_factor - 0.8) * 0.5, 0.85), 3)

        result = {
            "prediction_type": "next_upload_performance",
            "predicted_views": predicted_views,
            "confidence_interval": {"low": lower_bound, "high": upper_bound},
            "predicted_likes": predicted_likes,
            "predicted_ctr": round(like_rate * 100, 2),
            "factors": factors,
            "confidence": confidence,
            "explanation": f"Based on {baseline.get('total_videos', 0)} videos, trend is {trend.get('trend', 'stable')}",
            "prediction_version": PREDICTION_PLATFORM_VERSION,
            "forecast_method": "baseline_trend_momentum_multiplicative",
        }

        PredictionValidationService.store_prediction(
            db=db,
            creator_id=creator_id,
            prediction_type=result["prediction_type"],
            predicted_value=float(predicted_views),
            confidence=confidence,
            forecast_method=result["forecast_method"],
            confidence_interval_low=float(lower_bound),
            confidence_interval_high=float(upper_bound),
            factors=factors,
        )

        return result

    @staticmethod
    def predict_next_month(db: Session, creator_id: int) -> dict:
        baseline = EvidenceEngineV2Service.get_baseline_metrics(db, creator_id)
        trend = EvidenceEngineV2Service.get_recent_performance_trend(db, creator_id)
        scores_record = CreatorDecisionScoresRepository.get_by_creator_id(db, creator_id)
        scores = scores_record.scores if scores_record else {}
        channels = ChannelRepository.get_all_by_user_id(db, creator_id)

        total_subs = sum(c.subscriber_count or 0 for c in channels)
        total_videos = baseline.get("total_videos", 0)
        if total_videos < 3: return {"error": "insufficient_data"}

        consistency = scores.get("upload_consistency", {})
        vids_per_week = consistency.get("videos_per_week", 1.0) if isinstance(consistency, dict) else 1.0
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

        result = {
            "prediction_type": "next_month_forecast",
            "predicted_uploads": predicted_uploads_per_month,
            "predicted_total_views": predicted_total_views,
            "predicted_subscriber_gain": max(predicted_sub_gain, 0),
            "predicted_revenue": round(predicted_total_views / 1000 * 1.0, 2),
            "confidence_interval": {"views_low": int(predicted_total_views * 0.5), "views_high": int(predicted_total_views * 1.8), "subs_low": max(int(predicted_sub_gain * 0.3), 0), "subs_high": max(int(predicted_sub_gain * 2.0), 0)},
            "factors": {"current_avg_views": avg_views, "uploads_per_week": vids_per_week, "momentum_score": momentum.get("score", 0.5) if isinstance(momentum, dict) else 0.5, "current_subscribers": total_subs},
            "confidence": round(0.5 + (total_videos / 100) * 0.3, 3),
            "explanation": f"At {vids_per_week:.1f} uploads/week, expect ~{predicted_uploads_per_month} videos",
            "prediction_version": PREDICTION_PLATFORM_VERSION,
            "forecast_method": "weekly_extrapolation_with_momentum",
        }

        PredictionValidationService.store_prediction(
            db=db,
            creator_id=creator_id,
            prediction_type=result["prediction_type"],
            predicted_value=float(predicted_total_views),
            confidence=result["confidence"],
            forecast_method=result["forecast_method"],
            confidence_interval_low=float(result["confidence_interval"]["views_low"]),
            confidence_interval_high=float(result["confidence_interval"]["views_high"]),
            factors=result["factors"],
        )

        return result

    @staticmethod
    def predict_topic_performance(db: Session, creator_id: int, topic: str) -> dict:
        intelligences = db.query(VideoIntelligence).filter(VideoIntelligence.user_id == creator_id, VideoIntelligence.topic.ilike(f"%{topic}%")).all()
        if not intelligences: return {"error": "no_topic_data", "message": f"No videos found for topic '{topic}'"}
        video_ids = [ti.video_id for ti in intelligences]
        views_list = []
        for vid in video_ids:
            a = db.query(VideoAnalytics).filter(VideoAnalytics.video_id == vid).first()
            if a and a.views: views_list.append(a.views)
        if not views_list: return {"error": "no_analytics"}
        avg_topic_views = statistics.mean(views_list)
        median_topic_views = statistics.median(views_list)
        max_topic_views = max(views_list)
        has_recent = False
        for ti in intelligences:
            v = db.query(Video).filter(Video.id == ti.video_id).first()
            if v and v.published_at:
                days_ago = (datetime.now(timezone.utc) - v.published_at.replace(tzinfo=timezone.utc)).days
                if days_ago < 60: has_recent = True; break
        recency_factor = 1.2 if has_recent else 0.9
        predicted_views = int(avg_topic_views * recency_factor)
        confidence = round(min(0.5 + len(views_list) * 0.05, 0.9), 3)

        result = {"prediction_type": "topic_performance", "topic": topic, "predicted_views": predicted_views, "confidence_interval": {"low": int(median_topic_views * 0.7), "high": int(max_topic_views * 1.1)}, "historical_data": {"avg_views": int(avg_topic_views), "median_views": int(median_topic_views), "best_views": max_topic_views, "video_count": len(views_list)}, "has_recent_content": has_recent, "confidence": confidence, "explanation": f"Topic '{topic}' averages {int(avg_topic_views):,} views across {len(views_list)} videos", "prediction_version": PREDICTION_PLATFORM_VERSION, "forecast_method": "historical_topic_average_with_recency"}

        PredictionValidationService.store_prediction(
            db=db,
            creator_id=creator_id,
            prediction_type=result["prediction_type"],
            predicted_value=float(predicted_views),
            confidence=confidence,
            forecast_method=result["forecast_method"],
            confidence_interval_low=float(result["confidence_interval"]["low"]),
            confidence_interval_high=float(result["confidence_interval"]["high"]),
            factors={"topic": topic, "video_count": len(views_list), "has_recent_content": has_recent},
        )

        return result

    @staticmethod
    def predict_growth_trajectory(db: Session, creator_id: int, months: int = 6) -> dict:
        channels = ChannelRepository.get_all_by_user_id(db, creator_id)
        total_subs = sum(c.subscriber_count or 0 for c in channels)
        videos = db.query(Video).filter(Video.channel_id.in_([c.id for c in channels])).order_by(Video.published_at.asc()).all() if channels else []
        if len(videos) < 5: return {"error": "insufficient_data"}
        monthly_views = defaultdict(int)
        for v in videos:
            if v.published_at:
                month_key = v.published_at.strftime("%Y-%m")
                a = db.query(VideoAnalytics).filter(VideoAnalytics.video_id == v.id).first()
                if a: monthly_views[month_key] += a.views or 0
        if not monthly_views: return {"error": "no_monthly_data"}
        sorted_months = sorted(monthly_views.keys())
        if len(sorted_months) < 2: return {"error": "insufficient_monthly_history"}
        monthly_view_list = [monthly_views[m] for m in sorted_months]
        growth_rates = []
        if len(monthly_view_list) >= 4:
            for i in range(1, len(monthly_view_list)):
                prev = monthly_view_list[i-1]
                if prev > 0: growth_rates.append((monthly_view_list[i] - prev) / prev)
        avg_monthly_growth = statistics.mean(growth_rates) if growth_rates else 0
        projections = []
        projected_subs = total_subs
        total_view_sum = sum(monthly_views.values())
        projected_views = total_view_sum
        sub_rate = total_subs / max(total_view_sum, 1) if total_view_sum > 0 else 0.001
        for m in range(1, months + 1):
            projected_views = int(projected_views * (1 + avg_monthly_growth))
            new_subs = int(projected_views * sub_rate * 0.3)
            projected_subs += new_subs
            projections.append({"month": m, "projected_total_views": projected_views, "projected_subscribers": projected_subs, "new_subscribers_this_month": new_subs})

        confidence = round(min(0.3 + len(sorted_months) * 0.02, 0.7), 3)

        result = {"prediction_type": "growth_trajectory", "months_projected": months, "current_subscribers": total_subs, "avg_monthly_growth_rate": round(avg_monthly_growth, 4), "projections": projections, "confidence": confidence, "explanation": f"Based on {len(sorted_months)} months of data, monthly growth averages {avg_monthly_growth:.1%}", "prediction_version": PREDICTION_PLATFORM_VERSION, "forecast_method": "historical_compounding"}

        PredictionValidationService.store_prediction(
            db=db,
            creator_id=creator_id,
            prediction_type=result["prediction_type"],
            predicted_value=float(projections[-1]["projected_total_views"] if projections else 0),
            confidence=confidence,
            forecast_method=result["forecast_method"],
            factors={"months_projected": months, "current_subscribers": total_subs, "avg_monthly_growth_rate": round(avg_monthly_growth, 4)},
        )

        return result

    @staticmethod
    def validate_prediction(db: Session, creator_id: int, prediction_type: str, actual_outcome: float) -> dict:
        unvalidated = PredictionValidationService.get_unvalidated_predictions(db, creator_id, prediction_type)
        if not unvalidated:
            return {"validated": False, "message": "No unvalidated predictions found"}
        target = unvalidated[-1]
        return PredictionValidationService.validate_prediction(db, creator_id, target["id"], actual_outcome)

    @staticmethod
    def get_prediction_accuracy(db: Session, creator_id: int) -> dict:
        return PredictionValidationService.get_accuracy_stats(db, creator_id)

    @staticmethod
    def calibrate_confidence(db: Session, creator_id: int) -> dict:
        return PredictionValidationService.compute_calibration(db, creator_id)

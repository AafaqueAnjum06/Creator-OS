import statistics
from collections import defaultdict
from datetime import datetime, timezone, timedelta
from typing import Any

from sqlalchemy.orm import Session

from app.core.logger import logger
from app.models.video import Video
from app.models.video_analytics import VideoAnalytics
from app.models.video_analytics_snapshot import VideoAnalyticsSnapshot
from app.models.channel import Channel
from app.repositories.creator_decision_scores_repository import CreatorDecisionScoresRepository
from app.repositories.channel_repository import ChannelRepository
from app.services.evidence_engine_service import EvidenceEngineService
from app.services.decision_engine_service import DecisionEngineService
from app.services.prediction_engine_service import PredictionEngineService
from app.services.analytics_time_service import AnalyticsTimeService


class PredictionVisualizationService:

    @staticmethod
    def get_combined_forecast(
        db: Session,
        creator_id: int,
        days: int = 90,
    ) -> dict:
        channels = ChannelRepository.get_all_by_user_id(db, creator_id)
        if not channels:
            return {"error": "no_channel", "message": "No channel connected"}

        daily = AnalyticsTimeService.get_daily_series(db, creator_id, days=days)
        weekly = AnalyticsTimeService.get_weekly_series(db, creator_id, weeks=12)

        next_upload = PredictionEngineService.predict_next_upload(db, creator_id)
        next_month = PredictionEngineService.predict_next_month(db, creator_id)
        trajectory = PredictionEngineService.predict_growth_trajectory(db, creator_id)

        historical = PredictionVisualizationService._build_historical_series(daily, weekly)
        forecast = PredictionVisualizationService._build_forecast_points(next_upload, next_month, trajectory, historical)

        scores_record = CreatorDecisionScoresRepository.get_by_creator_id(db, creator_id)
        scores = scores_record.scores if scores_record else {}

        return {
            "historical": historical,
            "forecast": forecast,
            "trajectory": PredictionVisualizationService._build_trajectory_points(trajectory),
            "velocity": PredictionVisualizationService._compute_velocity(historical),
            "momentum": scores.get("momentum", {}).get("score", 0.5) if isinstance(scores.get("momentum"), dict) else 0.5,
            "growth_rate": trajectory.get("avg_monthly_growth_rate", 0) if isinstance(trajectory, dict) else 0,
            "confidence": next_month.get("confidence", 0.5) if isinstance(next_month, dict) else 0.5,
            "total_videos": len([p for p in daily.get("points", []) if p.get("views", 0) > 0]) if isinstance(daily, dict) else 0,
        }

    @staticmethod
    def _build_historical_series(daily: dict, weekly: dict) -> list[dict]:
        points = []
        daily_points = daily.get("points", []) if isinstance(daily, dict) else []
        weekly_points = weekly.get("points", []) if isinstance(weekly, dict) else []

        for dp in daily_points:
            points.append({
                "date": dp.get("date", ""),
                "views": dp.get("views", 0),
                "likes": dp.get("likes", 0),
                "comments": dp.get("comments", 0),
                "type": "daily",
                "period": "historical",
            })

        return points

    @staticmethod
    def _build_forecast_points(
        next_upload: Any,
        next_month: Any,
        trajectory: Any,
        historical: list[dict],
    ) -> list[dict]:
        forecast = []

        if isinstance(next_upload, dict) and "error" not in next_upload:
            forecast.append({
                "date": "Next Upload",
                "views": next_upload.get("predicted_views", 0),
                "views_low": next_upload.get("confidence_interval", {}).get("low", 0),
                "views_high": next_upload.get("confidence_interval", {}).get("high", 0),
                "likes": next_upload.get("predicted_likes", 0),
                "type": "prediction_single",
                "period": "forecast",
                "confidence": next_upload.get("confidence", 0.5),
                "label": "Next Video",
            })

        if isinstance(next_month, dict) and "error" not in next_month:
            month_pred = next_month
            forecast.append({
                "date": "Next 30 Days",
                "views": month_pred.get("predicted_total_views", 0),
                "views_low": month_pred.get("confidence_interval", {}).get("views_low", 0),
                "views_high": month_pred.get("confidence_interval", {}).get("views_high", 0),
                "subscribers": month_pred.get("predicted_subscriber_gain", 0),
                "subs_low": month_pred.get("confidence_interval", {}).get("subs_low", 0),
                "subs_high": month_pred.get("confidence_interval", {}).get("subs_high", 0),
                "type": "prediction_month",
                "period": "forecast",
                "confidence": month_pred.get("confidence", 0.5),
                "label": "Next Month",
            })

        if isinstance(trajectory, dict) and "error" not in trajectory:
            projs = trajectory.get("projections", [])
            for i, proj in enumerate(projs):
                months_from_now = i + 1
                forecast.append({
                    "date": f"+{months_from_now}m",
                    "views": proj.get("projected_total_views", 0),
                    "subscribers": proj.get("projected_subscribers", 0),
                    "new_subscribers": proj.get("new_subscribers_this_month", 0),
                    "type": "trajectory",
                    "period": "forecast",
                    "interval": months_from_now,
                    "confidence": max(0.3, trajectory.get("confidence", 0.5) - months_from_now * 0.05),
                    "label": f"Month {months_from_now}",
                })

        return forecast

    @staticmethod
    def _build_trajectory_points(trajectory: Any) -> list[dict]:
        if not isinstance(trajectory, dict) or "error" in trajectory:
            return []

        points = [{
            "date": "Now",
            "subscribers": trajectory.get("current_subscribers", 0),
            "views": trajectory.get("current_total_views", 0),
            "type": "current",
        }]

        for proj in trajectory.get("projections", []):
            points.append({
                "date": f"M{proj.get('month', 0)}",
                "subscribers": proj.get("projected_subscribers", 0),
                "views": proj.get("projected_total_views", 0),
                "new_subs": proj.get("new_subscribers_this_month", 0),
                "type": "projected",
            })

        return points

    @staticmethod
    def _compute_velocity(historical: list[dict]) -> dict:
        recent_points = [p for p in historical if p.get("type") == "daily"][-30:]
        if len(recent_points) < 7:
            return {"daily_avg": 0, "weekly_avg": 0, "trend": "insufficient_data"}

        recent_views = [p.get("views", 0) for p in recent_points]
        daily_avg = statistics.mean(recent_views) if recent_views else 0

        half = len(recent_points) // 2
        first_half = statistics.mean([p.get("views", 0) for p in recent_points[:half]]) if half > 0 else 0
        second_half = statistics.mean([p.get("views", 0) for p in recent_points[half:]]) if half > 0 else 0

        if first_half > 0:
            trend_pct = (second_half - first_half) / first_half
        else:
            trend_pct = 0

        return {
            "daily_avg": round(daily_avg, 1),
            "weekly_avg": round(daily_avg * 7, 1),
            "trend_pct": round(trend_pct, 3),
            "trend": "up" if trend_pct > 0.1 else "down" if trend_pct < -0.1 else "stable",
            "samples": len(recent_points),
        }

    @staticmethod
    def simulate_scenario(
        db: Session,
        creator_id: int,
        scenario_type: str,
        params: dict | None = None,
    ) -> dict:
        baseline = EvidenceEngineService.get_baseline_metrics(db, creator_id)
        scores_record = CreatorDecisionScoresRepository.get_by_creator_id(db, creator_id)
        scores = scores_record.scores if scores_record else {}
        channels = ChannelRepository.get_all_by_user_id(db, creator_id)

        if not baseline or baseline.get("total_videos", 0) < 3:
            return {"error": "insufficient_data", "message": "Need at least 3 videos for simulation"}

        avg_views = baseline.get("avg_views", 0)
        total_subs = sum(c.subscriber_count or 0 for c in channels)
        total_views = sum(c.view_count or 0 for c in channels)

        result = {"scenario": scenario_type, "params": params or {}, "impacts": {}, "tradeoffs": []}

        if scenario_type == "increase_frequency":
            current_vpw = params.get("current_vpw", 1.0)
            target_vpw = params.get("target_vpw", 2.0)
            increase_pct = (target_vpw - current_vpw) / max(current_vpw, 0.1)

            momentum = scores.get("momentum", {})
            momentum_score = momentum.get("score", 0.5) if isinstance(momentum, dict) else 0.5
            momentum_multiplier = 1.0 + momentum_score * 0.3

            views_impact = int(avg_views * target_vpw * 4 * momentum_multiplier)
            subs_impact = int(views_impact * (total_subs / max(total_views, 1)) * 0.5)
            current_views = int(avg_views * current_vpw * 4)

            result["impacts"] = {
                "projected_monthly_views": views_impact,
                "current_monthly_views": current_views,
                "additional_views": views_impact - current_views,
                "projected_subscriber_gain": max(subs_impact, 0),
                "confidence": round(0.5 + momentum_score * 0.3, 3),
            }
            result["tradeoffs"] = [
                "Requires 2x content production effort",
                "May reduce video quality if rushed",
                "Higher burnout risk at sustained pace",
            ]
            result["recommendation"] = (
                "Increase gradually over 4 weeks to maintain quality"
                if increase_pct > 1.0 else
                "This is a sustainable increase"
            )

        elif scenario_type == "improve_ctr":
            improvement_pct = params.get("improvement_pct", 10) / 100.0
            views_boost = int(avg_views * (1 + improvement_pct))
            additional_views_per_video = views_boost - avg_views

            result["impacts"] = {
                "current_avg_views": avg_views,
                "projected_avg_views": views_boost,
                "additional_views_per_video": max(additional_views_per_video, 0),
                "projected_monthly_views": int(views_boost * params.get("uploads_per_month", 4)),
                "confidence": round(0.4 + improvement_pct, 3),
            }
            result["tradeoffs"] = [
                "Requires A/B testing thumbnails",
                "Results vary by topic and audience",
                "May take 2-4 weeks to see full effect",
            ]

        elif scenario_type == "improve_retention":
            improvement_pct = params.get("improvement_pct", 15) / 100.0
            retention_boost = 1 + improvement_pct * 0.5
            views_boost = int(avg_views * retention_boost)

            result["impacts"] = {
                "current_avg_views": avg_views,
                "projected_avg_views": views_boost,
                "retention_improvement": f"+{improvement_pct * 100:.0f}%",
                "projected_monthly_views": int(views_boost * params.get("uploads_per_month", 4)),
                "confidence": round(0.35 + improvement_pct * 0.5, 3),
            }
            result["tradeoffs"] = [
                "May require longer editing time",
                "Shorter videos may have naturally higher retention",
                "Balance retention improvements with content depth",
            ]

        elif scenario_type == "change_upload_day":
            best_day = scores.get("publishing_time", {}).get("best_day") if isinstance(scores.get("publishing_time"), dict) else None
            day_perf = scores.get("publishing_time", {}).get("day_performance", {}) if isinstance(scores.get("publishing_time"), dict) else {}

            if best_day and day_perf:
                overall_avg = avg_views
                best_avg = max(day_perf.values()) if day_perf else avg_views
                uplift = best_avg / max(overall_avg, 1)

                result["impacts"] = {
                    "best_day": best_day,
                    "current_avg_views": avg_views,
                    "projected_avg_views": int(avg_views * uplift),
                    "uplift_pct": round((uplift - 1) * 100, 1),
                    "confidence": round(min(0.5 + len(day_perf) * 0.05, 0.8), 3),
                }
                result["tradeoffs"] = [
                    "Requires shifting production schedule",
                    "May compete with other creators on best day",
                ]

        elif scenario_type == "switch_topic":
            current_topic = params.get("current_topic", "")
            new_topic = params.get("new_topic", "")
            topic_opp = scores.get("topic_opportunity", {})
            top_opps = topic_opp.get("top_opportunities", []) if isinstance(topic_opp, dict) else []

            matching = [o for o in top_opps if o.get("topic", "").lower() == new_topic.lower()]
            if matching:
                uplift = matching[0].get("vs_average", 1.0)
                result["impacts"] = {
                    "new_topic": new_topic,
                    "current_topic_avg_views": int(avg_views * 0.9),
                    "projected_avg_views": int(avg_views * uplift),
                    "uplift_pct": round((uplift - 1) * 100, 1),
                    "evidence_count": matching[0].get("video_count", 0),
                    "confidence": round(min(0.4 + matching[0].get("video_count", 0) * 0.05, 0.85), 3),
                }
                result["tradeoffs"] = [
                    "Topic may not align with audience expectations",
                    "May take 2-3 videos to optimize for new topic",
                    "Risk of alienating existing subscribers",
                ]
            else:
                result["impacts"] = {"note": f"Insufficient data on topic '{new_topic}'"}
                result["tradeoffs"] = ["No historical data for this topic"]

        elif scenario_type == "add_shorts":
            existing_shorts = params.get("existing_shorts", 0)
            target_shorts_per_week = params.get("shorts_per_week", 3)
            estimated_shorts_views = max(1000, int(avg_views * 0.3))

            monthly_shorts = target_shorts_per_week * 4
            monthly_shorts_views = monthly_shorts * estimated_shorts_views
            sub_conversion_rate = 0.02
            monthly_sub_gain = int(monthly_shorts_views * sub_conversion_rate)

            result["impacts"] = {
                "current_shorts_per_week": existing_shorts,
                "target_shorts_per_week": target_shorts_per_week,
                "estimated_monthly_shorts_views": monthly_shorts_views,
                "estimated_monthly_sub_gain": monthly_sub_gain,
                "confidence": round(0.3 + min(existing_shorts * 0.05, 0.4), 3),
            }
            result["tradeoffs"] = [
                "Shorts have lower RPM than long-form",
                "May distract from long-form content production",
                "Subscribers from Shorts may not watch long-form",
            ]

        elif scenario_type == "improve_consistency":
            current_gap = params.get("current_gap_days", 14)
            target_gap = params.get("target_gap_days", 7)
            gap_improvement = (current_gap - target_gap) / max(current_gap, 1)

            consistency_factor = 1.0 + gap_improvement * 0.3
            projected_views = int(avg_views * consistency_factor)

            result["impacts"] = {
                "current_gap_days": current_gap,
                "target_gap_days": target_gap,
                "current_avg_views": avg_views,
                "projected_avg_views": projected_views,
                "uplift_pct": round((consistency_factor - 1) * 100, 1),
                "confidence": round(0.4 + gap_improvement * 0.3, 3),
            }
            result["tradeoffs"] = [
                "Requires rigorous content scheduling",
                "May need batch recording sessions",
            ]

        return result

    @staticmethod
    def get_intelligence_timeline(
        db: Session,
        creator_id: int,
        days: int = 90,
    ) -> list[dict]:
        events = []

        videos = (
            db.query(Video)
            .join(Video.channel).filter(Channel.user_id == creator_id)
            .order_by(Video.published_at.desc())
            .limit(20)
            .all()
        )

        for v in videos:
            if v.published_at:
                analytics = (
                    db.query(VideoAnalytics)
                    .filter(VideoAnalytics.video_id == v.id)
                    .first()
                )
                events.append({
                    "date": v.published_at.isoformat() if v.published_at else None,
                    "type": "upload",
                    "title": v.title or "Untitled",
                    "description": f"Published new video",
                    "metrics": {
                        "views": analytics.views if analytics else 0,
                        "likes": analytics.likes if analytics else 0,
                    },
                    "impact": "content_added",
                })

        scores_record = CreatorDecisionScoresRepository.get_by_creator_id(db, creator_id)
        if scores_record and scores_record.scores:
            scores = scores_record.scores
            score_events = PredictionVisualizationService._detect_score_events(scores)
            events.extend(score_events)

        baseline = EvidenceEngineService.get_baseline_metrics(db, creator_id)
        trend = EvidenceEngineService.get_recent_performance_trend(db, creator_id)
        if trend.get("trend") in ("up", "down") and trend.get("change_pct", 0) and abs(trend.get("change_pct", 0)) > 10:
            events.append({
                "date": datetime.now(timezone.utc).isoformat(),
                "type": "trend_change",
                "title": f"View trend shifted {trend['trend']}",
                "description": f"Recent {trend.get('samples', 10)} videos show {trend.get('change_pct', 0):+.1f}% change vs older content",
                "metrics": {
                    "recent_avg": trend.get("recent_avg", 0),
                    "older_avg": trend.get("older_avg", 0),
                    "change_pct": trend.get("change_pct", 0),
                },
                "impact": "performance_shift",
            })

        cutoff = datetime.now(timezone.utc) - timedelta(days=days)
        events = [e for e in events if e.get("date") and e["date"] >= cutoff.isoformat()] if any(e.get("date") for e in events) else events

        events.sort(key=lambda x: x.get("date", ""), reverse=True)

        return events

    @staticmethod
    def _detect_score_events(scores: dict) -> list[dict]:
        events = []

        momentum = scores.get("momentum", {})
        if isinstance(momentum, dict) and momentum.get("score", 0.5) > 0.6:
            events.append({
                "date": datetime.now(timezone.utc).isoformat(),
                "type": "opportunity",
                "title": "Momentum accelerating",
                "description": f"Momentum score {momentum['score']:.0%}. Recent content outperforming historical average.",
                "metrics": {"score": momentum.get("score"), "trend": momentum.get("momentum_pct")},
                "impact": "growth_opportunity",
            })

        growth_risk = scores.get("growth_risk", {})
        if isinstance(growth_risk, dict) and growth_risk.get("score", 0) > 0.4:
            events.append({
                "date": datetime.now(timezone.utc).isoformat(),
                "type": "risk",
                "title": "Growth risk detected",
                "description": growth_risk.get("explanation", "Risk factors identified"),
                "metrics": {"risk_score": growth_risk.get("score")},
                "impact": "risk_warning",
            })

        decay = scores.get("content_decay_rate", {})
        if isinstance(decay, dict) and decay.get("score", 0) > 0.4:
            events.append({
                "date": datetime.now(timezone.utc).isoformat(),
                "type": "warning",
                "title": "Content decay above threshold",
                "description": decay.get("explanation", "Content is losing daily views faster than average"),
                "metrics": {"decay_rate": decay.get("score")},
                "impact": "content_warning",
            })

        topic_sat = scores.get("topic_saturation", {})
        if isinstance(topic_sat, dict) and topic_sat.get("score", 0) > 0.3:
            sat_topics = topic_sat.get("saturated_topics", [])
            if sat_topics:
                events.append({
                    "date": datetime.now(timezone.utc).isoformat(),
                    "type": "warning",
                    "title": f"Topic fatigue: {sat_topics[0]['topic']}",
                    "description": f"Repeated coverage of same topic shown declining performance",
                    "metrics": {"topic": sat_topics[0]["topic"], "decline": sat_topics[0]["decline"]},
                    "impact": "content_warning",
                })

        return events

    @staticmethod
    def get_growth_velocity(
        db: Session,
        creator_id: int,
        days: int = 30,
    ) -> dict:
        daily = AnalyticsTimeService.get_daily_series(db, creator_id, days=days)
        points = daily.get("points", []) if isinstance(daily, dict) else []

        if len(points) < 7:
            return {"velocity": 0, "trend": "insufficient_data", "daily_average": 0}

        views = [p.get("views", 0) for p in points]

        half = len(points) // 2
        first_half_avg = statistics.mean(views[:half]) if half > 0 and views[:half] else 0
        second_half_avg = statistics.mean(views[half:]) if half > 0 and views[half:] else 0

        velocity = second_half_avg - first_half_avg
        if first_half_avg > 0:
            velocity_pct = velocity / first_half_avg
        else:
            velocity_pct = 0

        return {
            "velocity": round(velocity, 1),
            "velocity_pct": round(velocity_pct, 3),
            "trend": "up" if velocity > 0 else "down" if velocity < 0 else "stable",
            "daily_average": round(statistics.mean(views), 1),
            "first_half_avg": round(first_half_avg, 1),
            "second_half_avg": round(second_half_avg, 1),
            "samples": len(points),
            "period_days": days,
        }

    @staticmethod
    def get_decision_score_history(
        db: Session,
        creator_id: int,
    ) -> list[dict]:
        scores_record = CreatorDecisionScoresRepository.get_by_creator_id(db, creator_id)
        if not scores_record or not scores_record.scores:
            return []

        scores = scores_record.scores
        result = []
        for key, value in scores.items():
            if isinstance(value, dict) and "score" in value:
                result.append({
                    "name": key.replace("_", " ").title(),
                    "key": key,
                    "score": round(value["score"], 3),
                    "explanation": value.get("explanation", ""),
                })
            elif isinstance(value, (int, float)):
                result.append({
                    "name": key.replace("_", " ").title(),
                    "key": key,
                    "score": round(value, 3),
                    "explanation": "",
                })

        result.sort(key=lambda x: x["score"], reverse=True)
        return result

    @staticmethod
    def get_topic_performance_trends(
        db: Session,
        creator_id: int,
    ) -> list[dict]:
        scores_record = CreatorDecisionScoresRepository.get_by_creator_id(db, creator_id)
        if not scores_record:
            return []

        scores = scores_record.scores or {}
        topic_opp = scores.get("topic_opportunity", {})
        if not isinstance(topic_opp, dict):
            return []

        tops = topic_opp.get("top_opportunities", [])
        if not tops:
            return []

        return [
            {
                "topic": t.get("topic", ""),
                "score": t.get("score", 0),
                "avg_views": t.get("avg_views", 0),
                "vs_average": t.get("vs_average", 1.0),
                "video_count": t.get("video_count", 0),
            }
            for t in tops[:8]
        ]

from app.services.growth_service import GrowthService
from sqlalchemy.orm import Session


class GrowthIntelligenceService:

    @staticmethod
    def analyze_growth(
        db: Session,
        user_id: int,
        days: int = 30,
        channel_id: int | None = None,
    ) -> dict:
        growth_data = GrowthService.get_growth(db, user_id, days=days, channel_id=channel_id)

        views_growth = growth_data.get("views_growth", 0.0)
        likes_growth = growth_data.get("likes_growth", 0.0)
        comments_growth = growth_data.get("comments_growth", 0.0)
        uploads_growth = growth_data.get("uploads_growth", 0.0)
        trend = growth_data.get("trend_direction", "stable")
        has_comparison = growth_data.get("has_comparison", False)

        growth_status, confidence = GrowthIntelligenceService._classify_growth(
            views_growth, uploads_growth, trend, has_comparison,
        )

        explanation = GrowthIntelligenceService._build_explanation(
            growth_status, views_growth, uploads_growth, trend, has_comparison,
        )

        result = dict(growth_data)
        result["growth_status"] = growth_status
        result["growth_explanation"] = explanation
        result["confidence"] = confidence

        return result

    @staticmethod
    def _classify_growth(
        views_growth: float,
        uploads_growth: float,
        trend: str,
        has_comparison: bool,
    ) -> tuple[str, float]:
        if not has_comparison:
            return "insufficient_data", 0.2

        if views_growth > 15 and uploads_growth > -10 and trend == "up":
            return "accelerating", 0.85
        if views_growth > 10 and trend == "up":
            return "accelerating", 0.7

        if views_growth > 2 and trend in ("up", "stable") and uploads_growth > -20:
            return "growing", 0.6

        if views_growth < -10 and trend == "down":
            return "declining", 0.8
        if views_growth < -2 and trend in ("down", "stable"):
            return "declining", 0.6

        return "stable", 0.7

    @staticmethod
    def _build_explanation(
        growth_status: str,
        views_growth: float,
        uploads_growth: float,
        trend: str,
        has_comparison: bool,
    ) -> str:
        if not has_comparison:
            return "Not enough historical data to analyze growth trends. Keep syncing to build a comparison baseline."

        if growth_status == "accelerating":
            parts = ["Your channel is accelerating"]
            if views_growth > 20:
                parts.append(f"with {views_growth:+.1f}% views growth")
            else:
                parts.append("with strong upward momentum")
            if uploads_growth > 0:
                parts.append("and consistent uploads")
            return ", ".join(parts) + "."

        if growth_status == "declining":
            parts = ["Your channel is declining"]
            if views_growth < -20:
                parts.append(f"with {views_growth:+.1f}% views drop")
            else:
                parts.append("in the current period")
            parts.append("Consider increasing upload frequency or optimizing content")
            return ", ".join(parts) + "."

        if growth_status == "growing":
            parts = ["Your channel is showing moderate growth"]
            if views_growth > 0:
                parts.append(f"with {views_growth:+.1f}% more views")
            return ", ".join(parts) + "."

        return "Your growth metrics are stable with no significant changes in the current period."

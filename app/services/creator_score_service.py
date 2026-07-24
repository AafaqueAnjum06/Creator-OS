from datetime import datetime, timezone, timedelta
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.repositories.creator_score_repository import CreatorScoreRepository
from app.repositories.video_repository import VideoRepository
from app.repositories.analytics_repository import AnalyticsRepository
from app.repositories.creator_features_repository import CreatorFeaturesRepository
from app.repositories.channel_repository import ChannelRepository
from app.services.growth_service import GrowthService
from app.core.logger import logger


def _calculate_performance(db: Session, user_id: int) -> float:
    channels = ChannelRepository.get_all_by_user_id(db, user_id)
    total_views = 0
    total_likes = 0
    total_comments = 0
    video_count = 0
    for c in channels:
        videos = VideoRepository.get_by_channel_id(db, c.id)
        for v in videos:
            a = AnalyticsRepository.get_by_video_id(db, v.id)
            if a:
                total_views += a.views or 0
                total_likes += a.likes or 0
                total_comments += a.comments or 0
                video_count += 1
    if video_count == 0 or total_views == 0:
        return 0.0
    avg_views = total_views / video_count
    like_rate = (total_likes / total_views) * 100
    comment_rate = (total_comments / total_views) * 100

    views_score = min(100.0, (avg_views / 1000) * 10)
    like_score = min(100.0, like_rate * 10)
    comment_score = min(100.0, comment_rate * 20)
    return round((views_score * 0.4) + (like_score * 0.3) + (comment_score * 0.3), 1)


def _calculate_growth(db: Session, user_id: int, channels: list) -> float:
    growth_data = GrowthService.get_growth(db, user_id, days=30)
    views_growth = growth_data.get("views_growth", 0)
    trend = growth_data.get("trend_direction", "stable")
    has_comparison = growth_data.get("has_comparison", False)

    total_subscribers = sum(
        c.subscriber_count or 0 for c in channels
    )
    total_views = sum(
        c.view_count or 0 for c in channels
    )

    if not channels:
        return 0.0

    meaningful_history = (
        has_comparison
        or total_subscribers > 100
        or total_views > 50000
    )
    if not meaningful_history:
        return 0.0

    score = 0.0
    if total_subscribers > 100:
        score += 10.0
    if total_views > 50000:
        score += 10.0

    if has_comparison:
        if views_growth > 20:
            score += 20.0
        elif views_growth > 5:
            score += 10.0
        elif views_growth < -10:
            score -= 10.0

    if trend == "up":
        score += 10.0
    elif trend == "down":
        score -= 5.0

    return round(min(100.0, max(0.0, score)), 1)


def _calculate_engagement(db: Session, user_id: int) -> float:
    channels = ChannelRepository.get_all_by_user_id(db, user_id)
    total_views = 0
    total_likes = 0
    total_comments = 0
    for c in channels:
        videos = VideoRepository.get_by_channel_id(db, c.id)
        for v in videos:
            a = AnalyticsRepository.get_by_video_id(db, v.id)
            if a:
                total_views += a.views or 0
                total_likes += a.likes or 0
                total_comments += a.comments or 0
    if total_views == 0:
        return 0.0
    like_rate = (total_likes / total_views) * 100
    comment_rate = (total_comments / total_views) * 100
    score = (like_rate * 5) + (comment_rate * 15)
    return round(min(100.0, max(0.0, score)), 1)


def _calculate_consistency(video_count: int, days_since_first: float) -> float:
    if days_since_first <= 0:
        return 0.0
    expected = days_since_first / 7.0
    ratio = video_count / max(expected, 1)
    if ratio >= 1.0:
        score = 100.0
    elif ratio >= 0.5:
        score = 60.0 + (ratio - 0.5) * 80
    else:
        score = ratio * 120
    return round(min(100.0, max(0.0, score)), 1)


def _calculate_content_intelligence(features) -> float:
    if not features:
        return 0.0
    score = 30.0
    if features.niche:
        score += 15.0
    if features.content_style:
        score += 10.0
    if features.best_topics and len(features.best_topics) > 0:
        score += 15.0
    if features.worst_topics and len(features.worst_topics) > 0:
        score += 10.0
    if features.best_upload_days and len(features.best_upload_days) > 0:
        score += 10.0
    if features.best_upload_time:
        score += 10.0
    return round(min(100.0, max(0.0, score)), 1)


SCORE_CATEGORIES = [
    (90, "Elite"),
    (75, "Strong"),
    (60, "Developing"),
    (40, "Weak"),
    (0, "Critical"),
]


def get_category(score: float) -> str:
    for threshold, label in SCORE_CATEGORIES:
        if score >= threshold:
            return label
    return "Critical"


def get_improvement_suggestions(scores: dict) -> list[str]:
    suggestions = []
    if scores.get("performance_score", 100) < 60:
        suggestions.append("Improve video performance by creating higher-quality content that attracts more views and engagement.")
    if scores.get("growth_score", 100) < 60:
        suggestions.append("Accelerate channel growth by publishing consistently and optimizing for discovery.")
    if scores.get("engagement_score", 100) < 60:
        suggestions.append("Encourage more likes and comments with clear calls-to-action in your videos.")
    if scores.get("consistency_score", 100) < 60:
        suggestions.append("Upload on a regular schedule to improve your consistency score.")
    if scores.get("content_intelligence_score", 100) < 60:
        suggestions.append("Focus on specific topics and refine your content strategy to strengthen your niche.")
    return suggestions


class CreatorScoreService:
    @staticmethod
    def calculate_and_save(db: Session, user_id: int) -> dict:
        channels = ChannelRepository.get_all_by_user_id(db, user_id)
        videos = []
        for c in channels:
            videos.extend(VideoRepository.get_by_channel_id(db, c.id))
        features = CreatorFeaturesRepository.get_by_user_id(db, user_id)

        performance_score = _calculate_performance(db, user_id)
        growth_score = _calculate_growth(db, user_id, channels)
        engagement_score = _calculate_engagement(db, user_id)
        consistency_score = _calculate_consistency(
            len(videos),
            _get_days_since_first_video(videos),
        )
        content_intelligence_score = _calculate_content_intelligence(features)

        overall = round(
            (performance_score * 0.30)
            + (growth_score * 0.25)
            + (engagement_score * 0.20)
            + (consistency_score * 0.15)
            + (content_intelligence_score * 0.10),
            1,
        )

        scores_dict = {
            "performance_score": performance_score,
            "growth_score": growth_score,
            "engagement_score": engagement_score,
            "consistency_score": consistency_score,
            "content_intelligence_score": content_intelligence_score,
        }

        CreatorScoreRepository.upsert(
            db=db,
            user_id=user_id,
            score=overall,
            consistency_score=consistency_score,
            growth_score=growth_score,
            engagement_score=engagement_score,
            performance_score=performance_score,
            content_intelligence_score=content_intelligence_score,
        )
        db.flush()

        logger.info(
            "Creator score calculated for user_id=%d: score=%f",
            user_id, overall,
        )

        return {
            "score": overall,
            "performance_score": performance_score,
            "growth_score": growth_score,
            "engagement_score": engagement_score,
            "consistency_score": consistency_score,
            "content_intelligence_score": content_intelligence_score,
            "category": get_category(overall),
            "improvement_suggestions": get_improvement_suggestions(scores_dict),
        }

    @staticmethod
    def get_score(db: Session, user_id: int) -> dict | None:
        cs = CreatorScoreRepository.get_by_user_id(db, user_id)
        if not cs:
            return None
        scores_dict = {
            "performance_score": cs.performance_score,
            "growth_score": cs.growth_score,
            "engagement_score": cs.engagement_score,
            "consistency_score": cs.consistency_score,
            "content_intelligence_score": cs.content_intelligence_score,
        }
        return {
            "score": cs.score,
            "performance_score": cs.performance_score,
            "growth_score": cs.growth_score,
            "engagement_score": cs.engagement_score,
            "consistency_score": cs.consistency_score,
            "content_intelligence_score": cs.content_intelligence_score,
            "category": get_category(cs.score),
            "created_at": cs.created_at,
            "improvement_suggestions": get_improvement_suggestions(scores_dict),
        }


def _get_days_since_first_video(videos) -> float:
    if not videos:
        return 0.0
    first = min(v.published_at for v in videos if v.published_at)
    if not first:
        return 0.0
    delta = datetime.now(timezone.utc) - first.replace(tzinfo=timezone.utc)
    return delta.days

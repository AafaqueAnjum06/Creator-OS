from sqlalchemy.orm import Session

from app.repositories.creator_score_repository import CreatorScoreRepository
from app.repositories.video_repository import VideoRepository
from app.repositories.analytics_repository import AnalyticsRepository
from app.repositories.creator_features_repository import CreatorFeaturesRepository
from app.repositories.channel_repository import ChannelRepository
from app.services.audit_log_service import AuditLogService
from app.core.logger import logger


def _calculate_consistency(video_count: int, days_since_first: float) -> float:
    if days_since_first <= 0:
        return 0.0
    expected = days_since_first / 7.0
    score = min(100.0, (video_count / max(expected, 1)) * 25)
    return round(min(100.0, max(0.0, score)), 1)


def _calculate_topic_score(features) -> float:
    if not features:
        return 0.0
    score = 50.0
    if features.best_topics and len(features.best_topics) > 0:
        score += 10.0
    if features.worst_topics and len(features.worst_topics) > 0:
        score += 10.0
    if features.niche:
        score += 10.0
    if features.content_style:
        score += 10.0
    if features.best_upload_days and len(features.best_upload_days) > 0:
        score += 10.0
    return round(min(100.0, max(0.0, score)), 1)


def _calculate_growth(channel) -> float:
    if not channel:
        return 0.0
    score = 50.0
    if channel.subscriber_count and channel.subscriber_count > 0:
        score += 10.0
    if channel.view_count and channel.view_count > 10000:
        score += 10.0
    if channel.video_count and channel.video_count >= 10:
        score += 10.0
    if channel.view_count and channel.subscriber_count and channel.subscriber_count > 0:
        views_per_sub = channel.view_count / channel.subscriber_count
        if views_per_sub > 50:
            score += 20.0
        elif views_per_sub > 10:
            score += 10.0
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
    if scores.get("consistency_score", 100) < 60:
        suggestions.append("Upload more consistently to improve your consistency score.")
    if scores.get("topic_score", 100) < 60:
        suggestions.append("Focus on specific topics to build a stronger niche identity.")
    if scores.get("growth_score", 100) < 60:
        suggestions.append("Create more content to accelerate channel growth.")
    if scores.get("engagement_score", 100) < 60:
        suggestions.append("Encourage more likes and comments to boost engagement.")
    return suggestions


class CreatorScoreService:
    @staticmethod
    def calculate_and_save(db: Session, user_id: int) -> dict:
        channels = ChannelRepository.get_all_by_user_id(db, user_id)
        videos = []
        for c in channels:
            videos.extend(VideoRepository.get_by_channel_id(db, c.id))
        channel = channels[0] if channels else None
        features = CreatorFeaturesRepository.get_by_user_id(db, user_id)

        consistency_score = _calculate_consistency(
            len(videos),
            _get_days_since_first_video(videos),
        )
        topic_score = _calculate_topic_score(features)
        growth_score = _calculate_growth(channel)
        engagement_score = _calculate_engagement(db, user_id)

        overall = round(
            (consistency_score * 0.25)
            + (topic_score * 0.25)
            + (growth_score * 0.25)
            + (engagement_score * 0.25),
            1,
        )

        CreatorScoreRepository.upsert(
            db=db,
            user_id=user_id,
            score=overall,
            consistency_score=consistency_score,
            topic_score=topic_score,
            growth_score=growth_score,
            engagement_score=engagement_score,
        )
        db.flush()

        AuditLogService.log(
            db=db,
            action=AuditLogService.ACTIONS["CREATOR_SCORE_CALCULATED"],
            user_id=user_id,
            resource_type="creator_score",
            metadata={
                "score": overall,
                "consistency_score": consistency_score,
                "topic_score": topic_score,
                "growth_score": growth_score,
                "engagement_score": engagement_score,
            },
        )

        logger.info(
            "Creator score calculated for user_id=%d: score=%f",
            user_id, overall,
        )

        return {
            "score": overall,
            "consistency_score": consistency_score,
            "topic_score": topic_score,
            "growth_score": growth_score,
            "engagement_score": engagement_score,
            "category": get_category(overall),
            "improvement_suggestions": get_improvement_suggestions({
                "consistency_score": consistency_score,
                "topic_score": topic_score,
                "growth_score": growth_score,
                "engagement_score": engagement_score,
            }),
        }

    @staticmethod
    def get_score(db: Session, user_id: int) -> dict | None:
        cs = CreatorScoreRepository.get_by_user_id(db, user_id)
        if not cs:
            return None
        return {
            "score": cs.score,
            "consistency_score": cs.consistency_score,
            "topic_score": cs.topic_score,
            "growth_score": cs.growth_score,
            "engagement_score": cs.engagement_score,
            "category": get_category(cs.score),
            "created_at": cs.created_at,
            "improvement_suggestions": get_improvement_suggestions({
                "consistency_score": cs.consistency_score,
                "topic_score": cs.topic_score,
                "growth_score": cs.growth_score,
                "engagement_score": cs.engagement_score,
            }),
        }


def _get_days_since_first_video(videos) -> float:
    if not videos:
        return 0.0
    from datetime import datetime, timezone
    first = min(v.published_at for v in videos if v.published_at)
    if not first:
        return 0.0
    delta = datetime.now(timezone.utc) - first.replace(tzinfo=timezone.utc)
    return delta.days

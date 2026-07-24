import statistics
from collections import defaultdict, Counter
from datetime import datetime, timezone, timedelta
from typing import Any

from sqlalchemy.orm import Session

from app.core.logger import logger
from app.models.video import Video
from app.models.video_analytics import VideoAnalytics
from app.models.video_intelligence import VideoIntelligence
from app.models.video_transcript_intelligence import VideoTranscriptIntelligence
from app.repositories.video_repository import VideoRepository
from app.repositories.analytics_repository import AnalyticsRepository
from app.repositories.video_intelligence_repository import VideoIntelligenceRepository
from app.repositories.video_transcript_intelligence_repository import VideoTranscriptIntelligenceRepository

FEATURE_EXTRACTION_VERSION = "2.0"

FEATURE_CATEGORIES = frozenset({
    "topic", "audience", "upload", "content_structure", "hook",
    "title", "thumbnail", "retention", "ctr", "engagement",
    "narrative", "educational_depth", "entertainment_ratio",
    "complexity", "authority", "novelty", "virality",
    "series", "publishing_rhythm", "trend_adoption",
    "evergreen", "revenue", "growth", "risk",
})


class FeatureExtractionEngineV2:

    @staticmethod
    def extract_all(db: Session, creator_id: int) -> dict:
        channels = FeatureExtractionEngineV2._get_channels(db, creator_id)
        if not channels:
            return {"features": {}, "version": FEATURE_EXTRACTION_VERSION, "error": "no_channels"}

        channel_ids = [c.id for c in channels]
        videos = FeatureExtractionEngineV2._get_videos_with_analytics(db, channel_ids)
        intelligence = VideoIntelligenceRepository.get_by_user_id(db, creator_id, limit=500)
        transcript = VideoTranscriptIntelligenceRepository.get_by_user_id(db, creator_id, limit=500)
        features = {}

        features.update(FeatureExtractionEngineV2._extract_topic_features(videos, intelligence))
        features.update(FeatureExtractionEngineV2._extract_audience_features(videos, intelligence))
        features.update(FeatureExtractionEngineV2._extract_upload_features(videos))
        features.update(FeatureExtractionEngineV2._extract_content_structure_features(videos, intelligence, transcript))
        features.update(FeatureExtractionEngineV2._extract_hook_features(videos, intelligence, transcript))
        features.update(FeatureExtractionEngineV2._extract_title_features(videos))
        features.update(FeatureExtractionEngineV2._extract_thumbnail_features(videos, intelligence))
        features.update(FeatureExtractionEngineV2._extract_retention_signals(videos))
        features.update(FeatureExtractionEngineV2._extract_ctr_signals(videos))
        features.update(FeatureExtractionEngineV2._extract_engagement_patterns(videos))
        features.update(FeatureExtractionEngineV2._extract_narrative_features(videos, transcript))
        features.update(FeatureExtractionEngineV2._extract_educational_depth(videos, intelligence, transcript))
        features.update(FeatureExtractionEngineV2._extract_entertainment_ratio(videos, intelligence, transcript))
        features.update(FeatureExtractionEngineV2._extract_complexity_features(videos, intelligence, transcript))
        features.update(FeatureExtractionEngineV2._extract_authority_features(videos, intelligence))
        features.update(FeatureExtractionEngineV2._extract_novelty_features(videos, intelligence))
        features.update(FeatureExtractionEngineV2._extract_virality_indicators(videos))
        features.update(FeatureExtractionEngineV2._extract_series_features(videos, intelligence))
        features.update(FeatureExtractionEngineV2._extract_publishing_rhythm(videos))
        features.update(FeatureExtractionEngineV2._extract_trend_adoption(videos))
        features.update(FeatureExtractionEngineV2._extract_evergreen_score(videos))
        features.update(FeatureExtractionEngineV2._extract_revenue_indicators(videos))
        features.update(FeatureExtractionEngineV2._extract_growth_indicators(videos, channels))
        features.update(FeatureExtractionEngineV2._extract_risk_indicators(videos))

        enriched = {}
        for key, value in features.items():
            enriched[key] = {
                "value": value,
                "confidence": FeatureExtractionEngineV2._compute_feature_confidence(key, value, videos),
                "source": "deterministic",
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "version": FEATURE_EXTRACTION_VERSION,
            }

        logger.info("FeatureExtractionV2: extracted %d features for creator_id=%d", len(enriched), creator_id)
        return {"features": enriched, "version": FEATURE_EXTRACTION_VERSION}

    @staticmethod
    def _compute_feature_confidence(key: str, value: Any, videos: list) -> float:
        if value is None:
            return 0.0
        if isinstance(value, (int, float)):
            if len(videos) < 3:
                return 0.3
            if len(videos) < 10:
                return 0.6
            if len(videos) < 30:
                return 0.8
            return min(0.95, 0.8 + len(videos) * 0.001)
        return 0.7

    @staticmethod
    def _get_channels(db: Session, creator_id: int):
        from app.models.channel import Channel
        return db.query(Channel).filter(Channel.user_id == creator_id).all()

    @staticmethod
    def _get_videos_with_analytics(db: Session, channel_ids: list[int]) -> list[dict]:
        videos = db.query(Video).filter(Video.channel_id.in_(channel_ids)).order_by(Video.published_at.asc()).all()
        if not videos:
            return []
        video_ids = [v.id for v in videos]
        analytics_rows = db.query(VideoAnalytics).filter(VideoAnalytics.video_id.in_(video_ids)).all()
        analytics_map = {a.video_id: a for a in analytics_rows}
        result = []
        for v in videos:
            a = analytics_map.get(v.id)
            result.append({
                "id": v.id,
                "title": v.title or "",
                "description": v.description or "",
                "published_at": v.published_at,
                "duration": v.duration or 0,
                "views": a.views if a else 0,
                "likes": a.likes if a else 0,
                "comments": a.comments if a else 0,
            })
        return result

    @staticmethod
    def _extract_topic_features(videos: list[dict], intelligence: list) -> dict:
        f = {}
        topic_perf = defaultdict(list)
        for ti in intelligence:
            t = (ti.topic or "").lower().strip()
            if t:
                matching = [v for v in videos if v["id"] == ti.video_id]
                if matching:
                    topic_perf[t].append(matching[0]["views"])

        f["topic_count"] = len(topic_perf)
        if topic_perf:
            topic_means = {t: statistics.mean(vs) for t, vs in topic_perf.items() if vs}
            if topic_means:
                f["best_topic"] = max(topic_means, key=topic_means.get)
                f["best_topic_views"] = int(max(topic_means.values()))
                f["topic_diversity"] = min(len(topic_perf) / 20, 1.0)

        format_counts = Counter(ti.content_format for ti in intelligence if ti.content_format)
        f["format_diversity"] = min(len(format_counts) / 7, 1.0) if format_counts else 0
        f["dominant_format"] = format_counts.most_common(1)[0][0] if format_counts else "unknown"
        return f

    @staticmethod
    def _extract_audience_features(videos: list[dict], intelligence: list) -> dict:
        f = {}
        difficulty_seen = set()
        audience_seen = set()
        for ti in intelligence:
            if ti.difficulty_level:
                difficulty_seen.add(ti.difficulty_level)
            if ti.target_audience:
                audience_seen.add(ti.target_audience[:50])
        f["audience_segment_count"] = len(audience_seen)
        f["difficulty_level_count"] = len(difficulty_seen)
        f["audience_diversity"] = min((len(audience_seen) + len(difficulty_seen)) / 10, 1.0)
        if videos:
            total_views = sum(v["views"] for v in videos)
            total_likes = sum(v["likes"] for v in videos)
            f["like_rate"] = round(total_likes / max(total_views, 1), 4)
        return f

    @staticmethod
    def _extract_upload_features(videos: list[dict]) -> dict:
        f = {}
        f["total_videos"] = len(videos)
        if not videos:
            return f
        dates = [v["published_at"] for v in videos if v["published_at"]]
        if len(dates) >= 2:
            span_days = (dates[-1] - dates[0]).days
            f["upload_span_days"] = span_days
            f["videos_per_week"] = round(len(dates) / max(span_days / 7, 1), 2)
            gaps = [(dates[i] - dates[i-1]).days for i in range(1, len(dates))]
            f["avg_gap_days"] = round(statistics.mean(gaps), 1)
            f["gap_std_days"] = round(statistics.stdev(gaps), 1) if len(gaps) > 1 else 0
            f["gap_cv"] = round(f["gap_std_days"] / max(f["avg_gap_days"], 0.1), 2)
        return f

    @staticmethod
    def _extract_content_structure_features(videos: list[dict], intelligence: list, transcript: list) -> dict:
        f = {}
        durations = [v["duration"] for v in videos if v["duration"] > 0]
        if durations:
            f["avg_duration_sec"] = round(statistics.mean(durations), 0)
            f["median_duration_sec"] = round(statistics.median(durations), 0)
            f["duration_cv"] = round(statistics.stdev(durations) / max(statistics.mean(durations), 1), 2) if len(durations) > 1 else 0
            f["short_form_ratio"] = round(sum(1 for d in durations if d < 60) / len(durations), 3)
            f["long_form_ratio"] = round(sum(1 for d in durations if d >= 480) / len(durations), 3)
        structure_lengths = []
        for ti in intelligence:
            if ti.structure_pattern:
                structure_lengths.append(len(ti.structure_pattern))
        if structure_lengths:
            f["avg_structure_sections"] = round(statistics.mean(structure_lengths), 1)
        cta_present = sum(1 for t in transcript if t.cta_analysis and t.cta_analysis.get("present"))
        if transcript:
            f["cta_presence_ratio"] = round(cta_present / len(transcript), 3)
        return f

    @staticmethod
    def _extract_hook_features(videos: list[dict], intelligence: list, transcript: list) -> dict:
        f = {}
        hook_counts = Counter()
        for ti in intelligence:
            if ti.hook_type:
                hook_counts[ti.hook_type] += 1
        f["hook_diversity"] = min(len(hook_counts) / 7, 1.0) if hook_counts else 0
        f["dominant_hook"] = hook_counts.most_common(1)[0][0] if hook_counts else "unknown"

        transcript_hooks = []
        for t in transcript:
            if t.hook_analysis:
                strength = t.hook_analysis.get("strength", 0)
                transcript_hooks.append(strength)
        if transcript_hooks:
            f["avg_hook_strength"] = round(statistics.mean(transcript_hooks), 3)
            f["max_hook_strength"] = round(max(transcript_hooks), 3)
        return f

    @staticmethod
    def _extract_title_features(videos: list[dict]) -> dict:
        f = {}
        titles = [v["title"] for v in videos if v["title"]]
        if not titles:
            return f
        f["avg_title_length"] = round(statistics.mean(len(t) for t in titles), 0)
        question_titles = sum(1 for t in titles if "?" in t)
        f["question_title_ratio"] = round(question_titles / len(titles), 3)
        number_titles = sum(1 for t in titles if any(c.isdigit() for c in t))
        f["numbered_title_ratio"] = round(number_titles / len(titles), 3)
        uppercase_titles = sum(1 for t in titles if t.isupper() or sum(1 for c in t if c.isupper()) > len(t) * 0.5)
        f["uppercase_title_ratio"] = round(uppercase_titles / len(titles), 3) if titles else 0
        return f

    @staticmethod
    def _extract_thumbnail_features(videos: list[dict], intelligence: list) -> dict:
        f = {}
        emotional_triggers = Counter()
        for ti in intelligence:
            if ti.emotional_trigger:
                emotional_triggers[ti.emotional_trigger] += 1
        f["dominant_emotional_trigger"] = emotional_triggers.most_common(1)[0][0] if emotional_triggers else "unknown"
        f["emotional_trigger_diversity"] = min(len(emotional_triggers) / 5, 1.0) if emotional_triggers else 0
        return f

    @staticmethod
    def _extract_retention_signals(videos: list[dict]) -> dict:
        f = {}
        if len(videos) < 3:
            return f
        views_list = [v["views"] for v in videos if v["views"] > 0]
        if views_list:
            f["median_views"] = int(statistics.median(views_list))
            f["avg_views"] = int(statistics.mean(views_list))
            f["views_cv"] = round(statistics.stdev(views_list) / max(statistics.mean(views_list), 1), 2) if len(views_list) > 1 else 0
        return f

    @staticmethod
    def _extract_ctr_signals(videos: list[dict]) -> dict:
        f = {}
        ctr_values = []
        for v in videos:
            if v["views"] > 0:
                ctr = v["likes"] / v["views"]
                ctr_values.append(ctr)
        if ctr_values:
            f["avg_ctr"] = round(statistics.mean(ctr_values), 4)
            f["median_ctr"] = round(statistics.median(ctr_values), 4)
            f["ctr_cv"] = round(statistics.stdev(ctr_values) / max(statistics.mean(ctr_values), 0.001), 2) if len(ctr_values) > 1 else 0
        return f

    @staticmethod
    def _extract_engagement_patterns(videos: list[dict]) -> dict:
        f = {}
        like_rates = []
        comment_rates = []
        for v in videos:
            if v["views"] > 0:
                like_rates.append(v["likes"] / v["views"])
                comment_rates.append(v["comments"] / v["views"])
        if like_rates:
            f["avg_like_rate"] = round(statistics.mean(like_rates), 4)
            f["median_like_rate"] = round(statistics.median(like_rates), 4)
        if comment_rates:
            f["avg_comment_rate"] = round(statistics.mean(comment_rates), 4)
            f["median_comment_rate"] = round(statistics.median(comment_rates), 4)
        return f

    @staticmethod
    def _extract_narrative_features(videos: list[dict], transcript: list) -> dict:
        f = {}
        if transcript:
            teaching_styles = Counter(t.teaching_style for t in transcript if t.teaching_style)
            f["dominant_teaching_style"] = teaching_styles.most_common(1)[0][0] if teaching_styles else "unknown"
            f["teaching_style_diversity"] = min(len(teaching_styles) / 5, 1.0)
        return f

    @staticmethod
    def _extract_educational_depth(videos: list[dict], intelligence: list, transcript: list) -> dict:
        f = {}
        difficulty_counts = Counter()
        for ti in intelligence:
            if ti.difficulty_level:
                difficulty_counts[ti.difficulty_level] += 1
        if difficulty_counts:
            total = sum(difficulty_counts.values())
            f["beginner_ratio"] = round(difficulty_counts.get("beginner", 0) / max(total, 1), 3)
            f["intermediate_ratio"] = round(difficulty_counts.get("intermediate", 0) / max(total, 1), 3)
            f["advanced_ratio"] = round(difficulty_counts.get("advanced", 0) / max(total, 1), 3)

        concept_counts = [len(t.key_concepts) for t in transcript if t.key_concepts]
        if concept_counts:
            f["avg_key_concepts_per_video"] = round(statistics.mean(concept_counts), 1)
        return f

    @staticmethod
    def _extract_entertainment_ratio(videos: list[dict], intelligence: list, transcript: list) -> dict:
        f = {}
        style_counts = Counter()
        for ti in intelligence:
            if ti.style:
                style_counts[ti.style] += 1
        if style_counts:
            total = sum(style_counts.values())
            f["entertaining_ratio"] = round(style_counts.get("entertaining", 0) / max(total, 1), 3)
            f["educational_ratio"] = round(style_counts.get("educational", 0) / max(total, 1), 3)
            f["inspirational_ratio"] = round(style_counts.get("inspirational", 0) / max(total, 1), 3)
        return f

    @staticmethod
    def _extract_complexity_features(videos: list[dict], intelligence: list, transcript: list) -> dict:
        f = {}
        complexity_counts = Counter()
        for t in transcript:
            if t.complexity_level:
                complexity_counts[t.complexity_level] += 1
        if complexity_counts:
            total = sum(complexity_counts.values())
            f["simple_complexity_ratio"] = round(complexity_counts.get("beginner", 0) / max(total, 1), 3)
            f["complex_complexity_ratio"] = round((complexity_counts.get("intermediate", 0) + complexity_counts.get("advanced", 0)) / max(total, 1), 3)
        return f

    @staticmethod
    def _extract_authority_features(videos: list[dict], intelligence: list) -> dict:
        f = {}
        word_views = defaultdict(lambda: {"views": 0, "count": 0})
        for ti in intelligence:
            topic = (ti.topic or "").lower().strip()
            if topic:
                matching = [v for v in videos if v["id"] == ti.video_id]
                if matching:
                    word_views[topic]["views"] += matching[0]["views"]
                    word_views[topic]["count"] += 1
        repeated = {k: v for k, v in word_views.items() if v["count"] >= 3}
        f["authority_topics"] = len(repeated)
        if repeated:
            avg_auth_views = statistics.mean(v["views"] for v in repeated.values())
            all_views = [v["views"] for v in videos if v["views"] > 0]
            overall_avg = statistics.mean(all_views) if all_views else 1
            f["authority_premium"] = round(avg_auth_views / max(overall_avg, 1), 3)
        return f

    @staticmethod
    def _extract_novelty_features(videos: list[dict], intelligence: list) -> dict:
        f = {}
        topics_last_90d = set()
        now = datetime.now(timezone.utc)
        for ti in intelligence:
            matching = [v for v in videos if v["id"] == ti.video_id and v["published_at"]]
            if matching:
                age = (now - matching[0]["published_at"].replace(tzinfo=timezone.utc)).days
                if age <= 90 and ti.topic:
                    topics_last_90d.add(ti.topic.lower().strip())
        f["topics_last_90d"] = len(topics_last_90d)
        return f

    @staticmethod
    def _extract_virality_indicators(videos: list[dict]) -> dict:
        f = {}
        views_list = [v["views"] for v in videos if v["views"] > 0]
        if len(views_list) >= 5:
            avg_v = statistics.mean(views_list)
            median_v = statistics.median(views_list)
            max_v = max(views_list)
            std_v = statistics.stdev(views_list) if len(views_list) > 1 else 0
            f["skew"] = round((avg_v - median_v) / max(std_v, 1), 2)
            f["max_vs_avg_ratio"] = round(max_v / max(avg_v, 1), 2)
            f["outlier_ratio"] = round(sum(1 for v in views_list if v > avg_v * 3) / len(views_list), 3)
        return f

    @staticmethod
    def _extract_series_features(videos: list[dict], intelligence: list) -> dict:
        f = {}
        topic_counts = Counter()
        for ti in intelligence:
            t = (ti.topic or "").lower().strip()
            if t:
                topic_counts[t] += 1
        repeat_topics = {t: c for t, c in topic_counts.items() if c >= 2}
        f["series_ready_topics"] = len(repeat_topics)
        f["max_series_depth"] = max(repeat_topics.values()) if repeat_topics else 0
        return f

    @staticmethod
    def _extract_publishing_rhythm(videos: list[dict]) -> dict:
        f = {}
        dates = [v["published_at"] for v in videos if v["published_at"]]
        if len(dates) >= 3:
            day_counts = Counter(d.strftime("%A") for d in dates)
            f["best_upload_day"] = day_counts.most_common(1)[0][0]
            f["upload_day_consistency"] = round(day_counts.most_common(1)[0][1] / len(dates), 3)

            month_counts = Counter(d.strftime("%Y-%m") for d in dates)
            f["months_with_uploads"] = len(month_counts)
            if month_counts:
                monthly_counts = list(month_counts.values())
                f["avg_uploads_per_month"] = round(statistics.mean(monthly_counts), 1)
        return f

    @staticmethod
    def _extract_trend_adoption(videos: list[dict]) -> dict:
        f = {}
        titles = [v["title"] for v in videos if v["title"]]
        if titles:
            trend_keywords = {"2025", "2026", "new", "trending", "viral", "latest", "updated", "complete", "ultimate", "best"}
            trend_count = sum(1 for t in titles if any(kw in t.lower() for kw in trend_keywords))
            f["trend_adoption_ratio"] = round(trend_count / len(titles), 3)
        return f

    @staticmethod
    def _extract_evergreen_score(videos: list[dict]) -> dict:
        f = {}
        if len(videos) < 5:
            return f
        now = datetime.now(timezone.utc)
        old_videos = [v for v in videos if v["published_at"] and (now - v["published_at"].replace(tzinfo=timezone.utc)).days >= 90]
        new_videos = [v for v in videos if v["published_at"] and (now - v["published_at"].replace(tzinfo=timezone.utc)).days < 30]
        if old_videos and new_videos:
            old_avg = statistics.mean(v["views"] for v in old_videos) if old_videos else 0
            new_avg = statistics.mean(v["views"] for v in new_videos) if new_videos else 1
            f["evergreen_ratio"] = round(old_avg / max(new_avg, 1), 3)
        return f

    @staticmethod
    def _extract_revenue_indicators(videos: list[dict]) -> dict:
        f = {}
        long_form = [v for v in videos if v["duration"] >= 480]
        f["monetizable_video_count"] = len(long_form)
        if long_form:
            f["total_monetizable_views"] = sum(v["views"] for v in long_form)
            f["estimated_revenue"] = round(f["total_monetizable_views"] / 1000 * 1.0, 0)
        return f

    @staticmethod
    def _extract_growth_indicators(videos: list[dict], channels: list) -> dict:
        f = {}
        if not videos or not channels:
            return f
        total_subs = sum(c.subscriber_count or 0 for c in channels)
        total_views_all = sum(v["views"] for v in videos)
        f["total_subscribers"] = total_subs
        f["total_channel_views"] = total_views_all
        f["subs_per_video"] = round(total_subs / max(len(videos), 1), 0) if videos else 0
        f["views_per_sub"] = round(total_views_all / max(total_subs, 1), 2)

        if len(videos) >= 6:
            half = len(videos) // 2
            recent_avg = statistics.mean(v["views"] for v in videos[-half:]) if half > 0 else 0
            older_avg = statistics.mean(v["views"] for v in videos[:half]) if half > 0 else 1
            f["growth_velocity"] = round((recent_avg - older_avg) / max(older_avg, 1), 3)
        return f

    @staticmethod
    def _extract_risk_indicators(videos: list[dict]) -> dict:
        f = {}
        if len(videos) < 6:
            return f
        half = len(videos) // 2
        recent = videos[-half:]
        older = videos[:half]
        recent_avg = statistics.mean(v["views"] for v in recent) if recent else 0
        older_avg = statistics.mean(v["views"] for v in older) if older else 0
        f["view_trend"] = round((recent_avg - older_avg) / max(older_avg, 1), 3)
        recent_views = [v["views"] for v in recent]
        if recent_views:
            f["recent_variance"] = round(statistics.stdev(recent_views) / max(statistics.mean(recent_views), 1), 2) if len(recent_views) > 1 else 0

        dates = [v["published_at"] for v in videos if v["published_at"]]
        if len(dates) >= 4:
            recent_dates = dates[-4:]
            gaps = [(recent_dates[i] - recent_dates[i-1]).days for i in range(1, len(recent_dates))]
            f["recent_gap_trend"] = round(statistics.mean(gaps) if gaps else 0, 1)
        return f

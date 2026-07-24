import statistics
from collections import defaultdict
from datetime import datetime, timezone, timedelta
from typing import Any

from sqlalchemy.orm import Session

from app.core.logger import logger
from app.models.video_intelligence import VideoIntelligence
from app.models.video import Video
from app.models.video_analytics import VideoAnalytics
from app.repositories.creator_knowledge_repository import CreatorKnowledgeRepository
from app.repositories.video_intelligence_repository import VideoIntelligenceRepository
from app.models.video_transcript_intelligence import VideoTranscriptIntelligence
from app.repositories.video_transcript_intelligence_repository import VideoTranscriptIntelligenceRepository


MIN_SAMPLE_SIZE = 3
BASE_CONFIDENCE = 0.5
HIGH_IMPACT_THRESHOLD = 1.8
MEDIUM_IMPACT_THRESHOLD = 1.2


PATTERN_DETECTION_VERSION = "1.0"


def _to_performance_score(pc: str | None) -> float:
    if pc == "above_average":
        return 1.0
    elif pc == "average":
        return 0.0
    elif pc == "below_average":
        return -1.0
    return 0.0


def _compute_impact_score(avg_perf: float, sample_size: int) -> float:
    impact = avg_perf * min(sample_size / MIN_SAMPLE_SIZE, 1.5)
    return round(max(-1.0, min(1.0, impact)), 4)


def _compute_confidence(
    evidence_count: int,
    consistency_ratio: float = 1.0,
    recency_days: float = 0.0,
) -> float:
    if evidence_count < MIN_SAMPLE_SIZE:
        return 0.0

    if evidence_count < 5:
        evidence_factor = 0.8
    elif evidence_count < 10:
        evidence_factor = 1.0
    elif evidence_count < 20:
        evidence_factor = 1.1
    else:
        evidence_factor = 1.2

    recency_factor = max(0.0, 1.0 - (recency_days / 180.0))
    recency_weight = 0.85 + (recency_factor * 0.15)

    consistency_factor = 0.6 + (consistency_ratio * 0.4)

    confidence = BASE_CONFIDENCE * evidence_factor * consistency_factor * recency_weight

    return round(min(1.0, max(0.0, confidence)), 4)


def _get_recency_days(video_ids: list[int], db: Session) -> float:
    if not video_ids:
        return 180.0
    videos = (
        db.query(Video.published_at)
        .filter(Video.id.in_(video_ids))
        .all()
    )
    dates = [v.published_at for v in videos if v.published_at]
    if not dates:
        return 180.0
    timestamps = sorted(d.replace(tzinfo=timezone.utc).timestamp() for d in dates)
    median_ts = statistics.median(timestamps)
    median_date = datetime.fromtimestamp(median_ts, tz=timezone.utc)
    delta = datetime.now(timezone.utc) - median_date
    return delta.days


def _get_video_analytics_map(
    db: Session,
    video_ids: list[int],
) -> dict[int, VideoAnalytics]:
    rows = (
        db.query(VideoAnalytics)
        .filter(VideoAnalytics.video_id.in_(video_ids))
        .all()
    )
    return {r.video_id: r for r in rows}


def _compute_actual_performance_score(
    video_ids: list[int],
    analytics_map: dict[int, VideoAnalytics],
    avg_channel_views: float,
) -> float:
    if not video_ids or avg_channel_views <= 0:
        return 0.0
    scores = []
    for vid in video_ids:
        a = analytics_map.get(vid)
        if a and a.views:
            ratio = a.views / avg_channel_views
            if ratio >= 1.5:
                scores.append(1.0)
            elif ratio >= 0.5:
                scores.append(0.0)
            else:
                scores.append(-1.0)
    if not scores:
        return 0.0
    return statistics.mean(scores)


def _get_channel_avg_views(db: Session, intelligence_records: list) -> float:
    channel_ids = set(r.channel_id for r in intelligence_records)
    if not channel_ids:
        return 0.0
    views_list = []
    for cid in channel_ids:
        rows = (
            db.query(VideoAnalytics.views)
            .join(Video, Video.id == VideoAnalytics.video_id)
            .filter(Video.channel_id == cid)
            .all()
        )
        vals = [r.views for r in rows if r.views]
        if vals:
            views_list.extend(vals)
    if not views_list:
        return 0.0
    return statistics.mean(views_list)


def _intelligence_records_to_dicts(
    records: list[VideoIntelligence],
    analytics_map: dict[int, VideoAnalytics],
    avg_channel_views: float,
) -> list[dict]:
    result = []
    for r in records:
        a = analytics_map.get(r.video_id)
        actual_views = a.views if a else 0
        actual_perf = _compute_actual_performance_score(
            [r.video_id], analytics_map, avg_channel_views,
        )
        result.append({
            "id": r.id,
            "video_id": r.video_id,
            "topic": r.topic or "",
            "sub_topics": r.sub_topics or [],
            "content_format": r.content_format or "",
            "target_audience": r.target_audience or "",
            "difficulty_level": r.difficulty_level or "",
            "hook_type": r.hook_type or "",
            "structure_pattern": r.structure_pattern or [],
            "style": r.style or "",
            "emotional_trigger": r.emotional_trigger or "",
            "keywords": r.keywords or [],
            "performance_context": r.performance_context or "",
            "confidence_score": r.confidence_score or 0.0,
            "actual_performance_score": actual_perf,
            "actual_views": actual_views,
        })
    return result


def _normalize_conditions(conditions: dict) -> dict:
    return {k: v for k, v in conditions.items() if v}


class PatternDetectionService:

    @staticmethod
    def discover_patterns(
        db: Session,
        creator_id: int,
    ) -> list[dict]:
        intelligence_records = VideoIntelligenceRepository.get_by_user_id(
            db, creator_id, limit=500,
        )
        if len(intelligence_records) < MIN_SAMPLE_SIZE:
            logger.info(
                "PatternDetection: insufficient intelligence for creator_id=%d (have %d, need %d)",
                creator_id, len(intelligence_records), MIN_SAMPLE_SIZE,
            )
            return []

        all_video_ids = [r.video_id for r in intelligence_records]
        analytics_map = _get_video_analytics_map(db, all_video_ids)
        avg_channel_views = _get_channel_avg_views(db, intelligence_records)

        records = _intelligence_records_to_dicts(
            intelligence_records, analytics_map, avg_channel_views,
        )

        patterns = []
        patterns.extend(PatternDetectionService._detect_content_format_patterns(db, creator_id, records))
        patterns.extend(PatternDetectionService._detect_audience_patterns(db, creator_id, records))
        patterns.extend(PatternDetectionService._detect_topic_patterns(db, creator_id, records))
        patterns.extend(PatternDetectionService._detect_hook_patterns(db, creator_id, records))
        patterns.extend(PatternDetectionService._detect_structure_patterns(db, creator_id, records))
        patterns.extend(PatternDetectionService._detect_style_patterns(db, creator_id, records))

        transcript_records = VideoTranscriptIntelligenceRepository.get_by_user_id(
            db, creator_id, limit=500,
        )
        if transcript_records:
            patterns.extend(PatternDetectionService._detect_teaching_style_patterns(
                db, creator_id, transcript_records, analytics_map, avg_channel_views,
            ))
            patterns.extend(PatternDetectionService._detect_complexity_patterns(
                db, creator_id, transcript_records, analytics_map, avg_channel_views,
            ))
            patterns.extend(PatternDetectionService._detect_hook_type_patterns(
                db, creator_id, transcript_records, analytics_map, avg_channel_views,
            ))
            patterns.extend(PatternDetectionService._detect_cta_patterns(
                db, creator_id, transcript_records, analytics_map, avg_channel_views,
            ))

        logger.info(
            "PatternDetection: discovered %d patterns for creator_id=%d",
            len(patterns), creator_id,
        )

        return patterns

    @staticmethod
    def _detect_content_format_patterns(
        db: Session,
        creator_id: int,
        records: list[dict],
    ) -> list[dict]:
        patterns = []
        format_groups = defaultdict(list)
        for r in records:
            fmt = r.get("content_format", "other")
            if fmt:
                format_groups[fmt].append(r)

        for fmt, group in format_groups.items():
            if len(group) < MIN_SAMPLE_SIZE:
                continue

            scores = [r["actual_performance_score"] for r in group]
            avg_perf = statistics.mean(scores)
            video_ids = [r["video_id"] for r in group]
            consistency = sum(1 for s in scores if abs(s - avg_perf) < 0.5) / len(scores)
            recency = _get_recency_days(video_ids, db)
            confidence = _compute_confidence(len(group), consistency, recency)
            impact = _compute_impact_score(avg_perf, len(group))

            if abs(impact) < 0.15:
                continue

            if impact > 0:
                kt = "winning_pattern"
                claim = (
                    f"{fmt.capitalize().replace('_', ' ')} videos "
                    f"outperform other content formats"
                )
            else:
                kt = "losing_pattern"
                claim = (
                    f"{fmt.capitalize().replace('_', ' ')} videos "
                    f"underperform compared to other content formats"
                )

            patterns.append({
                "knowledge_type": kt,
                "claim": claim,
                "conditions": {"content_format": fmt},
                "evidence_count": len(group),
                "supporting_video_ids": video_ids,
                "impact_score": impact,
                "confidence_score": confidence,
            })

        return patterns

    @staticmethod
    def _detect_audience_patterns(
        db: Session,
        creator_id: int,
        records: list[dict],
    ) -> list[dict]:
        patterns = []

        difficulty_groups = defaultdict(list)
        for r in records:
            diff = r.get("difficulty_level", "")
            if diff:
                difficulty_groups[diff].append(r)

        for diff, group in difficulty_groups.items():
            if len(group) < MIN_SAMPLE_SIZE:
                continue

            scores = [r["actual_performance_score"] for r in group]
            avg_perf = statistics.mean(scores)
            video_ids = [r["video_id"] for r in group]
            consistency = sum(1 for s in scores if abs(s - avg_perf) < 0.5) / len(scores)
            recency = _get_recency_days(video_ids, db)
            confidence = _compute_confidence(len(group), consistency, recency)
            impact = _compute_impact_score(avg_perf, len(group))

            if abs(impact) < 0.15:
                continue

            patterns.append({
                "knowledge_type": "audience_insight",
                "claim": (
                    f"{diff.capitalize()} level content "
                    f"{'performs well' if impact > 0 else 'struggles'} "
                    f"with current audience"
                ),
                "conditions": {"difficulty_level": diff},
                "evidence_count": len(group),
                "supporting_video_ids": video_ids,
                "impact_score": impact,
                "confidence_score": confidence,
            })

        audience_groups = defaultdict(list)
        for r in records:
            aud = r.get("target_audience", "")
            if aud:
                short = aud.split(",")[0].split(".")[0][:100]
                audience_groups[short].append(r)

        for aud, group in audience_groups.items():
            if len(group) < MIN_SAMPLE_SIZE:
                continue

            scores = [r["actual_performance_score"] for r in group]
            avg_perf = statistics.mean(scores)
            video_ids = [r["video_id"] for r in group]
            if abs(avg_perf) < 0.2:
                continue

            consistency = sum(1 for s in scores if abs(s - avg_perf) < 0.5) / len(scores)
            recency = _get_recency_days(video_ids, db)
            confidence = _compute_confidence(len(group), consistency, recency)
            impact = _compute_impact_score(avg_perf, len(group))

            patterns.append({
                "knowledge_type": "audience_insight",
                "claim": (
                    f"Content targeting {aud.lower()} "
                    f"{'resonates well' if impact > 0 else 'needs improvement'} "
                    f"with audience"
                ),
                "conditions": {"target_audience": aud},
                "evidence_count": len(group),
                "supporting_video_ids": video_ids,
                "impact_score": impact,
                "confidence_score": confidence,
            })

        return patterns

    @staticmethod
    def _detect_topic_patterns(
        db: Session,
        creator_id: int,
        records: list[dict],
    ) -> list[dict]:
        patterns = []

        topic_groups = defaultdict(list)
        for r in records:
            topic = r.get("topic", "").strip().lower()
            if topic:
                topic_groups[topic].append(r)

        for topic, group in topic_groups.items():
            if len(group) < MIN_SAMPLE_SIZE:
                continue

            scores = [r["actual_performance_score"] for r in group]
            avg_perf = statistics.mean(scores)
            video_ids = [r["video_id"] for r in group]

            if abs(avg_perf) < 0.2:
                continue

            consistency = sum(1 for s in scores if abs(s - avg_perf) < 0.5) / len(scores)
            recency = _get_recency_days(video_ids, db)
            confidence = _compute_confidence(len(group), consistency, recency)
            impact = _compute_impact_score(avg_perf, len(group))

            if impact > 0:
                kt = "winning_pattern"
            else:
                kt = "losing_pattern"

            patterns.append({
                "knowledge_type": kt,
                "claim": (
                    f"Topic '{topic.capitalize()}' "
                    f"{'performs strongly' if impact > 0 else 'underperforms'} "
                    f"with current audience"
                ),
                "conditions": {"topic": topic},
                "evidence_count": len(group),
                "supporting_video_ids": video_ids,
                "impact_score": impact,
                "confidence_score": confidence,
            })

        return patterns

    @staticmethod
    def _detect_hook_patterns(
        db: Session,
        creator_id: int,
        records: list[dict],
    ) -> list[dict]:
        patterns = []

        hook_groups = defaultdict(list)
        for r in records:
            hook = r.get("hook_type", "")
            if hook and hook != "other":
                hook_groups[hook].append(r)

        for hook, group in hook_groups.items():
            if len(group) < MIN_SAMPLE_SIZE:
                continue

            scores = [r["actual_performance_score"] for r in group]
            avg_perf = statistics.mean(scores)
            video_ids = [r["video_id"] for r in group]
            consistency = sum(1 for s in scores if abs(s - avg_perf) < 0.5) / len(scores)
            recency = _get_recency_days(video_ids, db)
            confidence = _compute_confidence(len(group), consistency, recency)
            impact = _compute_impact_score(avg_perf, len(group))

            if abs(impact) < 0.15:
                continue

            if impact > 0:
                kt = "winning_pattern"
                claim = f"{hook.replace('_', ' ').capitalize()} hooks drive higher engagement"
            else:
                kt = "losing_pattern"
                claim = f"{hook.replace('_', ' ').capitalize()} hooks show lower engagement"

            patterns.append({
                "knowledge_type": kt,
                "claim": claim,
                "conditions": {"hook_type": hook},
                "evidence_count": len(group),
                "supporting_video_ids": video_ids,
                "impact_score": impact,
                "confidence_score": confidence,
            })

        return patterns

    @staticmethod
    def _detect_structure_patterns(
        db: Session,
        creator_id: int,
        records: list[dict],
    ) -> list[dict]:
        patterns = []

        structure_keywords_map = defaultdict(list)
        for r in records:
            pattern = r.get("structure_pattern", [])
            if pattern and isinstance(pattern, list):
                key = ", ".join(sorted(pattern))
                structure_keywords_map[key].append(r)

        for key, group in structure_keywords_map.items():
            if len(group) < MIN_SAMPLE_SIZE:
                continue

            scores = [r["actual_performance_score"] for r in group]
            avg_perf = statistics.mean(scores)
            video_ids = [r["video_id"] for r in group]
            consistency = sum(1 for s in scores if abs(s - avg_perf) < 0.5) / len(scores)
            recency = _get_recency_days(video_ids, db)
            confidence = _compute_confidence(len(group), consistency, recency)
            impact = _compute_impact_score(avg_perf, len(group))

            if abs(impact) < 0.15:
                continue

            if impact > 0:
                kt = "winning_pattern"
            else:
                kt = "losing_pattern"

            patterns.append({
                "knowledge_type": kt,
                "claim": (
                    f"Structure pattern [{key}] "
                    f"{'improves' if impact > 0 else 'hurts'} performance"
                ),
                "conditions": {"structure_pattern": key},
                "evidence_count": len(group),
                "supporting_video_ids": video_ids,
                "impact_score": impact,
                "confidence_score": confidence,
            })

        return patterns

    @staticmethod
    def _detect_style_patterns(
        db: Session,
        creator_id: int,
        records: list[dict],
    ) -> list[dict]:
        patterns = []

        style_groups = defaultdict(list)
        for r in records:
            style = r.get("style", "")
            if style:
                style_groups[style].append(r)

        for style, group in style_groups.items():
            if len(group) < MIN_SAMPLE_SIZE:
                continue

            scores = [r["actual_performance_score"] for r in group]
            avg_perf = statistics.mean(scores)
            video_ids = [r["video_id"] for r in group]
            consistency = sum(1 for s in scores if abs(s - avg_perf) < 0.5) / len(scores)
            recency = _get_recency_days(video_ids, db)
            confidence = _compute_confidence(len(group), consistency, recency)
            impact = _compute_impact_score(avg_perf, len(group))

            if abs(impact) < 0.15:
                continue

            if impact > 0:
                kt = "content_strategy"
                claim = f"{style.capitalize()} style resonates well with audience"
            else:
                kt = "content_strategy"
                claim = f"{style.capitalize()} style may need adjustment for this audience"

            patterns.append({
                "knowledge_type": kt,
                "claim": claim,
                "conditions": {"style": style},
                "evidence_count": len(group),
                "supporting_video_ids": video_ids,
                "impact_score": impact,
                "confidence_score": confidence,
            })

        return patterns

    @staticmethod
    def _detect_teaching_style_patterns(
        db: Session,
        creator_id: int,
        transcript_records: list[VideoTranscriptIntelligence],
        analytics_map: dict[int, VideoAnalytics],
        avg_channel_views: float,
    ) -> list[dict]:
        patterns = []
        style_groups = defaultdict(list)
        for r in transcript_records:
            ts = r.teaching_style
            if ts and ts != "other":
                style_groups[ts].append(r)

        for ts, group in style_groups.items():
            if len(group) < MIN_SAMPLE_SIZE:
                continue

            scores = []
            video_ids = []
            for r in group:
                perf = _compute_actual_performance_score(
                    [r.video_id], analytics_map, avg_channel_views,
                )
                scores.append(perf)
                video_ids.append(r.video_id)

            avg_perf = statistics.mean(scores)
            consistency = sum(1 for s in scores if abs(s - avg_perf) < 0.5) / len(scores)
            recency = _get_recency_days(video_ids, db)
            confidence = _compute_confidence(len(group), consistency, recency)
            impact = _compute_impact_score(avg_perf, len(group))

            if abs(impact) < 0.15:
                continue

            if impact > 0:
                kt = "content_strategy"
                claim = f"{ts.replace('_', ' ').capitalize()} teaching style drives higher engagement"
            else:
                kt = "content_strategy"
                claim = f"{ts.replace('_', ' ').capitalize()} teaching style shows lower engagement"

            patterns.append({
                "knowledge_type": kt,
                "claim": claim,
                "conditions": {"teaching_style": ts},
                "evidence_count": len(group),
                "supporting_video_ids": video_ids,
                "impact_score": impact,
                "confidence_score": confidence,
            })

        return patterns

    @staticmethod
    def _detect_complexity_patterns(
        db: Session,
        creator_id: int,
        transcript_records: list[VideoTranscriptIntelligence],
        analytics_map: dict[int, VideoAnalytics],
        avg_channel_views: float,
    ) -> list[dict]:
        patterns = []
        complexity_groups = defaultdict(list)
        for r in transcript_records:
            cl = r.complexity_level
            if cl and cl != "mixed":
                complexity_groups[cl].append(r)

        for cl, group in complexity_groups.items():
            if len(group) < MIN_SAMPLE_SIZE:
                continue

            scores = []
            video_ids = []
            for r in group:
                perf = _compute_actual_performance_score(
                    [r.video_id], analytics_map, avg_channel_views,
                )
                scores.append(perf)
                video_ids.append(r.video_id)

            avg_perf = statistics.mean(scores)
            consistency = sum(1 for s in scores if abs(s - avg_perf) < 0.5) / len(scores)
            recency = _get_recency_days(video_ids, db)
            confidence = _compute_confidence(len(group), consistency, recency)
            impact = _compute_impact_score(avg_perf, len(group))

            if abs(impact) < 0.15:
                continue

            if impact > 0:
                kt = "winning_pattern"
                claim = f"{cl.capitalize()} complexity content outperforms other difficulty levels"
            else:
                kt = "losing_pattern"
                claim = f"{cl.capitalize()} complexity content underperforms compared to other levels"

            patterns.append({
                "knowledge_type": kt,
                "claim": claim,
                "conditions": {"complexity_level": cl},
                "evidence_count": len(group),
                "supporting_video_ids": video_ids,
                "impact_score": impact,
                "confidence_score": confidence,
            })

        return patterns

    @staticmethod
    def _detect_hook_type_patterns(
        db: Session,
        creator_id: int,
        transcript_records: list[VideoTranscriptIntelligence],
        analytics_map: dict[int, VideoAnalytics],
        avg_channel_views: float,
    ) -> list[dict]:
        patterns = []
        hook_groups = defaultdict(list)
        for r in transcript_records:
            hook = r.hook_analysis or {}
            hook_type = hook.get("type", "")
            if hook_type and hook_type != "other":
                hook_groups[hook_type].append(r)

        for hook_type, group in hook_groups.items():
            if len(group) < MIN_SAMPLE_SIZE:
                continue

            scores = []
            video_ids = []
            for r in group:
                perf = _compute_actual_performance_score(
                    [r.video_id], analytics_map, avg_channel_views,
                )
                scores.append(perf)
                video_ids.append(r.video_id)

            avg_perf = statistics.mean(scores)
            consistency = sum(1 for s in scores if abs(s - avg_perf) < 0.5) / len(scores)
            recency = _get_recency_days(video_ids, db)
            confidence = _compute_confidence(len(group), consistency, recency)
            impact = _compute_impact_score(avg_perf, len(group))

            if abs(impact) < 0.15:
                continue

            if impact > 0:
                kt = "winning_pattern"
                claim = f"{hook_type.capitalize()} hooks drive higher engagement"
            else:
                kt = "losing_pattern"
                claim = f"{hook_type.capitalize()} hooks show lower engagement"

            patterns.append({
                "knowledge_type": kt,
                "claim": claim,
                "conditions": {"hook_type": hook_type},
                "evidence_count": len(group),
                "supporting_video_ids": video_ids,
                "impact_score": impact,
                "confidence_score": confidence,
            })

        return patterns

    @staticmethod
    def _detect_cta_patterns(
        db: Session,
        creator_id: int,
        transcript_records: list[VideoTranscriptIntelligence],
        analytics_map: dict[int, VideoAnalytics],
        avg_channel_views: float,
    ) -> list[dict]:
        patterns = []
        timing_groups = defaultdict(list)
        for r in transcript_records:
            cta = r.cta_analysis or {}
            timing = cta.get("timing")
            if timing:
                timing_groups[timing].append(r)

        present_true = [r for r in transcript_records if (r.cta_analysis or {}).get("present") is True]
        present_false = [r for r in transcript_records if (r.cta_analysis or {}).get("present") is False]
        if present_false:
            timing_groups["no_cta"] = present_false

        for timing, group in timing_groups.items():
            if len(group) < MIN_SAMPLE_SIZE:
                continue

            scores = []
            video_ids = []
            for r in group:
                perf = _compute_actual_performance_score(
                    [r.video_id], analytics_map, avg_channel_views,
                )
                scores.append(perf)
                video_ids.append(r.video_id)

            avg_perf = statistics.mean(scores)
            consistency = sum(1 for s in scores if abs(s - avg_perf) < 0.5) / len(scores)
            recency = _get_recency_days(video_ids, db)
            confidence = _compute_confidence(len(group), consistency, recency)
            impact = _compute_impact_score(avg_perf, len(group))

            if abs(impact) < 0.15:
                continue

            if timing == "no_cta":
                kt = "losing_pattern" if impact < 0 else "winning_pattern"
                claim = (
                    "Videos without a call to action "
                    f"{'underperform' if impact < 0 else 'perform well'} "
                    "compared to videos with CTAs"
                )
            else:
                kt = "winning_pattern" if impact > 0 else "losing_pattern"
                claim = (
                    f"CTA placed at {timing} "
                    f"{'drives' if impact > 0 else 'reduces'} engagement"
                )

            patterns.append({
                "knowledge_type": kt,
                "claim": claim,
                "conditions": {"cta_timing": timing},
                "evidence_count": len(group),
                "supporting_video_ids": video_ids,
                "impact_score": impact,
                "confidence_score": confidence,
            })

        return patterns

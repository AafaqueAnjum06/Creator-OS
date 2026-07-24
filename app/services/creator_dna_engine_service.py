import statistics
from collections import Counter, defaultdict
from datetime import datetime, timezone

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.logger import logger
from app.models.channel import Channel
from app.models.video import Video
from app.models.video_analytics import VideoAnalytics
from app.repositories.creator_dna_repository import CreatorDNARepository


class CreatorDNAEngineService:

    TRAITS = frozenset({
        "topic_focus",
        "upload_discipline",
        "growth_momentum",
        "audience_engagement",
        "duration_precision",
        "experimentation_risk",
        "niche_authority",
        "consistency_temperature",
        "hook_effectiveness",
        "response_rate",
    })

    @staticmethod
    def compute_dna(
        db: Session,
        user_id: int,
    ) -> dict:
        channels = CreatorDNAEngineService._get_channels(db, user_id)
        if not channels:
            return CreatorDNAEngineService._empty_dna()

        channel_ids = [c.id for c in channels]

        videos = CreatorDNAEngineService._get_videos_with_analytics(
            db, channel_ids
        )

        if not videos:
            return CreatorDNAEngineService._empty_dna()

        dna = {}

        dna["topic_focus"] = CreatorDNAEngineService._compute_topic_focus(videos)
        dna["upload_discipline"] = CreatorDNAEngineService._compute_upload_discipline(videos)
        dna["growth_momentum"] = CreatorDNAEngineService._compute_growth_momentum(videos)
        dna["audience_engagement"] = CreatorDNAEngineService._compute_audience_engagement(videos)
        dna["duration_precision"] = CreatorDNAEngineService._compute_duration_precision(videos)
        dna["experimentation_risk"] = CreatorDNAEngineService._compute_experimentation_risk(videos)
        dna["niche_authority"] = CreatorDNAEngineService._compute_niche_authority(videos)
        dna["consistency_temperature"] = CreatorDNAEngineService._compute_consistency_temperature(videos)
        dna["hook_effectiveness"] = CreatorDNAEngineService._compute_hook_effectiveness(videos)
        dna["response_rate"] = CreatorDNAEngineService._compute_response_rate(videos)

        dna["source_count"] = len(videos)
        dna["channel_count"] = len(channel_ids)

        CreatorDNARepository.upsert(
            db,
            user_id=user_id,
            dna_data=dna,
        )

        logger.info(
            "Computed Creator DNA for user_id=%d (%d traits, %d videos)",
            user_id, len([k for k in dna if isinstance(dna[k], dict) and "score" in dna[k]]), len(videos),
        )

        return dna

    @staticmethod
    def _empty_dna() -> dict:
        return {
            trait: {"score": 50, "label": "Insufficient data", "evidence": []}
            for trait in CreatorDNAEngineService.TRAITS
        }

    @staticmethod
    def _get_channels(db: Session, user_id: int) -> list[Channel]:
        return db.query(Channel).filter(Channel.user_id == user_id).all()

    @staticmethod
    def _get_videos_with_analytics(
        db: Session,
        channel_ids: list[int],
    ):
        return (
            db.query(
                Video.id,
                Video.title,
                Video.duration,
                Video.published_at,
                func.coalesce(VideoAnalytics.views, 0).label("views"),
                func.coalesce(VideoAnalytics.likes, 0).label("likes"),
                func.coalesce(VideoAnalytics.comments, 0).label("comments"),
            )
            .outerjoin(VideoAnalytics, Video.id == VideoAnalytics.video_id)
            .filter(Video.channel_id.in_(channel_ids))
            .order_by(Video.published_at.asc())
            .all()
        )

    @staticmethod
    def _compute_topic_focus(videos: list) -> dict:
        word_counter = Counter()
        for v in videos:
            if v.title:
                words = v.title.lower().split()
                word_counter.update(
                    w for w in words if len(w) > 2
                )

        if not word_counter:
            return {"score": 50, "label": "Diverse", "evidence": ["No topic patterns detected"]}

        total = sum(word_counter.values())
        top_word = word_counter.most_common(1)[0]
        top_ratio = top_word[1] / total

        top3 = word_counter.most_common(3)
        top3_ratio = sum(c for _, c in top3) / total

        if top_ratio > 0.3 or top3_ratio > 0.5:
            score = 85
            label = "Highly focused"
        elif top_ratio > 0.15 or top3_ratio > 0.3:
            score = 65
            label = "Moderately focused"
        else:
            score = 35
            label = "Broad / Exploratory"

        evidence = [
            f"Top keyword '{top_word[0]}' appears in {top_word[1]}/{total} keywords ({top_ratio:.0%})",
            f"Top 3 keywords represent {top3_ratio:.0%} of all keyword usage",
        ]
        return {"score": score, "label": label, "evidence": evidence}

    @staticmethod
    def _compute_upload_discipline(videos: list) -> dict:
        timestamps = [v.published_at for v in videos if v.published_at]
        if len(timestamps) < 3:
            return {"score": 50, "label": "Insufficient data", "evidence": ["Need at least 3 videos to assess"]}

        timestamps.sort()
        gaps = []
        for i in range(1, len(timestamps)):
            gap = (timestamps[i] - timestamps[i - 1]).total_seconds() / 86400
            gaps.append(gap)

        if not gaps:
            return {"score": 50, "label": "Insufficient data", "evidence": []}

        avg_gap = statistics.mean(gaps)
        if len(gaps) > 1:
            cv = statistics.stdev(gaps) / avg_gap if avg_gap > 0 else 99
        else:
            cv = 0

        if avg_gap <= 7 and cv < 0.5:
            score = 95
            label = "Extremely disciplined"
        elif avg_gap <= 14 and cv < 0.7:
            score = 80
            label = "Consistent"
        elif avg_gap <= 30 and cv < 1.0:
            score = 60
            label = "Moderately consistent"
        elif avg_gap <= 60:
            score = 40
            label = "Sporadic"
        else:
            score = 25
            label = "Infrequent"

        evidence = [
            f"Average {avg_gap:.1f} days between uploads",
            f"Coefficient of variation: {cv:.2f}" if len(gaps) > 1 else "Only one gap measured",
        ]
        return {"score": score, "label": label, "evidence": evidence}

    @staticmethod
    def _compute_growth_momentum(videos: list) -> dict:
        if len(videos) < 4:
            return {"score": 50, "label": "Insufficient data", "evidence": ["Need at least 4 videos"]}

        half = len(videos) // 2
        recent = videos[-half:]
        older = videos[:half]

        recent_avg = statistics.mean(v.views for v in recent) if recent else 0
        older_avg = statistics.mean(v.views for v in older) if older else 0

        if older_avg == 0:
            return {"score": 75, "label": "Emerging", "evidence": ["No baseline for comparison"]}

        ratio = recent_avg / older_avg

        if ratio > 1.5:
            score = 90
            label = "Accelerating"
        elif ratio > 1.2:
            score = 75
            label = "Growing"
        elif ratio > 0.8:
            score = 55
            label = "Stable"
        elif ratio > 0.5:
            score = 35
            label = "Declining"
        else:
            score = 20
            label = "Sharp decline"

        evidence = [
            f"Recent videos avg {recent_avg:,.0f} views vs older avg {older_avg:,.0f} views ({ratio:.2f}x)",
        ]
        return {"score": score, "label": label, "evidence": evidence}

    @staticmethod
    def _compute_audience_engagement(videos: list) -> dict:
        view_counts = [v.views for v in videos if v.views > 0]
        if not view_counts:
            return {"score": 50, "label": "Insufficient data", "evidence": []}

        total_views = sum(view_counts)
        total_likes = sum(v.likes for v in videos)
        total_comments = sum(v.comments for v in videos)

        like_rate = total_likes / total_views if total_views > 0 else 0
        comment_rate = total_comments / total_views if total_views > 0 else 0

        combined_rate = like_rate * 100 + comment_rate * 100 * 5
        combined_rate = min(combined_rate, 100)

        if combined_rate > 15:
            score = 85
            label = "Highly engaged"
        elif combined_rate > 8:
            score = 65
            label = "Engaged"
        elif combined_rate > 4:
            score = 45
            label = "Moderate"
        else:
            score = 30
            label = "Low engagement"

        evidence = [
            f"Like rate: {like_rate*100:.2f}% ({total_likes:,} likes / {total_views:,} views)",
            f"Comment rate: {comment_rate*100:.2f}% ({total_comments:,} comments / {total_views:,} views)",
        ]
        return {"score": round(score), "label": label, "evidence": evidence}

    @staticmethod
    def _compute_duration_precision(videos: list) -> dict:
        durations = [v.duration for v in videos if v.duration and v.duration > 0]
        if len(durations) < 3:
            return {"score": 50, "label": "Insufficient data", "evidence": []}

        avg_dur = statistics.mean(durations)
        cv = statistics.stdev(durations) / avg_dur if avg_dur > 0 else 99

        if cv < 0.2:
            score = 90
            label = "Tight precision"
        elif cv < 0.4:
            score = 70
            label = "Consistent length"
        elif cv < 0.7:
            score = 50
            label = "Variable length"
        else:
            score = 30
            label = "Highly variable"

        evidence = [
            f"Average duration: {avg_dur:.0f}s ({avg_dur/60:.1f} min)",
            f"Coefficient of variation: {cv:.2f}",
        ]
        return {"score": score, "label": label, "evidence": evidence}

    @staticmethod
    def _compute_experimentation_risk(videos: list) -> dict:
        topic_counter = Counter()
        durations_set = set()
        for v in videos:
            if v.title:
                topic_counter.update(w for w in v.title.lower().split() if len(w) > 2)
            if v.duration:
                if v.duration < 180:
                    durations_set.add("under_3min")
                elif v.duration < 480:
                    durations_set.add("3_8min")
                elif v.duration < 1200:
                    durations_set.add("8_20min")
                else:
                    durations_set.add("over_20min")

        num_topics = len(topic_counter)
        num_duration_buckets = len(durations_set)

        if num_topics >= 30:
            scope_score = 80
        elif num_topics >= 15:
            scope_score = 60
        else:
            scope_score = 30

        if num_duration_buckets >= 3:
            dur_score = 80
        elif num_duration_buckets == 2:
            dur_score = 50
        else:
            dur_score = 20

        score = (scope_score + dur_score) // 2

        if score >= 70:
            label = "High risk / experimental"
        elif score >= 45:
            label = "Moderate risk"
        else:
            label = "Low risk / formulaic"

        evidence = [
            f"Unique keywords: {num_topics}",
            f"Duration buckets used: {num_duration_buckets} ({', '.join(sorted(durations_set)) if durations_set else 'none'})",
        ]
        return {"score": score, "label": label, "evidence": evidence}

    @staticmethod
    def _compute_niche_authority(videos: list) -> dict:
        word_views = defaultdict(lambda: {"views": 0, "count": 0})
        for v in videos:
            if v.title:
                words = set(w for w in v.title.lower().split() if len(w) > 2)
                for w in words:
                    word_views[w]["views"] += v.views
                    word_views[w]["count"] += 1

        if not word_views:
            return {"score": 50, "label": "Insufficient data", "evidence": []}

        repeated_topics = {w: d for w, d in word_views.items() if d["count"] >= 3}
        if not repeated_topics:
            return {"score": 40, "label": "Generalist", "evidence": ["No topic has been covered 3+ times"]}

        coverage = len(repeated_topics)
        avg_views_per_topic = statistics.mean(d["views"] for d in repeated_topics.values())
        overall_avg = statistics.mean(v.views for v in videos) if videos else 1

        authority_premium = avg_views_per_topic / overall_avg if overall_avg > 0 else 1

        if authority_premium > 1.3 and coverage >= 3:
            score = 85
            label = "Strong authority"
        elif authority_premium > 1.1 or coverage >= 5:
            score = 65
            label = "Building authority"
        else:
            score = 45
            label = "Early stage"

        evidence = [
            f"Topics covered 3+ times: {coverage}",
            f"Average views on repeated topics: {avg_views_per_topic:,.0f} vs overall avg: {overall_avg:,.0f} ({(authority_premium - 1) * 100:+.0f}%)",
        ]
        return {"score": score, "label": label, "evidence": evidence}

    @staticmethod
    def _compute_consistency_temperature(videos: list) -> dict:
        view_counts = [v.views for v in videos if v.views > 0]
        if len(view_counts) < 3:
            return {"score": 50, "label": "Insufficient data", "evidence": []}

        avg_v = statistics.mean(view_counts)
        cv = statistics.stdev(view_counts) / avg_v if avg_v > 0 else 99

        if cv < 0.3:
            score = 85
            label = "Highly predictable"
        elif cv < 0.6:
            score = 65
            label = "Moderately predictable"
        elif cv < 1.0:
            score = 45
            label = "Unpredictable"
        else:
            score = 25
            label = "Highly volatile"

        evidence = [
            f"View coefficient of variation: {cv:.2f}",
            f"Views range: {min(view_counts):,} - {max(view_counts):,}",
        ]
        return {"score": score, "label": label, "evidence": evidence}

    @staticmethod
    def _compute_hook_effectiveness(videos: list) -> dict:
        view_counts = [v.views for v in videos if v.views > 0]
        if not view_counts:
            return {"score": 50, "label": "Insufficient data", "evidence": []}

        total_views = sum(view_counts)
        total_likes = sum(v.likes for v in videos)

        ctr = total_likes / total_views if total_views > 0 else 0

        if ctr > 0.08:
            score = 85
            label = "Strong hook"
        elif ctr > 0.05:
            score = 65
            label = "Good hook"
        elif ctr > 0.03:
            score = 45
            label = "Average hook"
        else:
            score = 30
            label = "Weak hook"

        evidence = [
            f"Overall like/view ratio: {ctr*100:.2f}%",
        ]
        return {"score": round(score), "label": label, "evidence": evidence}

    @staticmethod
    def _compute_response_rate(videos: list) -> dict:
        view_counts = [v.views for v in videos if v.views > 0]
        comment_counts = [v.comments for v in videos]

        if not view_counts:
            return {"score": 50, "label": "Insufficient data", "evidence": []}

        total_views = sum(view_counts)
        total_comments = sum(comment_counts)

        comment_rate = total_comments / total_views if total_views > 0 else 0

        if comment_rate > 0.02:
            score = 85
            label = "High response"
        elif comment_rate > 0.01:
            score = 65
            label = "Moderate response"
        elif comment_rate > 0.005:
            score = 45
            label = "Low response"
        else:
            score = 25
            label = "Very low response"

        evidence = [
            f"Comment/view ratio: {comment_rate*100:.2f}% ({total_comments:,} comments / {total_views:,} views)",
        ]
        return {"score": round(score), "label": label, "evidence": evidence}

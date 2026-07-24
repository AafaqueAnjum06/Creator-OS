import statistics
from collections import defaultdict
from datetime import datetime, timezone
from typing import Any

from sqlalchemy.orm import Session

from app.core.logger import logger
from app.models.channel import Channel
from app.models.video import Video
from app.models.video_analytics import VideoAnalytics
from app.models.video_intelligence import VideoIntelligence
from app.models.video_transcript_intelligence import VideoTranscriptIntelligence
from app.models.creator_features import CreatorFeatures
from app.models.creator_knowledge_node import CreatorKnowledgeNode
from app.repositories.creator_decision_scores_repository import CreatorDecisionScoresRepository
from app.services.evidence_engine_service import EvidenceEngineService
from app.services.decision_engine_service import DecisionEngineService


IDEA_CATEGORIES = {
    "tutorial": {
        "hooks": ["problem-solution", "promise", "curiosity-gap"],
        "thumbnails": ["result-showcase", "step-preview", "before-after"],
        "best_duration": "long",
    },
    "review": {
        "hooks": ["comparison", "opinion", "surprise"],
        "thumbnails": ["comparison-split", "rating-showcase", "face-expression"],
        "best_duration": "medium",
    },
    "case_study": {
        "hooks": ["storytelling", "result-reveal", "problem-solution"],
        "thumbnails": ["result-showcase", "data-visualization", "before-after"],
        "best_duration": "long",
    },
    "list": {
        "hooks": ["curiosity-gap", "promise", "number-preview"],
        "thumbnails": ["numbered-list", "collage", "face-expression"],
        "best_duration": "medium",
    },
    "comparison": {
        "hooks": ["comparison", "opinion", "curiosity-gap"],
        "thumbnails": ["comparison-split", "vs-showcase", "face-expression"],
        "best_duration": "medium",
    },
    "vlog": {
        "hooks": ["storytelling", "anticipation", "curiosity-gap"],
        "thumbnails": ["candid-moment", "location-showcase", "face-expression"],
        "best_duration": "medium",
    },
}


class IdeasEngineService:

    @staticmethod
    def generate_ideas(
        db: Session,
        creator_id: int,
        max_ideas: int = 5,
    ) -> list[dict]:
        scores_record = CreatorDecisionScoresRepository.get_by_creator_id(db, creator_id)
        if not scores_record:
            DecisionEngineService.compute_all_scores(db, creator_id)
            scores_record = CreatorDecisionScoresRepository.get_by_creator_id(db, creator_id)

        if not scores_record:
            return []

        scores = scores_record.scores or {}
        features = IdeasEngineService._get_features(db, creator_id)
        top_intelligence = IdeasEngineService._get_top_intelligence(db, creator_id)
        recent_videos = IdeasEngineService._get_recent_videos(db, creator_id)
        baseline = EvidenceEngineService.get_baseline_metrics(db, creator_id)

        ideas = []

        ideas.extend(
            IdeasEngineService._topic_ideas(db, creator_id, scores, features, top_intelligence, recent_videos, baseline)
        )
        ideas.extend(
            IdeasEngineService._format_ideas(db, creator_id, scores, features, top_intelligence, recent_videos, baseline)
        )
        ideas.extend(
            IdeasEngineService._series_ideas(db, creator_id, scores, features, top_intelligence, recent_videos, baseline)
        )
        ideas.extend(
            IdeasEngineService._expansion_ideas(db, creator_id, scores, features, top_intelligence, recent_videos, baseline)
        )

        ideas.sort(key=lambda x: x.get("priority_score", 0), reverse=True)

        for idea in ideas:
            IdeasEngineService._enrich_idea(idea, recent_videos, baseline, features)

        return ideas[:max_ideas]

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
            "niche": features.niche or "content creation",
            "avg_views": features.avg_views or 0,
            "best_topics": features.best_topics or [],
            "content_style": features.content_style or "",
        }

    @staticmethod
    def _get_top_intelligence(db: Session, creator_id: int) -> list[dict]:
        records = (
            db.query(VideoIntelligence)
            .filter(VideoIntelligence.user_id == creator_id)
            .limit(100)
            .all()
        )
        results = []
        for r in records:
            video = db.query(Video).filter(Video.id == r.video_id).first()
            analytics = (
                db.query(VideoAnalytics)
                .filter(VideoAnalytics.video_id == r.video_id)
                .first()
            )
            results.append({
                "video_id": r.video_id,
                "title": video.title if video else "",
                "views": analytics.views if analytics else 0,
                "topic": r.topic or "",
                "content_format": r.content_format or "",
                "style": r.style or "",
                "hook_type": r.hook_type or "",
                "difficulty_level": r.difficulty_level or "",
                "target_audience": r.target_audience or "",
                "keywords": r.keywords or [],
            })
        return results

    @staticmethod
    def _get_recent_videos(db: Session, creator_id: int) -> list[dict]:
        videos = (
            db.query(Video)
            .join(Video.channel).filter(Channel.user_id == creator_id)
            .order_by(Video.published_at.desc())
            .limit(20)
            .all()
        )
        results = []
        for v in videos:
            analytics = (
                db.query(VideoAnalytics)
                .filter(VideoAnalytics.video_id == v.id)
                .first()
            )
            results.append({
                "id": v.id,
                "title": v.title or "",
                "published_at": v.published_at,
                "views": analytics.views if analytics else 0,
                "likes": analytics.likes if analytics else 0,
                "comments": analytics.comments if analytics else 0,
                "duration": v.duration or 0,
            })
        return results

    @staticmethod
    def _topic_ideas(
        db: Session,
        creator_id: int,
        scores: dict,
        features: dict,
        intelligence: list[dict],
        recent_videos: list[dict],
        baseline: dict,
    ) -> list[dict]:
        ideas = []
        topic_opp = scores.get("topic_opportunity", {})
        if not isinstance(topic_opp, dict):
            return ideas

        opportunities = topic_opp.get("top_opportunities", [])
        for opp in opportunities[:2]:
            topic = opp.get("topic", "")
            opp_score = opp.get("score", 0)
            if opp_score < 0.4:
                continue

            niche = features.get("niche", "content creation")
            video_count = opp.get("video_count", 0)
            series_number = video_count + 1

            working_titles = [
                f"{topic}: The Complete Guide for {niche} Beginners",
                f"{topic} Secrets Most Creators Miss",
                f"Master {topic} in 2025: Step-by-Step",
                f"I Tried Every {topic} Approach — Here's What Worked",
                f"{topic} for {niche}: What I Learned From {video_count} Videos",
            ]

            hook_styles = ["problem-solution", "curiosity-gap", "promise"]

            thumbnail_concepts = [
                f"Result showcase: {topic} mastery result",
                f"Before/after: {topic} transformation",
                f"Face expression + {topic} text overlay",
            ]

            ideas.append({
                "idea_type": "topic_deep_dive",
                "working_title": working_titles[0],
                "alternative_titles": working_titles[1:3],
                "suggested_hook": hook_styles[0],
                "opening_angle": f"Start with the biggest {topic} mistake most creators make",
                "thumbnail_concept": thumbnail_concepts[0],
                "target_audience": f"{niche} creators who want to improve their {topic}",
                "reasoning": (
                    f"Topic '{topic}' scores {opp_score:.0%} opportunity — "
                    f"your videos average {opp.get('avg_views', 0)} views "
                    f"({opp.get('vs_average', 1):.1f}x channel average). "
                    f"You have {video_count} existing videos on this topic."
                ),
                "supporting_videos": EvidenceEngineService.get_evidence_for_topic(db, creator_id, topic, limit=3),
                "related_successful_uploads": EvidenceEngineService.get_top_performers(db, creator_id, limit=3),
                "difficulty": "intermediate" if video_count > 3 else "beginner",
                "estimated_ctr": 0.08,
                "estimated_retention": 0.45,
                "estimated_subscriber_gain": max(int(baseline.get("avg_views", 0) * 0.02), 10),
                "estimated_revenue_impact": 0.0,
                "confidence": opp_score,
                "priority_score": opp_score * 0.9,
                "publishing_window": "next 2 weeks",
                "series_potential": video_count >= 2,
                "follow_up_ideas": [
                    f"{topic} Advanced Techniques",
                    f"{topic} Mistakes to Avoid",
                    f"{topic} Tools and Resources",
                ],
                "why_fits_creator": f"Topic '{topic}' is already proven with your audience",
            })

        return ideas

    @staticmethod
    def _format_ideas(
        db: Session,
        creator_id: int,
        scores: dict,
        features: dict,
        intelligence: list[dict],
        recent_videos: list[dict],
        baseline: dict,
    ) -> list[dict]:
        ideas = []
        gap = scores.get("content_gap", {})
        if not isinstance(gap, dict):
            return ideas

        missing = (gap.get("gaps", {}) or {}).get("missing_formats", [])
        niche = features.get("niche", "content creation")

        best_topic = ""
        topic_opp = scores.get("topic_opportunity", {})
        if isinstance(topic_opp, dict):
            opps = topic_opp.get("top_opportunities", [])
            if opps:
                best_topic = opps[0].get("topic", "")

        for fmt in missing[:1]:
            fmt_info = IDEA_CATEGORIES.get(fmt, {})
            hooks = fmt_info.get("hooks", ["curiosity-gap"])
            thumbnails = fmt_info.get("thumbnails", ["face-expression"])

            topic_for_idea = best_topic or niche

            working_titles = [
                f"{topic_for_idea} {fmt.replace('_', ' ').title()}",
                f"I Compared All {topic_for_idea} Options — Here's the Best",
                f"Top 5 {topic_for_idea} Strategies That Actually Work",
            ]

            if fmt == "comparison":
                working_titles = [
                    f"{topic_for_idea} vs Traditional Methods: Which Wins?",
                    f"{topic_for_idea} A vs B: The Surprising Winner",
                    f"I Tested Every {topic_for_idea} Approach",
                ]

            ideas.append({
                "idea_type": f"new_format_{fmt}",
                "working_title": working_titles[0],
                "alternative_titles": working_titles[1:],
                "suggested_hook": hooks[0],
                "opening_angle": f"Hook with a surprising {topic_for_idea} insight",
                "thumbnail_concept": thumbnails[0],
                "target_audience": f"{niche} audience interested in {topic_for_idea}",
                "reasoning": (
                    f"Content gap analysis shows '{fmt}' format is untried. "
                    f"Experimenting with new formats can reach new audience segments."
                ),
                "supporting_videos": [],
                "related_successful_uploads": EvidenceEngineService.get_top_performers(db, creator_id, limit=3),
                "difficulty": "moderate",
                "estimated_ctr": 0.06,
                "estimated_retention": 0.40,
                "estimated_subscriber_gain": max(int(baseline.get("avg_views", 0) * 0.015), 5),
                "estimated_revenue_impact": 0.0,
                "confidence": 0.5,
                "priority_score": 0.5,
                "publishing_window": "next 4 weeks",
                "series_potential": False,
                "follow_up_ideas": [f"More {fmt} content if this performs well"],
                "why_fits_creator": f"New format leverages existing {topic_for_idea} expertise",
            })

        return ideas

    @staticmethod
    def _series_ideas(
        db: Session,
        creator_id: int,
        scores: dict,
        features: dict,
        intelligence: list[dict],
        recent_videos: list[dict],
        baseline: dict,
    ) -> list[dict]:
        ideas = []
        series = scores.get("series_opportunity", {})
        if not isinstance(series, dict):
            return ideas

        candidates = series.get("series_candidates", [])
        for cand in candidates[:2]:
            topic = cand.get("topic", "")
            existing = cand.get("existing_videos", 0)
            readiness = cand.get("series_readiness", 0)

            if readiness < 0.5:
                continue

            working_titles = [
                f"{topic} Masterclass: Complete Series",
                f"{topic} From Zero to Hero — Full Course",
                f"The Ultimate {topic} Guide: Part 1",
            ]

            ideas.append({
                "idea_type": "series_launch",
                "working_title": working_titles[0],
                "alternative_titles": working_titles[1:],
                "suggested_hook": "promise",
                "opening_angle": f"Promise to transform their {topic} understanding",
                "thumbnail_concept": f"Series branding with {topic} visual",
                "target_audience": f"Creators interested in mastering {topic}",
                "reasoning": (
                    f"You have {existing} videos on '{topic}' — enough for a series. "
                    f"Series readiness: {readiness:.0%}. "
                    f"A structured series increases watch time and playlist views."
                ),
                "supporting_videos": EvidenceEngineService.get_evidence_for_topic(db, creator_id, topic, limit=3),
                "related_successful_uploads": EvidenceEngineService.get_top_performers(db, creator_id, limit=3),
                "difficulty": "advanced",
                "estimated_ctr": 0.07,
                "estimated_retention": 0.50,
                "estimated_subscriber_gain": max(int(baseline.get("avg_views", 0) * 0.03), 20),
                "estimated_revenue_impact": 0.0,
                "confidence": readiness,
                "priority_score": readiness * 0.8,
                "publishing_window": "next 4-8 weeks",
                "series_potential": True,
                "follow_up_ideas": [
                    f"{topic} Part 2: Advanced",
                    f"{topic} Part 3: Expert Tips",
                    f"{topic} Case Studies",
                ],
                "why_fits_creator": f"You already have {existing} videos on {topic}",
            })

        return ideas

    @staticmethod
    def _expansion_ideas(
        db: Session,
        creator_id: int,
        scores: dict,
        features: dict,
        intelligence: list[dict],
        recent_videos: list[dict],
        baseline: dict,
    ) -> list[dict]:
        ideas = []
        expansion = scores.get("audience_expansion", {})
        if not isinstance(expansion, dict):
            return ideas

        expansion_score = expansion.get("score", 0)
        if expansion_score < 0.3:
            return ideas

        segments = expansion.get("audience_segments", [])
        difficulties = expansion.get("difficulty_levels", [])
        niche = features.get("niche", "content creation")

        target_segment = "broader audience"
        if segments:
            target_segment = segments[0]

        target_diff = "beginner"
        if "beginner" in difficulties and "intermediate" not in difficulties:
            target_diff = "intermediate"
        elif "intermediate" in difficulties and "advanced" not in difficulties:
            target_diff = "advanced"
        elif "advanced" in difficulties:
            target_diff = "beginner"

        working_titles = [
            f"{niche} for {target_diff.title()}s: Getting Started",
            f"You Don't Need Experience to Start {niche}",
            f"{niche} Simplified: A {target_diff.title()}'s Guide",
        ]

        ideas.append({
            "idea_type": "audience_expansion",
            "working_title": working_titles[0],
            "alternative_titles": working_titles[1:],
            "suggested_hook": "problem-solution",
            "opening_angle": f"Acknowledge the pain point of starting {niche} as a {target_diff}",
            "thumbnail_concept": f"'{target_diff.title()}-friendly' messaging",
            "target_audience": f"{target_diff.title()}s in {niche}",
            "reasoning": (
                f"Audience expansion score: {expansion_score:.0%}. "
                f"Current segments: {', '.join(segments[:3]) if segments else niche}. "
                f"Creating {target_diff}-level content opens a new audience segment."
            ),
            "supporting_videos": [],
            "related_successful_uploads": EvidenceEngineService.get_top_performers(db, creator_id, limit=3),
            "difficulty": "beginner" if target_diff == "advanced" else target_diff,
            "estimated_ctr": 0.07,
            "estimated_retention": 0.40,
            "estimated_subscriber_gain": max(int(baseline.get("avg_views", 0) * 0.025), 15),
            "estimated_revenue_impact": 0.0,
            "confidence": expansion_score,
            "priority_score": expansion_score * 0.7,
            "publishing_window": "next 2-4 weeks",
            "series_potential": True,
            "follow_up_ideas": [
                f"More content targeting {target_diff}s",
                f"Bridge content connecting {target_diff} to advanced topics",
            ],
            "why_fits_creator": f"Expanding to {target_diff}s diversifies audience",
        })

        return ideas

    @staticmethod
    def _enrich_idea(
        idea: dict,
        recent_videos: list[dict],
        baseline: dict,
        features: dict,
    ):
        if recent_videos:
            recent_views = [v["views"] for v in recent_videos if v["views"] > 0]
            if recent_views:
                median_recent = statistics.median(recent_views)
            else:
                median_recent = baseline.get("avg_views", 1000)
        else:
            median_recent = 1000

        idea["estimated_views"] = int(median_recent * idea.get("confidence", 0.5) * 1.2)
        idea["estimated_views_range"] = {
            "low": int(median_recent * 0.5),
            "expected": int(median_recent * 1.0),
            "high": int(median_recent * 2.0),
        }

        idea["estimated_revenue_impact"] = round(
            idea["estimated_views"] / 1000 * 1.0, 2
        )

        niche = features.get("niche", "content")
        idea["tags"] = [
            idea.get("working_title", "").lower().replace(" ", ""),
            niche.lower().replace(" ", ""),
            idea.get("idea_type", ""),
        ]

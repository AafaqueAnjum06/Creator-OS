import statistics
from collections import Counter, defaultdict
from datetime import datetime, timezone
from typing import Any

from sqlalchemy.orm import Session

from app.core.logger import logger
from app.models.channel import Channel
from app.models.video import Video
from app.models.video_analytics import VideoAnalytics
from app.repositories.creator_dna_repository import CreatorDNARepository
from app.services.intelligence_v2.feature_store_service import FeatureStoreService

DNA_VERSION = "2.1"
DNA_MODULES = frozenset({
    "communication", "teaching", "editing", "storytelling",
    "audience", "growth", "experimentation", "business",
    "authority", "brand", "psychology", "consistency",
    "learning", "decision",
})


class CreatorDNAV2Service:

    @staticmethod
    def compute_dna(
        db: Session,
        creator_id: int,
        pipeline_execution_id: int | None = None,
    ) -> dict:
        channels = db.query(Channel).filter(Channel.user_id == creator_id).all()
        if not channels:
            return CreatorDNAV2Service._empty_dna()

        channel_ids = [c.id for c in channels]
        videos = CreatorDNAV2Service._get_videos(db, channel_ids)
        if not videos:
            return CreatorDNAV2Service._empty_dna()

        existing = CreatorDNARepository.get_by_user_id(db, creator_id)
        previous_dna = existing.dna_data if existing else None

        dna = {
            "communication": CreatorDNAV2Service._compute_communication_dna(videos),
            "teaching": CreatorDNAV2Service._compute_teaching_dna(videos),
            "editing": CreatorDNAV2Service._compute_editing_dna(videos),
            "storytelling": CreatorDNAV2Service._compute_storytelling_dna(videos),
            "audience": CreatorDNAV2Service._compute_audience_dna(videos),
            "growth": CreatorDNAV2Service._compute_growth_dna(videos),
            "experimentation": CreatorDNAV2Service._compute_experimentation_dna(videos),
            "business": CreatorDNAV2Service._compute_business_dna(videos),
            "authority": CreatorDNAV2Service._compute_authority_dna(videos),
            "brand": CreatorDNAV2Service._compute_brand_dna(videos),
            "psychology": CreatorDNAV2Service._compute_psychology_dna(videos),
            "consistency": CreatorDNAV2Service._compute_consistency_dna(videos),
            "learning": CreatorDNAV2Service._compute_learning_dna(videos),
            "decision": CreatorDNAV2Service._compute_decision_dna(videos),
        }

        for module_name, module_data in dna.items():
            for trait_name, trait_data in module_data.items():
                if isinstance(trait_data, dict) and "score" in trait_data:
                    trait_data["last_updated"] = datetime.now(timezone.utc).isoformat()
                    trait_data["version"] = DNA_VERSION
                    if previous_dna:
                        prev_module = previous_dna.get(module_name, {})
                        prev_trait = prev_module.get(trait_name, {})
                        if isinstance(prev_trait, dict):
                            prev_score = prev_trait.get("score", trait_data["score"])
                            trait_data["previous_score"] = prev_score
                            trait_data["score_change"] = round(trait_data["score"] - prev_score, 3)
                            trait_data["trend"] = (
                                "improving" if trait_data["score_change"] > 5 else
                                "declining" if trait_data["score_change"] < -5 else "stable"
                            )

        dna["version"] = DNA_VERSION
        dna["video_count"] = len(videos)
        dna["computed_at"] = datetime.now(timezone.utc).isoformat()

        CreatorDNARepository.upsert(db, user_id=creator_id, dna_data=dna)

        CreatorDNAV2Service._persist_dna_features(
            db=db,
            creator_id=creator_id,
            dna=dna,
            pipeline_execution_id=pipeline_execution_id,
        )

        trait_count = sum(
            1 for m in dna.values() if isinstance(m, dict)
            for t in m.values() if isinstance(t, dict) and "score" in t
        )
        logger.info("DNAV2: computed %d traits across %d modules for creator_id=%d", trait_count, len(DNA_MODULES), creator_id)
        return dna

    @staticmethod
    def _persist_dna_features(
        db: Session,
        creator_id: int,
        dna: dict,
        pipeline_execution_id: int | None = None,
    ) -> None:
        for module_name in DNA_MODULES:
            module_data = dna.get(module_name, {})
            FeatureStoreService.store_feature(
                db=db,
                creator_id=creator_id,
                feature_name=f"dna_module_{module_name}",
                feature_category="creator_dna",
                value=module_data,
                confidence=min(
                    (t.get("confidence", 0.5) for t in module_data.values() if isinstance(t, dict)),
                    default=0.5,
                ),
                data_source="creator_dna_v2_service",
                algorithm_version=DNA_VERSION,
                pipeline_execution_id=pipeline_execution_id,
                metadata={"module": module_name, "trait_count": len(module_data)},
            )

            for trait_name, trait_data in module_data.items():
                if isinstance(trait_data, dict) and "score" in trait_data:
                    FeatureStoreService.store_feature(
                        db=db,
                        creator_id=creator_id,
                        feature_name=f"dna_trait_{module_name}_{trait_name}",
                        feature_category="creator_dna_trait",
                        value=trait_data["score"],
                        confidence=trait_data.get("confidence", 0.5),
                        data_source="creator_dna_v2_service",
                        algorithm_version=DNA_VERSION,
                        pipeline_execution_id=pipeline_execution_id,
                        metadata={
                            "module": module_name,
                            "trait": trait_name,
                            "label": trait_data.get("label"),
                            "trend": trait_data.get("trend"),
                        },
                    )

    @staticmethod
    def get_dna_snapshot(
        db: Session,
        creator_id: int,
        execution_id: int | None = None,
    ) -> dict | None:
        if execution_id:
            records = FeatureStoreService.get_history(
                db=db,
                creator_id=creator_id,
                feature_name="dna_module_communication",
                limit=1000,
            )
            target_records = [r for r in records if r.get("pipeline_execution_id") == execution_id]
            if not target_records:
                return None
            snapshot = {"version": DNA_VERSION, "execution_id": execution_id}
            for feat in ["communication", "teaching", "editing", "storytelling", "audience",
                         "growth", "experimentation", "business", "authority", "brand",
                         "psychology", "consistency", "learning", "decision"]:
                feat_name = f"dna_module_{feat}"
                for r in records if target_records else []:
                    if r.get("feature_name") == feat_name and r.get("pipeline_execution_id") == execution_id:
                        snapshot[feat] = r.get("value")
                        break
            return snapshot if any(k != "version" and k != "execution_id" for k in snapshot) else None

        latest_modules = {}
        for module_name in DNA_MODULES:
            record = FeatureStoreService.get_latest(db, creator_id, f"dna_module_{module_name}")
            if record:
                latest_modules[module_name] = record.get("value")
        if not latest_modules:
            return None
        snapshot = {"version": DNA_VERSION}
        snapshot.update(latest_modules)
        return snapshot

    @staticmethod
    def get_dna_history(
        db: Session,
        creator_id: int,
        module_name: str | None = None,
        limit: int = 10,
    ) -> list[dict]:
        if module_name:
            return FeatureStoreService.get_history(
                db=db, creator_id=creator_id,
                feature_name=f"dna_module_{module_name}",
                limit=limit,
            )
        history = []
        for mn in sorted(DNA_MODULES):
            records = FeatureStoreService.get_history(
                db=db, creator_id=creator_id,
                feature_name=f"dna_module_{mn}",
                limit=limit,
            )
            for r in records:
                r["_module"] = mn
                history.append(r)
        history.sort(key=lambda x: x.get("computed_at", ""), reverse=True)
        return history[:limit]

    @staticmethod
    def diff_dna(snapshot_a: dict, snapshot_b: dict) -> dict:
        diffs = {}
        modules_a = {k: v for k, v in snapshot_a.items() if isinstance(v, dict)}
        modules_b = {k: v for k, v in snapshot_b.items() if isinstance(v, dict)}
        all_modules = set(modules_a.keys()) | set(modules_b.keys())
        for mod in sorted(all_modules):
            traits_a = modules_a.get(mod, {})
            traits_b = modules_b.get(mod, {})
            all_traits = set(traits_a.keys()) | set(traits_b.keys())
            trait_diffs = {}
            for trait in sorted(all_traits):
                ta = traits_a.get(trait, {})
                tb = traits_b.get(trait, {})
                score_a = ta.get("score") if isinstance(ta, dict) else None
                score_b = tb.get("score") if isinstance(tb, dict) else None
                if score_a != score_b and score_a is not None and score_b is not None:
                    trait_diffs[trait] = {
                        "from": score_a,
                        "to": score_b,
                        "change": round(score_b - score_a, 3),
                    }
            if trait_diffs:
                diffs[mod] = trait_diffs
        return {
            "changed_modules": len(diffs),
            "total_changes": sum(len(v) for v in diffs.values()),
            "details": diffs,
        }

    @staticmethod
    def _empty_dna() -> dict:
        def empty_trait():
            return {"score": 50, "label": "Insufficient data", "confidence": 0.0, "historical_trend": "stable", "supporting_evidence": [], "last_updated": None, "version": DNA_VERSION}

        return {
            module: {
                f"{module}_awareness": empty_trait(),
                f"{module}_effectiveness": empty_trait(),
            }
            for module in DNA_MODULES
        }

    @staticmethod
    def _get_videos(db: Session, channel_ids: list[int]):
        return (
            db.query(
                Video.id, Video.title, Video.duration, Video.published_at,
                VideoAnalytics.views, VideoAnalytics.likes, VideoAnalytics.comments,
            )
            .outerjoin(VideoAnalytics, Video.id == VideoAnalytics.video_id)
            .filter(Video.channel_id.in_(channel_ids))
            .order_by(Video.published_at.asc())
            .all()
        )

    @staticmethod
    def _score_label(score: int, thresholds: list[tuple[int, str, str]]) -> tuple[int, str]:
        for threshold, label, _ in thresholds:
            if score >= threshold:
                return score, label
        return thresholds[-1][0], thresholds[-1][1]

    @staticmethod
    def _compute_communication_dna(videos: list) -> dict:
        title_lengths = [len(v.title) for v in videos if v.title]
        if len(title_lengths) < 3:
            return {"clarity": {"score": 50, "label": "Insufficient data", "confidence": 0.0, "supporting_evidence": []}, "conciseness": {"score": 50, "label": "Insufficient data", "confidence": 0.0, "supporting_evidence": []}}

        avg_length = statistics.mean(title_lengths)
        clarity = 85 if avg_length < 60 else 65 if avg_length < 100 else 40
        conciseness = 80 if avg_length < 50 else 60 if avg_length < 80 else 35
        evidence_title = f"Average title length: {avg_length:.0f} chars across {len(title_lengths)} videos"
        return {
            "clarity": {"score": clarity, "label": "Clear" if clarity > 60 else "Verbose", "confidence": round(min(0.5 + len(title_lengths) * 0.02, 0.9), 3), "supporting_evidence": [evidence_title]},
            "conciseness": {"score": conciseness, "label": "Concise" if conciseness > 60 else "Wordy", "confidence": round(min(0.5 + len(title_lengths) * 0.02, 0.9), 3), "supporting_evidence": [evidence_title]},
        }

    @staticmethod
    def _compute_teaching_dna(videos: list) -> dict:
        durations = [v.duration for v in videos if v.duration and v.duration > 0]
        if not durations:
            return {"depth": {"score": 50, "label": "Insufficient data", "confidence": 0.0, "supporting_evidence": []}, "structure": {"score": 50, "label": "Insufficient data", "confidence": 0.0, "supporting_evidence": []}}

        avg_dur = statistics.mean(durations)
        depth = 80 if avg_dur >= 600 else 60 if avg_dur >= 300 else 35
        cv = statistics.stdev(durations) / avg_dur if avg_dur > 0 and len(durations) > 1 else 0
        structure = 80 if cv < 0.3 else 55 if cv < 0.6 else 30
        return {
            "depth": {"score": depth, "label": "In-depth" if depth > 60 else "Surface-level", "confidence": round(min(0.5 + len(durations) * 0.02, 0.9), 3), "supporting_evidence": [f"Average duration: {avg_dur/60:.1f} min"]},
            "structure": {"score": structure, "label": "Structured" if structure > 60 else "Variable", "confidence": round(min(0.5 + len(durations) * 0.02, 0.9), 3), "supporting_evidence": [f"Duration CV: {cv:.2f}"]},
        }

    @staticmethod
    def _compute_editing_dna(videos: list) -> dict:
        views_list = [v.views for v in videos if v.views > 0]
        if len(views_list) < 3:
            return {"pace": {"score": 50, "label": "Insufficient data", "confidence": 0.0, "supporting_evidence": []}, "retention": {"score": 50, "label": "Insufficient data", "confidence": 0.0, "supporting_evidence": []}}

        durations = [v.duration for v in videos if v.duration > 0]
        avg_dur = statistics.mean(durations) if durations else 1
        views_per_min = [v.views / (v.duration / 60) for v in videos if v.duration > 0 and v.views > 0]
        avg_vpm = statistics.mean(views_per_min) if views_per_min else 0
        pace = 80 if avg_vpm > 100 else 55 if avg_vpm > 30 else 30
        like_rates = [v.likes / v.views for v in videos if v.views > 0]
        avg_lr = statistics.mean(like_rates) if like_rates else 0
        retention = 80 if avg_lr > 0.08 else 55 if avg_lr > 0.04 else 30
        return {
            "pace": {"score": pace, "label": "Fast-paced" if pace > 60 else "Slow-paced", "confidence": round(min(0.5 + len(views_per_min) * 0.02, 0.9), 3), "supporting_evidence": [f"Avg views/min: {avg_vpm:.0f}"]},
            "retention": {"score": retention, "label": "High retention" if retention > 60 else "Low retention", "confidence": round(min(0.5 + len(like_rates) * 0.02, 0.9), 3), "supporting_evidence": [f"Avg like rate: {avg_lr:.2%}"]},
        }

    @staticmethod
    def _compute_storytelling_dna(videos: list) -> dict:
        titles = [v.title for v in videos if v.title]
        if not titles:
            return {"hook_quality": {"score": 50, "label": "Insufficient data", "confidence": 0.0, "supporting_evidence": []}, "narrative": {"score": 50, "label": "Insufficient data", "confidence": 0.0, "supporting_evidence": []}}

        question_titles = sum(1 for t in titles if "?" in t)
        hook_ratio = question_titles / len(titles)
        hook_quality = 80 if hook_ratio > 0.3 else 55 if hook_ratio > 0.1 else 35
        exclamation_titles = sum(1 for t in titles if "!" in t)
        narrative = 75 if exclamation_titles > len(titles) * 0.1 else 50 if hook_ratio > 0.1 else 35
        return {
            "hook_quality": {"score": hook_quality, "label": "Strong hooker" if hook_quality > 60 else "Weak hooker", "confidence": round(min(0.5 + len(titles) * 0.02, 0.9), 3), "supporting_evidence": [f"{hook_ratio:.0%} titles use questions"]},
            "narrative": {"score": narrative, "label": "Story-driven" if narrative > 60 else "Factual", "confidence": round(min(0.5 + len(titles) * 0.02, 0.9), 3), "supporting_evidence": [f"{exclamation_titles} titles use exclamation"]},
        }

    @staticmethod
    def _compute_audience_dna(videos: list) -> dict:
        views_list = [v.views for v in videos if v.views > 0]
        if not views_list:
            return {"engagement": {"score": 50, "label": "Insufficient data", "confidence": 0.0, "supporting_evidence": []}, "loyalty": {"score": 50, "label": "Insufficient data", "confidence": 0.0, "supporting_evidence": []}}

        total_views = sum(views_list)
        total_likes = sum(v.likes for v in videos)
        total_comments = sum(v.comments for v in videos)
        like_rate = total_likes / max(total_views, 1)
        comment_rate = total_comments / max(total_views, 1)
        engagement_score = 85 if like_rate > 0.08 else 65 if like_rate > 0.04 else 40
        loyalty_score = 80 if comment_rate > 0.02 else 55 if comment_rate > 0.01 else 30
        return {
            "engagement": {"score": engagement_score, "label": "Engaging" if engagement_score > 60 else "Low engagement", "confidence": round(min(0.5 + len(videos) * 0.02, 0.9), 3), "supporting_evidence": [f"Like rate: {like_rate:.2%}"]},
            "loyalty": {"score": loyalty_score, "label": "Loyal" if loyalty_score > 60 else "Browse-based", "confidence": round(min(0.5 + len(videos) * 0.02, 0.9), 3), "supporting_evidence": [f"Comment rate: {comment_rate:.2%}"]},
        }

    @staticmethod
    def _compute_growth_dna(videos: list) -> dict:
        if len(videos) < 4:
            return {"momentum": {"score": 50, "label": "Insufficient data", "confidence": 0.0, "supporting_evidence": []}, "scalability": {"score": 50, "label": "Insufficient data", "confidence": 0.0, "supporting_evidence": []}}

        half = len(videos) // 2
        recent_avg = statistics.mean(v.views for v in videos[-half:]) if half > 0 else 0
        older_avg = statistics.mean(v.views for v in videos[:half]) if half > 0 else 1
        ratio = recent_avg / max(older_avg, 1)
        momentum = 90 if ratio > 1.5 else 75 if ratio > 1.2 else 55 if ratio > 0.8 else 35

        views_list = [v.views for v in videos if v.views > 0]
        if len(views_list) >= 5:
            cv = statistics.stdev(views_list) / max(statistics.mean(views_list), 1)
            scalability = 80 if cv < 0.5 else 55 if cv < 0.8 else 30
        else:
            scalability = 50
        return {
            "momentum": {"score": momentum, "label": "Accelerating" if momentum > 60 else "Decelerating", "confidence": round(min(0.5 + len(videos) * 0.02, 0.9), 3), "supporting_evidence": [f"Recent/older ratio: {ratio:.2f}x"]},
            "scalability": {"score": scalability, "label": "Scalable" if scalability > 60 else "Unpredictable", "confidence": round(min(0.5 + len(videos) * 0.02, 0.9), 3), "supporting_evidence": [f"View CV: {cv:.2f}" if scalability != 50 else "Insufficient data"]},
        }

    @staticmethod
    def _compute_experimentation_dna(videos: list) -> dict:
        word_counter = Counter()
        for v in videos:
            if v.title:
                word_counter.update(w.lower() for w in v.title.split() if len(w) > 2)
        topic_count = len(word_counter)
        durations_set = len(set(v.duration // 60 for v in videos if v.duration > 0))
        risk = 80 if topic_count > 30 else 60 if topic_count > 15 else 35
        variety = 75 if durations_set >= 4 else 55 if durations_set >= 2 else 30
        return {
            "risk_tolerance": {"score": risk, "label": "High risk" if risk > 60 else "Low risk", "confidence": round(min(0.5 + len(videos) * 0.02, 0.9), 3), "supporting_evidence": [f"Unique topics: {topic_count}"]},
            "format_variety": {"score": variety, "label": "Varied" if variety > 60 else "Formulaic", "confidence": round(min(0.5 + len(videos) * 0.02, 0.9), 3), "supporting_evidence": [f"Duration buckets: {durations_set}"]},
        }

    @staticmethod
    def _compute_business_dna(videos: list) -> dict:
        long_form = [v for v in videos if v.duration and v.duration >= 480]
        monetizable = len(long_form)
        total_views = sum(v.views for v in long_form) if long_form else 0
        revenue_awareness = 80 if monetizable > 10 else 55 if monetizable > 3 else 30
        revenue_efficiency = 75 if total_views > 100000 else 55 if total_views > 10000 else 35
        return {
            "revenue_awareness": {"score": revenue_awareness, "label": "Monetization-aware" if revenue_awareness > 60 else "Growth-focused", "confidence": round(min(0.5 + len(videos) * 0.02, 0.9), 3), "supporting_evidence": [f"{monetizable} monetizable videos"]},
            "revenue_efficiency": {"score": revenue_efficiency, "label": "High RPM" if revenue_efficiency > 60 else "Building audience", "confidence": round(min(0.5 + len(videos) * 0.02, 0.9), 3), "supporting_evidence": [f"Total monetizable views: {total_views:,}"]},
        }

    @staticmethod
    def _compute_authority_dna(videos: list) -> dict:
        word_views = defaultdict(lambda: {"views": 0, "count": 0})
        for v in videos:
            if v.title:
                words = set(w.lower() for w in v.title.split() if len(w) > 2)
                for w in words:
                    word_views[w]["views"] += v.views
                    word_views[w]["count"] += 1
        repeated = {w: d for w, d in word_views.items() if d["count"] >= 3}
        if not repeated:
            return {"expertise_depth": {"score": 40, "label": "Generalist", "confidence": 0.5, "supporting_evidence": ["No topic covered 3+ times"]}, "niche_dominance": {"score": 35, "label": "Exploratory", "confidence": 0.5, "supporting_evidence": ["Broad topic range"]}}

        coverage = len(repeated)
        avg_views_repeated = statistics.mean(d["views"] for d in repeated.values())
        all_views = [v.views for v in videos if v.views > 0]
        overall_avg = statistics.mean(all_views) if all_views else 1
        premium = avg_views_repeated / max(overall_avg, 1)
        depth = 85 if premium > 1.3 and coverage >= 3 else 65 if premium > 1.1 else 45
        dominance = 75 if coverage >= 5 else 55 if coverage >= 3 else 35
        return {
            "expertise_depth": {"score": depth, "label": "Deep expertise" if depth > 60 else "Building authority", "confidence": round(min(0.5 + len(videos) * 0.02, 0.9), 3), "supporting_evidence": [f"{coverage} repeated topics, {premium:.2f}x authority premium"]},
            "niche_dominance": {"score": dominance, "label": "Niche leader" if dominance > 60 else "Niche explorer", "confidence": round(min(0.5 + len(videos) * 0.02, 0.9), 3), "supporting_evidence": [f"{coverage} topics covered 3+ times"]},
        }

    @staticmethod
    def _compute_brand_dna(videos: list) -> dict:
        titles = [v.title for v in videos if v.title]
        if not titles:
            return {"voice_consistency": {"score": 50, "label": "Insufficient data", "confidence": 0.0, "supporting_evidence": []}, "visual_identity": {"score": 50, "label": "Insufficient data", "confidence": 0.0, "supporting_evidence": []}}
        title_words = [w for t in titles for w in t.lower().split() if len(w) > 2]
        if not title_words:
            return {"voice_consistency": {"score": 50, "label": "Insufficient data", "confidence": 0.0, "supporting_evidence": []}, "visual_identity": {"score": 50, "label": "Insufficient data", "confidence": 0.0, "supporting_evidence": []}}
        word_freq = Counter(title_words)
        repeated_ratio = sum(c for w, c in word_freq.most_common(10)) / len(title_words) if title_words else 0
        voice = 80 if repeated_ratio > 0.3 else 55 if repeated_ratio > 0.15 else 35
        return {
            "voice_consistency": {"score": voice, "label": "Consistent voice" if voice > 60 else "Evolving voice", "confidence": round(min(0.5 + len(titles) * 0.02, 0.9), 3), "supporting_evidence": [f"Top 10 words represent {repeated_ratio:.0%} of vocabulary"]},
            "visual_identity": {"score": 50, "label": "Not measured", "confidence": 0.3, "supporting_evidence": ["Requires thumbnail analysis integration"]},
        }

    @staticmethod
    def _compute_psychology_dna(videos: list) -> dict:
        titles = [v.title for v in videos if v.title]
        if not titles:
            return {"curiosity_drive": {"score": 50, "label": "Insufficient data", "confidence": 0.0, "supporting_evidence": []}, "emotional_appeal": {"score": 50, "label": "Insufficient data", "confidence": 0.0, "supporting_evidence": []}}
        curiosity_signals = sum(1 for t in titles if "?" in t or "why" in t.lower() or "how" in t.lower() or "secret" in t.lower())
        curiosity_ratio = curiosity_signals / len(titles)
        curiosity = 80 if curiosity_ratio > 0.4 else 60 if curiosity_ratio > 0.2 else 35
        emotion_signals = sum(1 for t in titles if "!" in t or any(w in t.lower() for w in ["amazing", "incredible", "shocking", "best", "worst", "never", "every"]))
        emotion_ratio = emotion_signals / len(titles)
        emotion = 75 if emotion_ratio > 0.3 else 55 if emotion_ratio > 0.1 else 35
        return {
            "curiosity_drive": {"score": curiosity, "label": "Curiosity-driven" if curiosity > 60 else "Direct", "confidence": round(min(0.5 + len(titles) * 0.02, 0.9), 3), "supporting_evidence": [f"{curiosity_ratio:.0%} titles use curiosity hooks"]},
            "emotional_appeal": {"score": emotion, "label": "Emotional" if emotion > 60 else "Informational", "confidence": round(min(0.5 + len(titles) * 0.02, 0.9), 3), "supporting_evidence": [f"{emotion_ratio:.0%} titles use emotional triggers"]},
        }

    @staticmethod
    def _compute_consistency_dna(videos: list) -> dict:
        timestamps = [v.published_at for v in videos if v.published_at]
        if len(timestamps) < 3:
            return {"publishing_reliability": {"score": 50, "label": "Insufficient data", "confidence": 0.0, "supporting_evidence": []}, "quality_consistency": {"score": 50, "label": "Insufficient data", "confidence": 0.0, "supporting_evidence": []}}
        timestamps.sort()
        gaps = [(timestamps[i] - timestamps[i-1]).total_seconds() / 86400 for i in range(1, len(timestamps))]
        avg_gap = statistics.mean(gaps)
        cv = statistics.stdev(gaps) / avg_gap if avg_gap > 0 and len(gaps) > 1 else 0
        reliability = 95 if avg_gap <= 7 and cv < 0.5 else 80 if avg_gap <= 14 and cv < 0.7 else 60 if avg_gap <= 30 else 40
        views_list = [v.views for v in videos if v.views > 0]
        if len(views_list) >= 3:
            vcv = statistics.stdev(views_list) / max(statistics.mean(views_list), 1)
            quality = 85 if vcv < 0.3 else 65 if vcv < 0.6 else 40
        else:
            quality = 50
        return {
            "publishing_reliability": {"score": reliability, "label": "Reliable" if reliability > 60 else "Irregular", "confidence": round(min(0.5 + len(timestamps) * 0.02, 0.9), 3), "supporting_evidence": [f"Avg gap: {avg_gap:.1f}d, CV: {cv:.2f}"]},
            "quality_consistency": {"score": quality, "label": "Consistent" if quality > 60 else "Variable", "confidence": round(min(0.5 + len(views_list) * 0.02, 0.9), 3), "supporting_evidence": [f"View CV: {vcv:.2f}" if quality != 50 else "Insufficient data"]},
        }

    @staticmethod
    def _compute_learning_dna(videos: list) -> dict:
        if len(videos) < 4:
            return {"adaptability": {"score": 50, "label": "Insufficient data", "confidence": 0.0, "supporting_evidence": []}, "improvement_rate": {"score": 50, "label": "Insufficient data", "confidence": 0.0, "supporting_evidence": []}}
        half = len(videos) // 2
        old_half = videos[:half]
        new_half = videos[-half:]
        old_avg = statistics.mean(v.views for v in old_half) if old_half else 0
        new_avg = statistics.mean(v.views for v in new_half) if new_half else 1
        improvement = (new_avg - old_avg) / max(old_avg, 1)
        adaptability = 85 if improvement > 0.5 else 65 if improvement > 0.1 else 40
        old_cv = statistics.stdev([v.views for v in old_half if v.views > 0]) / max(old_avg, 1) if old_avg > 0 and len(old_half) > 1 else 0
        new_cv = statistics.stdev([v.views for v in new_half if v.views > 0]) / max(new_avg, 1) if new_avg > 0 and len(new_half) > 1 else 0
        learning = 80 if new_cv < old_cv else 55 if new_cv < old_cv * 1.2 else 35
        return {
            "adaptability": {"score": adaptability, "label": "Adaptable" if adaptability > 60 else "Stagnant", "confidence": round(min(0.5 + len(videos) * 0.02, 0.9), 3), "supporting_evidence": [f"Performance change: {improvement:.0%}"]},
            "improvement_rate": {"score": learning, "label": "Improving" if learning > 60 else "Inconsistent", "confidence": round(min(0.5 + len(videos) * 0.02, 0.9), 3), "supporting_evidence": [f"Old CV: {old_cv:.2f} -> New CV: {new_cv:.2f}"]},
        }

    @staticmethod
    def _compute_decision_dna(videos: list) -> dict:
        if len(videos) < 3:
            return {"topic_selection": {"score": 50, "label": "Insufficient data", "confidence": 0.0, "supporting_evidence": []}, "timing": {"score": 50, "label": "Insufficient data", "confidence": 0.0, "supporting_evidence": []}}
        topic_views = defaultdict(list)
        for v in videos:
            if v.title:
                words = [w.lower() for w in v.title.split() if len(w) > 2]
                for w in words[:3]:
                    topic_views[w].append(v.views)
        if topic_views:
            best_topic_avg = max(statistics.mean(vs) for vs in topic_views.values() if vs)
            all_views = [v.views for v in videos if v.views > 0]
            overall_avg = statistics.mean(all_views) if all_views else 1
            topic_selection = 80 if best_topic_avg > overall_avg * 1.5 else 55 if best_topic_avg > overall_avg else 35
        else:
            topic_selection = 50
        dates = [v.published_at for v in videos if v.published_at]
        if len(dates) >= 3:
            day_perf = defaultdict(list)
            for v in videos:
                if v.published_at:
                    day = v.published_at.strftime("%A")
                    day_perf[day].append(v.views)
            if day_perf:
                best_day = max(day_perf, key=lambda d: statistics.mean(day_perf[d]) if day_perf[d] else 0)
                best_day_avg = statistics.mean(day_perf[best_day]) if day_perf[best_day] else 0
                overall_avg_v = statistics.mean([v.views for v in videos if v.views > 0]) if [v.views for v in videos if v.views > 0] else 1
                timing_score = 75 if best_day_avg > overall_avg_v * 1.2 else 55
            else:
                timing_score = 50
        else:
            timing_score = 50
        return {
            "topic_selection": {"score": topic_selection, "label": "Strategic" if topic_selection > 60 else "Random", "confidence": round(min(0.5 + len(videos) * 0.02, 0.9), 3), "supporting_evidence": [f"Best topic avg: {best_topic_avg:.0f} vs channel avg: {overall_avg:.0f}" if topic_selection != 50 else "Insufficient data"]},
            "timing": {"score": timing_score, "label": "Strategic" if timing_score > 60 else "Neutral", "confidence": round(min(0.5 + len(videos) * 0.02, 0.9), 3), "supporting_evidence": [f"Best day: {best_day}" if timing_score != 50 else "Insufficient data"]},
        }

from datetime import datetime, timezone
from typing import Any

from sqlalchemy.orm import Session

from app.core.logger import logger
from app.models.creator_experiment import CreatorExperiment
from app.repositories.creator_decision_scores_repository import CreatorDecisionScoresRepository
from app.repositories.creator_experiment_repository import CreatorExperimentRepository
from app.services.analytics_engine.feature_extraction import FeatureExtractionService
from app.services.analytics_engine.creator_profile_service import CreatorProfileService
from app.services.creator_dna_engine_service import CreatorDNAEngineService


class ExperimentDesignService:

    @staticmethod
    def design_experiments(
        db: Session,
        creator_id: int,
        max_experiments: int = 5,
    ) -> list[dict]:
        scores = CreatorDecisionScoresRepository.get_by_creator_id(db, creator_id)
        if not scores:
            logger.info("No decision scores found for creator_id=%d", creator_id)
            return []

        score_data = scores.score_data
        if not score_data:
            return []

        features = FeatureExtractionService.extract_features(db, creator_id)
        dna = CreatorDNAEngineService.compute_dna(db, creator_id)

        candidates = []

        candidates.extend(ExperimentDesignService._design_upload_day_experiment(score_data, features))
        candidates.extend(ExperimentDesignService._design_duration_experiment(score_data, features))
        candidates.extend(ExperimentDesignService._design_topic_experiment(score_data, features))
        candidates.extend(ExperimentDesignService._design_format_experiment(score_data, features))
        candidates.extend(ExperimentDesignService._design_series_experiment(score_data, features))

        candidates.sort(key=lambda c: c.get("priority_score", 0), reverse=True)

        candidates = candidates[:max_experiments]

        created = []
        for candidate in candidates:
            existing_count = CreatorExperimentRepository.count_by_creator_and_type(
                db, creator_id, candidate["experiment_type"]
            )
            recent_same_type = (
                db.query(CreatorExperiment)
                .filter(
                    CreatorExperiment.creator_id == creator_id,
                    CreatorExperiment.experiment_type == candidate["experiment_type"],
                    CreatorExperiment.status.in_(["planned", "in_progress"]),
                )
                .count()
            )
            if recent_same_type > 0:
                logger.debug(
                    "Skipping experiment type=%s for creator_id=%d: already active",
                    candidate["experiment_type"], creator_id,
                )
                continue

            experiment = CreatorExperimentRepository.create(
                db,
                creator_id=creator_id,
                experiment_type=candidate["experiment_type"],
                hypothesis=candidate["hypothesis"],
                expected_outcome=candidate.get("expected_outcome"),
            )

            created.append({
                "id": experiment.id,
                "experiment_type": candidate["experiment_type"],
                "hypothesis": candidate["hypothesis"],
                "expected_outcome": candidate.get("expected_outcome"),
                "priority_score": candidate.get("priority_score", 0),
            })

        if created:
            logger.info(
                "Designed %d experiments for creator_id=%d",
                len(created), creator_id,
            )

        return created

    @staticmethod
    def _design_upload_day_experiment(
        score_data: dict,
        features: dict,
    ) -> list[dict]:
        pub_score = score_data.get("publishing_time_score", {})
        score_value = pub_score.get("score")
        if score_value is None or score_value >= 70:
            return []

        best_days = features.get("best_upload_days", [])
        day_avg = features.get("upload_cadence", {}).get("avg_gap_days", 0)

        if not best_days:
            return []

        worst_day_candidates = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
        worst_day = None
        for d in reversed(worst_day_candidates):
            if d not in best_days:
                worst_day = d
                break

        if not worst_day:
            worst_day = "Sunday"

        hypothesis = (
            f"Uploading on {worst_day} instead of {best_days[0]} will increase "
            f"per-video views by at least 15%"
        )

        return [{
            "experiment_type": "audience_targeting",
            "hypothesis": hypothesis,
            "expected_outcome": {
                "views_comparison": "higher",
                "expected_improvement_pct": 15,
                "control_day": best_days[0],
                "test_day": worst_day,
            },
            "priority_score": 60 + max(0, 70 - (score_value or 0)),
        }]

    @staticmethod
    def _design_duration_experiment(
        score_data: dict,
        features: dict,
    ) -> list[dict]:
        retention = score_data.get("retention_opportunity", {})
        retention_score = retention.get("score")

        best_bucket = features.get("best_duration_bucket")
        duration_perf = features.get("duration_performance", {})

        if not best_bucket or not duration_perf:
            return []

        candidates_list = []

        buckets = ["under_3min", "3_5min", "5_8min", "8_12min", "12_20min", "20_30min", "over_30min"]
        current_idx = buckets.index(best_bucket) if best_bucket in buckets else -1

        if current_idx < len(buckets) - 1:
            longer_bucket = buckets[current_idx + 1]
            longer_data = duration_perf.get(longer_bucket)
            if longer_data and longer_data["count"] < 3:
                candidates_list.append({
                    "experiment_type": "content_format",
                    "hypothesis": (
                        f"Increasing video length from {best_bucket.replace('_', ' ')} "
                        f"to {longer_bucket.replace('_', ' ')} will improve "
                        f"average views per video by at least 20%"
                    ),
                    "expected_outcome": {
                        "views_comparison": "higher",
                        "expected_improvement_pct": 20,
                        "control_duration": best_bucket,
                        "test_duration": longer_bucket,
                    },
                    "priority_score": 50 + max(0, 70 - (retention_score or 50)),
                })

        if current_idx > 0:
            shorter_bucket = buckets[current_idx - 1]
            shorter_data = duration_perf.get(shorter_bucket)
            if shorter_data and shorter_data["count"] < 3:
                candidates_list.append({
                    "experiment_type": "content_format",
                    "hypothesis": (
                        f"Shortening video length from {best_bucket.replace('_', ' ')} "
                        f"to {shorter_bucket.replace('_', ' ')} will improve "
                        f"audience retention and CTR"
                    ),
                    "expected_outcome": {
                        "views_comparison": "higher",
                        "expected_improvement_pct": 10,
                        "control_duration": best_bucket,
                        "test_duration": shorter_bucket,
                    },
                    "priority_score": 40 + max(0, 70 - (retention_score or 50)),
                })

        return candidates_list

    @staticmethod
    def _design_topic_experiment(
        score_data: dict,
        features: dict,
    ) -> list[dict]:
        gap_score = score_data.get("content_gap_score", {})
        gap_value = gap_score.get("score")

        if gap_value is None or gap_value < 40:
            return []

        best_topics = features.get("best_topics", [])
        if not best_topics:
            return []

        topic_clusters = features.get("topic_clusters", [])
        new_topic_candidates = []

        if topic_clusters:
            core_topics = set()
            for c in topic_clusters:
                for t in c.get("core_topics", []):
                    core_topics.add(t.lower())
            all_title_words = set()
            for topic in best_topics:
                all_title_words.add(topic.lower())
            unexplored = [
                t for t in ["comparison", "review", "beginner", "advanced", "behind", "history", "future", "analysis"]
                if t not in core_topics and t not in all_title_words
            ]
            if unexplored:
                new_topic_candidates.append(unexplored[0])

        if not new_topic_candidates:
            new_topic_candidates = ["comparison", "analysis"]

        return [{
            "experiment_type": "topic",
            "hypothesis": (
                f"Creating a '{new_topic_candidates[0]}'-angle video within "
                f"the '{best_topics[0]}' topic will attract new viewers "
                f"and achieve above-average views"
            ),
            "expected_outcome": {
                "views_comparison": "higher",
                "expected_improvement_pct": 15,
                "base_topic": best_topics[0],
                "new_angle": new_topic_candidates[0],
            },
            "priority_score": min(gap_value, 80),
        }]

    @staticmethod
    def _design_format_experiment(
        score_data: dict,
        features: dict,
    ) -> list[dict]:
        experiment_opp = score_data.get("experiment_opportunity", {})
        opp_score = experiment_opp.get("score")

        if opp_score is None or opp_score < 40:
            return []

        current_formats = features.get("content_formats", [])
        dna = score_data.get("_dna", {})

        format_mutations = {
            "tutorial": ["review", "listicle"],
            "review": ["tutorial", "explainer"],
            "listicle": ["vlog", "explainer"],
            "explainer": ["tutorial", "listicle"],
            "vlog": ["tutorial", "challenge"],
            "challenge": ["vlog", "tutorial"],
            "reaction": ["review", "explainer"],
        }

        primary = features.get("primary_format")
        if not primary or primary not in format_mutations:
            if current_formats:
                primary = current_formats[0]
            else:
                return []

        mutations = format_mutations.get(primary, ["tutorial", "listicle"])
        test_format = mutations[0] if mutations else "tutorial"

        return [{
            "experiment_type": "content_format",
            "hypothesis": (
                f"Using a '{test_format}' format instead of the typical "
                f"'{primary}' format will improve audience engagement and reach "
                f"a different viewer segment"
            ),
            "expected_outcome": {
                "views_comparison": "higher",
                "expected_improvement_pct": 20,
                "control_format": primary,
                "test_format": test_format,
            },
            "priority_score": min(opp_score, 75),
        }]

    @staticmethod
    def _design_series_experiment(
        score_data: dict,
        features: dict,
    ) -> list[dict]:
        series_opp = score_data.get("series_opportunity", {})
        series_score = series_opp.get("score")

        if series_score is None or series_score < 50:
            return []

        best_topics = features.get("best_topics", [])
        if not best_topics:
            return []

        topic = best_topics[0]
        gap_value = score_data.get("content_gap_score", {}).get("score", 50)

        return [{
            "experiment_type": "structure_pattern",
            "hypothesis": (
                f"Creating a 3-part mini-series about '{topic}' will generate "
                f"higher cumulative views than standalone videos on the same topic"
            ),
            "expected_outcome": {
                "views_comparison": "higher",
                "expected_improvement_pct": 25,
                "series_length": 3,
                "topic": topic,
            },
            "priority_score": min(series_score + gap_value * 0.3, 85),
        }]

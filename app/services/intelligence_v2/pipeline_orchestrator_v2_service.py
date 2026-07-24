import statistics
from datetime import datetime, timezone
from typing import Any

import sqlalchemy as sa
from sqlalchemy.orm import Session

from app.core.logger import logger
from app.models.video import Video
from app.models.video_analytics import VideoAnalytics
from app.repositories.channel_repository import ChannelRepository
from app.services.intelligence_v2.autonomous_strategist_service import (
    AUTONOMOUS_VERSION,
)
from app.services.intelligence_v2.continuous_learning_service import (
    CONTINUOUS_LEARNING_VERSION,
)
from app.services.intelligence_v2.creator_dna_v2_service import (
    DNA_VERSION,
    CreatorDNAV2Service,
)
from app.services.intelligence_v2.decision_engine_v2_service import (
    DECISION_ENGINE_VERSION,
    DecisionEngineV2Service,
)
from app.services.intelligence_v2.evidence_database_service import (
    EvidenceDatabaseService,
)
from app.services.intelligence_v2.evidence_engine_v2_service import (
    EVIDENCE_VERSION,
    EvidenceEngineV2Service,
)
from app.services.intelligence_v2.executive_intelligence_v2_service import (
    EXECUTIVE_INTELLIGENCE_VERSION,
    ExecutiveIntelligenceV2Service,
)
from app.services.intelligence_v2.experiment_platform_service import (
    EXPERIMENT_PLATFORM_VERSION,
    ExperimentPlatformService,
)
from app.services.intelligence_v2.feature_extraction_v2 import (
    FEATURE_EXTRACTION_VERSION,
    FeatureExtractionEngineV2,
)
from app.services.intelligence_v2.feature_store_service import FeatureStoreService
from app.services.intelligence_v2.knowledge_graph_v2_service import (
    GRAPH_VERSION,
    KnowledgeGraphV2Service,
)
from app.services.intelligence_v2.pipeline_versioning_service import (
    PipelineVersioningService,
)
from app.services.intelligence_v2.prediction_platform_service import (
    PREDICTION_PLATFORM_VERSION,
    PredictionPlatformService,
)
from app.services.intelligence_v2.validation_framework_service import (
    VALIDATION_FRAMEWORK_VERSION,
)

PIPELINE_ORCHESTRATOR_VERSION = "2.1"

STAGE_DEPENDENCIES = {
    "feature_extraction": {"raw_data"},
    "normalization": {"feature_extraction"},
    "statistical_features": {"normalization"},
    "knowledge_graph_update": {"feature_extraction"},
    "memory_update": {"knowledge_graph_update"},
    "creator_dna_update": {"feature_extraction"},
    "decision_scores": {"creator_dna_update"},
    "predictions": {"decision_scores"},
    "evidence": {"decision_scores"},
    "experiment_engine": {"evidence"},
    "executive_intelligence": {"predictions", "evidence", "experiment_engine"},
    "llm_communication": {"executive_intelligence"},
    "ui": {"executive_intelligence"},
}

ALGORITHM_VERSIONS = {
    "feature_extraction": FEATURE_EXTRACTION_VERSION,
    "creator_dna_update": DNA_VERSION,
    "knowledge_graph_update": GRAPH_VERSION,
    "decision_scores": DECISION_ENGINE_VERSION,
    "predictions": PREDICTION_PLATFORM_VERSION,
    "evidence": EVIDENCE_VERSION,
    "experiment_engine": EXPERIMENT_PLATFORM_VERSION,
    "continuous_learning": CONTINUOUS_LEARNING_VERSION,
    "autonomous_strategist": AUTONOMOUS_VERSION,
    "executive_intelligence": EXECUTIVE_INTELLIGENCE_VERSION,
    "validation_framework": VALIDATION_FRAMEWORK_VERSION,
}

PIPELINE_STAGES = ["raw_data"] + list(STAGE_DEPENDENCIES.keys()) + ["ui", "llm_communication"]


class BaseStageExecutor:
    _instances: dict[str, Any] = {}

    @classmethod
    def register(cls, stage_name: str, executor: Any) -> None:
        cls._instances[stage_name] = executor

    @classmethod
    def get(cls, stage_name: str) -> Any | None:
        return cls._instances.get(stage_name)


class PipelineOrchestratorV2Service:

    @staticmethod
    def run_full_pipeline(
        db: Session,
        creator_id: int,
        triggered_by: str = "manual",
    ) -> dict:
        logger.info("PipelineV2: starting full pipeline for creator_id=%d", creator_id)

        if db.bind.dialect.name == "postgresql":
            db.execute(
                sa.text("SELECT pg_advisory_xact_lock(:key)"),
                {"key": creator_id},
            )

        execution = PipelineVersioningService.start_execution(
            db=db,
            creator_id=creator_id,
            triggered_by=triggered_by,
            algorithm_versions=ALGORITHM_VERSIONS,
        )

        if "error" in execution:
            return {
                "completed": False,
                "all_pass": False,
                "error": execution.get("message", "Pipeline already running"),
                "execution_id": execution.get("execution_id"),
            }

        execution_id = execution["execution_id"]
        start_time = datetime.now(timezone.utc)
        stage_results: dict[str, Any] = {}
        errors: list[str] = []
        overall_pass = True

        completed_stages: set[str] = set()

        for stage in PIPELINE_STAGES:
            if stage == "raw_data":
                completed_stages.add(stage)
                continue

            deps = STAGE_DEPENDENCIES.get(stage, set())
            missing_deps = deps - completed_stages

            if missing_deps:
                if overall_pass:
                    logger.warning(
                        "PipelineV2: skipping stage=%s missing_deps=%s",
                        stage, missing_deps,
                    )
                    PipelineVersioningService.mark_stage_failed(
                        db, execution_id, stage,
                        f"missing_dependencies: {missing_deps}",
                    )
                    stage_results[stage] = {"status": "skipped", "reason": f"missing_dependencies: {missing_deps}"}
                    overall_pass = False
                else:
                    stage_results[stage] = {"status": "skipped", "reason": "prior_failure"}
                continue

            savepoint = db.begin_nested()

            try:
                result = PipelineOrchestratorV2Service._execute_stage(
                    db=db,
                    creator_id=creator_id,
                    stage=stage,
                    execution_id=execution_id,
                )
                savepoint.commit()
                completed_stages.add(stage)
                stage_results[stage] = {"status": "completed", **result}
                PipelineVersioningService.mark_stage_complete(
                    db, execution_id, stage, stage_results[stage],
                )
            except Exception as e:
                error_msg = f"{stage}: {e!s}"
                errors.append(error_msg)
                stage_results[stage] = {"status": "failed", "error": str(e)}
                try:
                    savepoint.rollback()
                except Exception:
                    logger.exception("PipelineV2: savepoint rollback failed for stage=%s creator_id=%d", stage, creator_id)
                try:
                    PipelineVersioningService.mark_stage_failed(
                        db, execution_id, stage, str(e),
                    )
                except Exception:
                    logger.exception("PipelineV2: mark_stage_failed failed for stage=%s execution_id=%d", stage, execution_id)
                logger.warning("PipelineV2: stage=%s failed for creator_id=%d: %s", stage, creator_id, str(e))

                if PipelineOrchestratorV2Service._is_critical_stage(stage):
                    overall_pass = False

        duration = (datetime.now(timezone.utc) - start_time).total_seconds()

        try:
            PipelineVersioningService.complete_execution(
                db=db,
                execution_id=execution_id,
                overall_success=overall_pass,
                duration_seconds=round(duration, 2),
                algorithm_versions=ALGORITHM_VERSIONS,
                feature_versions={},
                dna_version=DNA_VERSION,
                prediction_version=PREDICTION_PLATFORM_VERSION,
                evidence_version=EVIDENCE_VERSION,
            )
        except Exception:
            logger.exception(
                "PipelineV2: complete_execution failed for execution_id=%d creator_id=%d",
                execution_id, creator_id,
            )
            errors.append("pipeline_complete_execution_failed")

        try:
            if not overall_pass:
                PipelineVersioningService.mark_rollback(db, execution_id)
        except Exception:
            logger.exception(
                "PipelineV2: mark_rollback failed for execution_id=%d creator_id=%d",
                execution_id, creator_id,
            )
            errors.append("pipeline_mark_rollback_failed")

        logger.info(
            "PipelineV2: completed creator_id=%d execution_id=%d duration=%.2fs success=%s",
            creator_id, execution_id, duration, overall_pass,
        )

        return {
            "completed": True,
            "all_pass": overall_pass,
            "execution_id": execution_id,
            "duration_seconds": round(duration, 2),
            "stages": stage_results,
            "errors": errors,
            "version": PIPELINE_ORCHESTRATOR_VERSION,
            "completed_at": datetime.now(timezone.utc).isoformat(),
        }

    @staticmethod
    def run_partial_pipeline(
        db: Session,
        creator_id: int,
        stages: list[str],
        triggered_by: str = "partial",
    ) -> dict:
        logger.info("PipelineV2: running partial pipeline for creator_id=%d stages=%s", creator_id, stages)

        execution = PipelineVersioningService.start_execution(
            db=db,
            creator_id=creator_id,
            triggered_by=triggered_by,
            algorithm_versions={s: ALGORITHM_VERSIONS.get(s, "unknown") for s in stages},
        )

        if "error" in execution:
            return {"completed": False, "error": execution.get("message")}

        execution_id = execution["execution_id"]
        start_time = datetime.now(timezone.utc)
        stage_results: dict[str, Any] = {}
        errors: list[str] = []

        for stage in stages:
            savepoint = db.begin_nested()
            try:
                result = PipelineOrchestratorV2Service._execute_stage(
                    db=db,
                    creator_id=creator_id,
                    stage=stage,
                    execution_id=execution_id,
                )
                savepoint.commit()
                stage_results[stage] = {"status": "completed", **result}
                PipelineVersioningService.mark_stage_complete(db, execution_id, stage, stage_results[stage])
            except Exception as e:
                savepoint.rollback()
                errors.append(f"{stage}: {e!s}")
                stage_results[stage] = {"status": "failed", "error": str(e)}
                PipelineVersioningService.mark_stage_failed(db, execution_id, stage, str(e))

        duration = (datetime.now(timezone.utc) - start_time).total_seconds()
        overall_pass = len(errors) == 0

        PipelineVersioningService.complete_execution(
            db=db,
            execution_id=execution_id,
            overall_success=overall_pass,
            duration_seconds=round(duration, 2),
            algorithm_versions={s: ALGORITHM_VERSIONS.get(s, "unknown") for s in stages},
        )

        logger.info(
            "PipelineV2: partial complete creator_id=%d execution_id=%d duration=%.2fs",
            creator_id, execution_id, duration,
        )

        return {
            "completed": True,
            "all_pass": overall_pass,
            "execution_id": execution_id,
            "duration_seconds": round(duration, 2),
            "stages": stage_results,
            "errors": errors,
            "version": PIPELINE_ORCHESTRATOR_VERSION,
            "partial_stages": stages,
        }

    @staticmethod
    def _execute_stage(
        db: Session,
        creator_id: int,
        stage: str,
        execution_id: int,
    ) -> dict:
        executors = {
            "feature_extraction": lambda: _run_feature_extraction(db, creator_id),
            "normalization": lambda: _run_normalization(db, creator_id),
            "statistical_features": lambda: _run_statistical_features(db, creator_id),
            "knowledge_graph_update": lambda: _run_knowledge_graph(db, creator_id),
            "memory_update": lambda: _run_memory_update(db, creator_id),
            "creator_dna_update": lambda: _run_creator_dna(db, creator_id, execution_id),
            "decision_scores": lambda: _run_decision_scores(db, creator_id),
            "predictions": lambda: _run_predictions(db, creator_id),
            "evidence": lambda: _run_evidence(db, creator_id),
            "experiment_engine": lambda: _run_experiments(db, creator_id),
            "executive_intelligence": lambda: _run_executive_intelligence(db, creator_id),
            "llm_communication": lambda: _run_llm_communication(db, creator_id),
            "ui": lambda: _run_ui(db, creator_id),
        }

        executor = executors.get(stage)
        if not executor:
            raise ValueError(f"Unknown pipeline stage: {stage}")

        result = executor()
        return result

    @staticmethod
    def _is_critical_stage(stage: str) -> bool:
        critical = {"feature_extraction", "creator_dna_update", "decision_scores", "executive_intelligence"}
        return stage in critical

    @staticmethod
    def get_stage_definitions() -> dict:
        return {
            "stages": PIPELINE_STAGES,
            "dependencies": STAGE_DEPENDENCIES,
            "algorithm_versions": ALGORITHM_VERSIONS,
            "pipeline_version": PIPELINE_ORCHESTRATOR_VERSION,
        }


def _run_feature_extraction(db: Session, creator_id: int) -> dict:
    features = FeatureExtractionEngineV2.extract_all(db, creator_id)
    return {"features": len(features.get("features", {}))}


def _run_knowledge_graph(db: Session, creator_id: int) -> dict:
    graph = KnowledgeGraphV2Service.build_and_sync(db, creator_id)
    return {"nodes": graph.get("nodes_created", 0) + graph.get("nodes_updated", 0)}


def _run_creator_dna(db: Session, creator_id: int, execution_id: int | None = None) -> dict:
    dna = CreatorDNAV2Service.compute_dna(db, creator_id, pipeline_execution_id=execution_id)
    return {"modules": [k for k, v in dna.items() if isinstance(v, dict)]}


def _run_decision_scores(db: Session, creator_id: int) -> dict:
    scores = DecisionEngineV2Service.compute_all_scores(db, creator_id)
    return {"score_count": len(scores)}


def _run_predictions(db: Session, creator_id: int) -> dict:
    predictions = {}
    try:
        pred = PredictionPlatformService.predict_next_upload(db, creator_id)
        if "error" not in pred:
            predictions["next_upload"] = pred.get("predicted_views")
    except Exception as e:
        logger.error("PipelineV2: predict_next_upload failed for creator_id=%d: %s", creator_id, str(e))
        predictions["next_upload_error"] = str(e)
    try:
        pred = PredictionPlatformService.predict_next_month(db, creator_id)
        if "error" not in pred:
            predictions["next_month"] = pred.get("predicted_total_views")
    except Exception as e:
        logger.error("PipelineV2: predict_next_month failed for creator_id=%d: %s", creator_id, str(e))
        predictions["next_month_error"] = str(e)
    return {"predictions": predictions}


def _get_videos_for_creator(db: Session, creator_id: int) -> list:
    channels = ChannelRepository.get_all_by_user_id(db, creator_id)
    if not channels:
        return []
    channel_ids = [c.id for c in channels]
    return db.query(Video).filter(Video.channel_id.in_(channel_ids)).all()


def _run_normalization(db: Session, creator_id: int) -> dict:
    videos = _get_videos_for_creator(db, creator_id)
    if not videos:
        return {"normalized": 0}
    video_ids = [v.id for v in videos]
    analytics_map = {a.video_id: a for a in db.query(VideoAnalytics).filter(VideoAnalytics.video_id.in_(video_ids)).all()}
    all_views = []
    all_likes = []
    all_comments = []
    for v in videos:
        a = analytics_map.get(v.id)
        if a:
            if a.views: all_views.append(a.views)
            if a.likes: all_likes.append(a.likes)
            if a.comments: all_comments.append(a.comments)
    metrics = {"views": all_views, "likes": all_likes, "comments": all_comments}
    count = 0
    for name, values in metrics.items():
        max_val = max(values) if values else 0
        if max_val == 0:
            continue
        normalized = min(values[-1] / max_val, 1.0) if values else 0.0
        FeatureStoreService.store_feature(
            db=db, creator_id=creator_id,
            feature_name=f"normalized_{name}",
            feature_category="normalization",
            feature_version="2.1",
            value=round(normalized, 4),
            confidence=0.8,
            data_source="pipeline_normalization",
            algorithm_version="2.1",
        )
        count += 1
    logger.info("PipelineV2: normalization complete for creator_id=%d metrics=%d", creator_id, count)
    return {"normalized": count}


def _run_statistical_features(db: Session, creator_id: int) -> dict:
    videos = _get_videos_for_creator(db, creator_id)
    if not videos:
        return {"computed": 0}
    video_ids = [v.id for v in videos]
    analytics_map = {a.video_id: a for a in db.query(VideoAnalytics).filter(VideoAnalytics.video_id.in_(video_ids)).all()}
    views = []
    likes = []
    comments = []
    durations = []
    for v in videos:
        a = analytics_map.get(v.id)
        if a:
            if a.views: views.append(a.views)
            if a.likes: likes.append(a.likes)
            if a.comments: comments.append(a.comments)
        if v.duration: durations.append(v.duration)
    stats_config = [
        ("views_mean", views, statistics.mean),
        ("views_median", views, statistics.median),
        ("views_stdev", views, statistics.stdev),
        ("views_min", views, min),
        ("views_max", views, max),
        ("likes_mean", likes, statistics.mean),
        ("likes_median", likes, statistics.median),
        ("comments_mean", comments, statistics.mean),
        ("duration_mean", durations, statistics.mean),
    ]
    count = 0
    for name, values, func in stats_config:
        if len(values) < 2 and func in (statistics.stdev,):
            continue
        if not values:
            continue
        try:
            val = func(values)
            FeatureStoreService.store_feature(
                db=db, creator_id=creator_id,
                feature_name=name,
                feature_category="statistical_features",
                feature_version="2.1",
                value=round(float(val), 2),
                confidence=0.9,
                data_source="pipeline_statistical_features",
                algorithm_version="2.1",
            )
            count += 1
        except Exception:
            continue
    logger.info("PipelineV2: statistical features computed for creator_id=%d features=%d", creator_id, count)
    return {"computed": count}


def _run_memory_update(db: Session, creator_id: int) -> dict:
    expired = EvidenceDatabaseService.get_expired_evidence(db, creator_id)
    expired_count = len(expired)
    logger.info("PipelineV2: memory update for creator_id=%d expired_evidence=%d", creator_id, expired_count)
    return {"expired_evidence": expired_count}


def _run_evidence(db: Session, creator_id: int) -> dict:
    baseline = EvidenceEngineV2Service.get_baseline_metrics(db, creator_id)
    trend = EvidenceEngineV2Service.get_recent_performance_trend(db, creator_id)
    logger.info("PipelineV2: evidence gathered for creator_id=%d videos=%d", creator_id, baseline.get("total_videos", 0))
    return {"evidence_gathered": baseline.get("total_videos", 0), "trend": trend.get("trend", "unknown")}


def _run_experiments(db: Session, creator_id: int) -> dict:
    history = ExperimentPlatformService.get_experiment_history(db, creator_id, limit=5)
    active = sum(1 for h in history if h.get("status") == "running")
    logger.info("PipelineV2: experiments checked for creator_id=%d active=%d", creator_id, active)
    return {"experiments_active": active}


def _run_executive_intelligence(db: Session, creator_id: int) -> dict:
    intelligence = ExecutiveIntelligenceV2Service.get_executive_intelligence(db, creator_id)
    return {"available": "error" not in intelligence}


def _run_llm_communication(db: Session, creator_id: int) -> dict:
    evidence = EvidenceEngineV2Service.get_baseline_metrics(db, creator_id)
    trend = EvidenceEngineV2Service.get_recent_performance_trend(db, creator_id)
    total_videos = evidence.get("total_videos", 0)
    avg_views = evidence.get("avg_views", 0)
    trend_dir = trend.get("trend", "insufficient_data")
    summary = (
        f"Creator {creator_id}: {total_videos} videos, {avg_views} avg views. "
        f"Trend: {trend_dir}."
    )
    FeatureStoreService.store_feature(
        db=db, creator_id=creator_id,
        feature_name="llm_summary",
        feature_category="llm_communication",
        feature_version="2.1",
        value=total_videos,
        confidence=0.9,
        data_source="pipeline_llm_communication",
        algorithm_version="2.1",
        metadata_json={
            "summary": summary,
            "avg_views": avg_views,
            "trend": trend_dir,
        },
    )
    logger.info("PipelineV2: llm communication prepared for creator_id=%d", creator_id)
    return {"llm_called": 0, "summary_prepared": True}


def _run_ui(db: Session, creator_id: int) -> dict:
    intelligence = ExecutiveIntelligenceV2Service.get_executive_intelligence(db, creator_id)
    if "error" in intelligence:
        return {"ui_updated": False}
    FeatureStoreService.store_feature(
        db=db, creator_id=creator_id,
        feature_name="ui_briefing",
        feature_category="ui",
        feature_version="2.1",
        value=intelligence.get("confidence", 0),
        confidence=intelligence.get("confidence", 0),
        data_source="pipeline_ui",
        algorithm_version="2.1",
        metadata_json={
            "situation": intelligence.get("current_situation", ""),
            "next_action": intelligence.get("next_action", ""),
        },
    )
    logger.info("PipelineV2: ui updated for creator_id=%d", creator_id)
    return {"ui_updated": True}

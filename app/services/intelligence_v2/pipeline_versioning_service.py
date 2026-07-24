from datetime import datetime, timezone
from typing import Any

from sqlalchemy.orm import Session

from app.core.logger import logger
from app.repositories.intelligence_v2.pipeline_execution_repository import PipelineExecutionRepository

PIPELINE_VERSIONING_VERSION = "2.1"

STAGE_DEFINITIONS = [
    "raw_data",
    "feature_extraction",
    "normalization",
    "statistical_features",
    "knowledge_graph_update",
    "memory_update",
    "creator_dna_update",
    "decision_scores",
    "predictions",
    "evidence",
    "experiment_engine",
    "executive_intelligence",
    "llm_communication",
    "ui",
]


class PipelineVersioningService:

    @staticmethod
    def start_execution(
        db: Session,
        creator_id: int,
        triggered_by: str = "manual",
        algorithm_versions: dict | None = None,
        parent_execution_id: int | None = None,
    ) -> dict:
        running = PipelineExecutionRepository.get_running_executions_for_update(db, creator_id)
        if running:
            return {
                "error": "already_running",
                "message": f"Pipeline already running (execution_id={running[0].id})",
                "execution_id": running[0].id,
            }

        record = PipelineExecutionRepository.create(
            db=db,
            creator_id=creator_id,
            pipeline_version=PIPELINE_VERSIONING_VERSION,
            total_stages=len(STAGE_DEFINITIONS),
            triggered_by=triggered_by,
            algorithm_versions=algorithm_versions,
            parent_execution_id=parent_execution_id,
        )

        logger.info(
            "PipelineVersioning: started execution_id=%d creator_id=%d version=%s",
            record.id, creator_id, PIPELINE_VERSIONING_VERSION,
        )

        return {
            "execution_id": record.id,
            "execution_uuid": record.execution_uuid,
            "pipeline_version": record.pipeline_version,
            "total_stages": record.total_stages,
            "status": record.status,
            "started_at": record.started_at.isoformat() if record.started_at else None,
        }

    @staticmethod
    def mark_stage_complete(
        db: Session,
        execution_id: int,
        stage_name: str,
        result: dict,
    ) -> dict:
        record = PipelineExecutionRepository.mark_stage_complete(
            db, execution_id, stage_name, result
        )
        if not record:
            return {"error": "not_found"}
        return {"stage": stage_name, "status": "completed"}

    @staticmethod
    def mark_stage_failed(
        db: Session,
        execution_id: int,
        stage_name: str,
        error: str,
    ) -> dict:
        record = PipelineExecutionRepository.mark_stage_failed(
            db, execution_id, stage_name, error
        )
        if not record:
            return {"error": "not_found"}
        logger.warning("PipelineVersioning: stage=%s failed execution_id=%d: %s", stage_name, execution_id, error)
        return {"stage": stage_name, "status": "failed", "error": error}

    @staticmethod
    def complete_execution(
        db: Session,
        execution_id: int,
        overall_success: bool,
        duration_seconds: float,
        algorithm_versions: dict | None = None,
        feature_versions: dict | None = None,
        dna_version: str | None = None,
        prediction_version: str | None = None,
        evidence_version: str | None = None,
    ) -> dict:
        record = PipelineExecutionRepository.complete(
            db=db,
            execution_id=execution_id,
            overall_success=overall_success,
            duration_seconds=duration_seconds,
            algorithm_versions=algorithm_versions,
            feature_versions=feature_versions,
            dna_version=dna_version,
            prediction_version=prediction_version,
            evidence_version=evidence_version,
        )
        if not record:
            return {"error": "not_found"}
        logger.info(
            "PipelineVersioning: completed execution_id=%d success=%s duration=%.2fs",
            execution_id, overall_success, duration_seconds,
        )
        return {
            "execution_id": record.id,
            "status": record.status,
            "overall_success": record.overall_success,
            "duration_seconds": record.duration_seconds,
            "completed_at": record.completed_at.isoformat() if record.completed_at else None,
        }

    @staticmethod
    def mark_rollback(
        db: Session,
        execution_id: int,
    ) -> dict:
        record = PipelineExecutionRepository.mark_rollback(db, execution_id)
        if not record:
            return {"error": "not_found"}
        logger.warning("PipelineVersioning: marked rollback for execution_id=%d", execution_id)
        return {
            "execution_id": record.id,
            "status": record.status,
            "is_rollback": record.is_rollback,
        }

    @staticmethod
    def get_stage_definitions() -> list[str]:
        return list(STAGE_DEFINITIONS)

    @staticmethod
    def get_execution_history(
        db: Session,
        creator_id: int,
        limit: int = 10,
    ) -> list[dict]:
        records = PipelineExecutionRepository.get_latest_by_creator(db, creator_id, limit)
        return [
            {
                "id": r.id,
                "execution_uuid": r.execution_uuid,
                "pipeline_version": r.pipeline_version,
                "status": r.status,
                "overall_success": r.overall_success,
                "total_stages": r.total_stages,
                "completed_stages": r.completed_stages,
                "failed_stages": r.failed_stages,
                "duration_seconds": r.duration_seconds,
                "algorithm_versions": r.algorithm_versions,
                "feature_versions": r.feature_versions,
                "dna_version": r.dna_version,
                "prediction_version": r.prediction_version,
                "evidence_version": r.evidence_version,
                "triggered_by": r.triggered_by,
                "is_rollback": r.is_rollback,
                "started_at": r.started_at.isoformat() if r.started_at else None,
                "completed_at": r.completed_at.isoformat() if r.completed_at else None,
            }
            for r in records
        ]

    @staticmethod
    def get_execution_detail(
        db: Session,
        execution_uuid: str,
    ) -> dict | None:
        record = PipelineExecutionRepository.get_by_uuid(db, execution_uuid)
        if not record:
            return None
        return {
            "id": record.id,
            "execution_uuid": record.execution_uuid,
            "pipeline_version": record.pipeline_version,
            "status": record.status,
            "overall_success": record.overall_success,
            "total_stages": record.total_stages,
            "completed_stages": record.completed_stages,
            "failed_stages": record.failed_stages,
            "stage_results": record.stage_results,
            "error_summary": record.error_summary,
            "algorithm_versions": record.algorithm_versions,
            "feature_versions": record.feature_versions,
            "dna_version": record.dna_version,
            "prediction_version": record.prediction_version,
            "evidence_version": record.evidence_version,
            "duration_seconds": record.duration_seconds,
            "triggered_by": record.triggered_by,
            "is_rollback": record.is_rollback,
            "parent_execution_id": record.parent_execution_id,
            "started_at": record.started_at.isoformat() if record.started_at else None,
            "completed_at": record.completed_at.isoformat() if record.completed_at else None,
        }

    @staticmethod
    def get_running_executions(
        db: Session,
        creator_id: int,
    ) -> list[dict]:
        records = PipelineExecutionRepository.get_running_executions(db, creator_id)
        return [
            {
                "id": r.id,
                "execution_uuid": r.execution_uuid,
                "status": r.status,
                "total_stages": r.total_stages,
                "completed_stages": r.completed_stages,
                "started_at": r.started_at.isoformat() if r.started_at else None,
            }
            for r in records
        ]

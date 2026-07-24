import uuid
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models.pipeline_execution import PipelineExecution


class PipelineExecutionRepository:

    @staticmethod
    def create(
        db: Session,
        creator_id: int,
        pipeline_version: str,
        total_stages: int,
        triggered_by: str = "manual",
        algorithm_versions: dict | None = None,
        parent_execution_id: int | None = None,
    ) -> PipelineExecution:
        record = PipelineExecution(
            execution_uuid=str(uuid.uuid4()),
            creator_id=creator_id,
            pipeline_version=pipeline_version,
            total_stages=total_stages,
            triggered_by=triggered_by,
            algorithm_versions=algorithm_versions,
            parent_execution_id=parent_execution_id,
            started_at=datetime.now(timezone.utc).replace(tzinfo=None),
        )
        db.add(record)
        db.commit()
        db.refresh(record)
        return record

    @staticmethod
    def get_by_id(db: Session, execution_id: int) -> PipelineExecution | None:
        return db.query(PipelineExecution).filter(PipelineExecution.id == execution_id).first()

    @staticmethod
    def get_by_uuid(db: Session, execution_uuid: str) -> PipelineExecution | None:
        return db.query(PipelineExecution).filter(PipelineExecution.execution_uuid == execution_uuid).first()

    @staticmethod
    def get_latest_by_creator(db: Session, creator_id: int, limit: int = 10) -> list[PipelineExecution]:
        return (
            db.query(PipelineExecution)
            .filter(PipelineExecution.creator_id == creator_id)
            .order_by(PipelineExecution.started_at.desc())
            .limit(limit)
            .all()
        )

    @staticmethod
    def get_running_executions(db: Session, creator_id: int) -> list[PipelineExecution]:
        return (
            db.query(PipelineExecution)
            .filter(
                PipelineExecution.creator_id == creator_id,
                PipelineExecution.status == "running",
            )
            .all()
        )

    @staticmethod
    def get_running_executions_for_update(db: Session, creator_id: int) -> list[PipelineExecution]:
        return (
            db.query(PipelineExecution)
            .filter(
                PipelineExecution.creator_id == creator_id,
                PipelineExecution.status == "running",
            )
            .with_for_update()
            .all()
        )

    @staticmethod
    def mark_stage_complete(
        db: Session,
        execution_id: int,
        stage_name: str,
        result: dict,
    ) -> PipelineExecution | None:
        record = PipelineExecutionRepository.get_by_id(db, execution_id)
        if not record:
            return None
        completed = list(record.completed_stages or [])
        if stage_name not in completed:
            completed.append(stage_name)
        record.completed_stages = completed
        if record.stage_results is None:
            record.stage_results = {}
        record.stage_results[stage_name] = result
        failed = list(record.failed_stages or [])
        if stage_name in failed:
            failed.remove(stage_name)
            record.failed_stages = failed
        if record.total_stages and len(completed) >= record.total_stages:
            record.status = "completed"
            record.completed_at = datetime.now(timezone.utc).replace(tzinfo=None)
        db.commit()
        db.refresh(record)
        return record

    @staticmethod
    def mark_stage_failed(
        db: Session,
        execution_id: int,
        stage_name: str,
        error: str,
    ) -> PipelineExecution | None:
        record = PipelineExecutionRepository.get_by_id(db, execution_id)
        if not record:
            return None
        failed = list(record.failed_stages or [])
        if stage_name not in failed:
            failed.append(stage_name)
        record.failed_stages = failed
        if record.error_summary is None:
            record.error_summary = ""
        record.error_summary += f"[{stage_name}] {error}\n"
        record.status = "failed"
        record.completed_at = datetime.now(timezone.utc).replace(tzinfo=None)
        db.commit()
        db.refresh(record)
        return record

    @staticmethod
    def complete(
        db: Session,
        execution_id: int,
        overall_success: bool,
        duration_seconds: float,
        algorithm_versions: dict | None = None,
        feature_versions: dict | None = None,
        dna_version: str | None = None,
        prediction_version: str | None = None,
        evidence_version: str | None = None,
    ) -> PipelineExecution | None:
        record = PipelineExecutionRepository.get_by_id(db, execution_id)
        if not record:
            return None
        record.status = "completed" if overall_success else "failed"
        record.overall_success = overall_success
        record.duration_seconds = duration_seconds
        record.completed_at = datetime.now(timezone.utc).replace(tzinfo=None)
        if algorithm_versions:
            record.algorithm_versions = algorithm_versions
        if feature_versions:
            record.feature_versions = feature_versions
        if dna_version:
            record.dna_version = dna_version
        if prediction_version:
            record.prediction_version = prediction_version
        if evidence_version:
            record.evidence_version = evidence_version
        db.commit()
        db.refresh(record)
        return record

    @staticmethod
    def mark_rollback(db: Session, execution_id: int) -> PipelineExecution | None:
        record = PipelineExecutionRepository.get_by_id(db, execution_id)
        if not record:
            return None
        record.is_rollback = True
        record.status = "rolled_back"
        record.completed_at = datetime.now(timezone.utc).replace(tzinfo=None)
        db.commit()
        db.refresh(record)
        return record

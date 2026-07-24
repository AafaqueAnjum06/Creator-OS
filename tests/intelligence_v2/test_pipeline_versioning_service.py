import pytest

from app.services.intelligence_v2.pipeline_versioning_service import PipelineVersioningService
from app.models.pipeline_execution import PipelineExecution


class TestPipelineVersioningService:

    def test_start_execution_creates_record(self, db, sample_user):
        result = PipelineVersioningService.start_execution(
            db=db, creator_id=sample_user.id,
            triggered_by="test",
            algorithm_versions={"fe": "1.0", "dna": "2.0"},
        )
        assert result["execution_id"] > 0
        assert result["status"] == "running"

    def test_mark_stage_complete(self, db, sample_user):
        exec_result = PipelineVersioningService.start_execution(
            db=db, creator_id=sample_user.id, triggered_by="test",
            algorithm_versions={"fe": "1.0"},
        )
        result = PipelineVersioningService.mark_stage_complete(
            db=db, execution_id=exec_result["execution_id"],
            stage_name="feature_extraction",
            result={"features": 10},
        )
        assert result["stage"] == "feature_extraction"
        assert result["status"] == "completed"

    def test_mark_stage_failed(self, db, sample_user):
        exec_result = PipelineVersioningService.start_execution(
            db=db, creator_id=sample_user.id, triggered_by="test",
            algorithm_versions={"fe": "1.0"},
        )
        result = PipelineVersioningService.mark_stage_failed(
            db=db, execution_id=exec_result["execution_id"],
            stage_name="feature_extraction", error="Test error",
        )
        assert result["stage"] == "feature_extraction"
        assert result["status"] == "failed"
        assert "Test error" in result["error"]

    def test_complete_execution_success(self, db, sample_user):
        exec_result = PipelineVersioningService.start_execution(
            db=db, creator_id=sample_user.id, triggered_by="test",
            algorithm_versions={"fe": "1.0"},
        )
        result = PipelineVersioningService.complete_execution(
            db=db, execution_id=exec_result["execution_id"],
            overall_success=True, duration_seconds=1.5,
        )
        assert result["status"] == "completed"
        assert result["overall_success"] is True

    def test_complete_execution_failure(self, db, sample_user):
        exec_result = PipelineVersioningService.start_execution(
            db=db, creator_id=sample_user.id, triggered_by="test",
            algorithm_versions={"fe": "1.0"},
        )
        result = PipelineVersioningService.complete_execution(
            db=db, execution_id=exec_result["execution_id"],
            overall_success=False, duration_seconds=0.5,
        )
        assert result["overall_success"] is False

    def test_mark_rollback_sets_flag_not_status(self, db, sample_user):
        exec_result = PipelineVersioningService.start_execution(
            db=db, creator_id=sample_user.id, triggered_by="test",
            algorithm_versions={"fe": "1.0"},
        )
        PipelineVersioningService.complete_execution(
            db=db, execution_id=exec_result["execution_id"],
            overall_success=False, duration_seconds=0.5,
        )
        result = PipelineVersioningService.mark_rollback(
            db=db, execution_id=exec_result["execution_id"],
        )
        assert result["is_rollback"] is True
        assert result["status"] == "rolled_back"

        record = db.query(PipelineExecution).filter(
            PipelineExecution.id == exec_result["execution_id"],
        ).first()
        assert record.is_rollback is True
        assert record.status == "rolled_back"

    def test_duplicate_start_execution_blocked(self, db, sample_user):
        PipelineVersioningService.start_execution(
            db=db, creator_id=sample_user.id, triggered_by="test1",
            algorithm_versions={"fe": "1.0"},
        )
        result = PipelineVersioningService.start_execution(
            db=db, creator_id=sample_user.id, triggered_by="test2",
            algorithm_versions={"fe": "1.0"},
        )
        assert "error" in result

    def test_duplicate_allowed_after_completion(self, db, sample_user):
        exec1 = PipelineVersioningService.start_execution(
            db=db, creator_id=sample_user.id, triggered_by="test1",
            algorithm_versions={"fe": "1.0"},
        )
        PipelineVersioningService.complete_execution(
            db=db, execution_id=exec1["execution_id"],
            overall_success=True, duration_seconds=1.0,
        )
        exec2 = PipelineVersioningService.start_execution(
            db=db, creator_id=sample_user.id, triggered_by="test2",
            algorithm_versions={"fe": "2.0"},
        )
        assert exec2["execution_id"] > exec1["execution_id"]

    def test_get_execution_history(self, db, sample_user):
        exec1 = PipelineVersioningService.start_execution(
            db=db, creator_id=sample_user.id, triggered_by="test1",
            algorithm_versions={"fe": "1.0"},
        )
        PipelineVersioningService.complete_execution(
            db=db, execution_id=exec1["execution_id"],
            overall_success=True, duration_seconds=1.0,
        )
        exec2 = PipelineVersioningService.start_execution(
            db=db, creator_id=sample_user.id, triggered_by="test2",
            algorithm_versions={"fe": "1.0"},
        )
        PipelineVersioningService.complete_execution(
            db=db, execution_id=exec2["execution_id"],
            overall_success=True, duration_seconds=2.0,
        )
        history = PipelineVersioningService.get_execution_history(
            db=db, creator_id=sample_user.id, limit=5,
        )
        assert len(history) == 2
        assert history[0]["id"] == exec2["execution_id"]

    def test_get_execution_history_empty(self, db, sample_user):
        assert PipelineVersioningService.get_execution_history(
            db=db, creator_id=99999, limit=5,
        ) == []

    def test_get_running_executions(self, db, sample_user):
        PipelineVersioningService.start_execution(
            db=db, creator_id=sample_user.id, triggered_by="test",
            algorithm_versions={"fe": "1.0"},
        )
        running = PipelineVersioningService.get_running_executions(
            db=db, creator_id=sample_user.id,
        )
        assert len(running) >= 1
        assert running[0]["status"] == "running"

    def test_mark_stage_complete_nonexistent(self, db, sample_user):
        result = PipelineVersioningService.mark_stage_complete(
            db=db, execution_id=99999,
            stage_name="test", result={},
        )
        assert "error" in result

    def test_mark_stage_failed_nonexistent(self, db, sample_user):
        result = PipelineVersioningService.mark_stage_failed(
            db=db, execution_id=99999,
            stage_name="test", error="err",
        )
        assert "error" in result

    def test_complete_execution_nonexistent(self, db, sample_user):
        result = PipelineVersioningService.complete_execution(
            db=db, execution_id=99999,
            overall_success=True, duration_seconds=1.0,
        )
        assert "error" in result

    def test_complete_execution_twice(self, db, sample_user):
        exec_result = PipelineVersioningService.start_execution(
            db=db, creator_id=sample_user.id, triggered_by="test",
            algorithm_versions={"fe": "1.0"},
        )
        PipelineVersioningService.complete_execution(
            db=db, execution_id=exec_result["execution_id"],
            overall_success=True, duration_seconds=1.0,
        )
        result = PipelineVersioningService.complete_execution(
            db=db, execution_id=exec_result["execution_id"],
            overall_success=True, duration_seconds=2.0,
        )
        assert result["status"] == "completed"

    def test_complete_execution_with_versions(self, db, sample_user):
        exec_result = PipelineVersioningService.start_execution(
            db=db, creator_id=sample_user.id, triggered_by="test",
            algorithm_versions={"fe": "1.0", "dna": "2.0"},
        )
        PipelineVersioningService.complete_execution(
            db=db, execution_id=exec_result["execution_id"],
            overall_success=True, duration_seconds=3.0,
            algorithm_versions={"fe": "1.0"},
            dna_version="2.0", prediction_version="1.5",
            evidence_version="1.0",
        )
        record = db.query(PipelineExecution).filter(
            PipelineExecution.id == exec_result["execution_id"],
        ).first()
        assert record.dna_version == "2.0"
        assert record.prediction_version == "1.5"

    def test_get_stage_definitions(self):
        stages = PipelineVersioningService.get_stage_definitions()
        assert "feature_extraction" in stages
        assert "creator_dna_update" in stages

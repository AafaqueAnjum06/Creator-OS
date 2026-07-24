import pytest
from datetime import datetime, timezone
from unittest.mock import Mock, patch

from app.services.intelligence_v2.pipeline_orchestrator_v2_service import PipelineOrchestratorV2Service
from app.services.intelligence_v2.pipeline_orchestrator_v2_service import STAGE_DEPENDENCIES, PIPELINE_STAGES


class TestPipelineOrchestratorV2Service:

    @patch("app.services.intelligence_v2.pipeline_orchestrator_v2_service.EvidenceDatabaseService.get_expired_evidence")
    @patch("app.services.intelligence_v2.pipeline_orchestrator_v2_service.ExperimentPlatformService.get_experiment_history")
    @patch("app.services.intelligence_v2.pipeline_orchestrator_v2_service.ChannelRepository.get_all_by_user_id")
    @patch("app.services.intelligence_v2.pipeline_orchestrator_v2_service.PipelineVersioningService.start_execution")
    @patch("app.services.intelligence_v2.pipeline_orchestrator_v2_service.PipelineVersioningService.complete_execution")
    @patch("app.services.intelligence_v2.pipeline_orchestrator_v2_service.PipelineVersioningService.mark_stage_complete")
    @patch("app.services.intelligence_v2.pipeline_orchestrator_v2_service.PipelineVersioningService.mark_stage_failed")
    @patch("app.services.intelligence_v2.pipeline_orchestrator_v2_service.FeatureExtractionEngineV2.extract_all")
    @patch("app.services.intelligence_v2.pipeline_orchestrator_v2_service.CreatorDNAV2Service.compute_dna")
    @patch("app.services.intelligence_v2.pipeline_orchestrator_v2_service.KnowledgeGraphV2Service.build_and_sync")
    @patch("app.services.intelligence_v2.pipeline_orchestrator_v2_service.DecisionEngineV2Service.compute_all_scores")
    @patch("app.services.intelligence_v2.pipeline_orchestrator_v2_service.ValidationFrameworkService.validate_all")
    @patch("app.services.intelligence_v2.pipeline_orchestrator_v2_service.ExecutiveIntelligenceV2Service.get_executive_intelligence")
    def test_run_full_pipeline_success(
        self, mock_exec, mock_val, mock_scores, mock_graph, mock_dna, mock_features,
        mock_stage_failed, mock_stage_complete, mock_complete_exec, mock_start_exec,
        mock_channels, mock_experiments, mock_expired,
    ):
        mock_start_exec.return_value = {"execution_id": 1, "status": "running"}
        mock_features.return_value = {"features": {"topic": {"value": "python", "confidence": 0.8}}}
        mock_dna.return_value = {"communication": {"clarity": {"score": 0.7}}}
        mock_graph.return_value = {"nodes_created": 5, "relationships_created": 8}
        mock_scores.return_value = {"topic_opportunity": {"score": 0.6}}
        mock_val.return_value = {"passed": True, "checks": {}}
        mock_exec.return_value = {"error": False, "data": {}}
        mock_channels.return_value = []
        mock_experiments.return_value = []
        mock_expired.return_value = []

        result = PipelineOrchestratorV2Service.run_full_pipeline(Mock(), 1)
        assert result["completed"] is True
        assert result["all_pass"] is True
        assert "feature_extraction" in result["stages"]
        assert result["stages"]["feature_extraction"]["status"] == "completed"

    @patch("app.services.intelligence_v2.pipeline_orchestrator_v2_service.PipelineVersioningService.start_execution")
    @patch("app.services.intelligence_v2.pipeline_orchestrator_v2_service.PipelineVersioningService.complete_execution")
    @patch("app.services.intelligence_v2.pipeline_orchestrator_v2_service.PipelineVersioningService.mark_stage_complete")
    @patch("app.services.intelligence_v2.pipeline_orchestrator_v2_service.PipelineVersioningService.mark_stage_failed")
    @patch("app.services.intelligence_v2.pipeline_orchestrator_v2_service.FeatureExtractionEngineV2.extract_all")
    def test_run_full_pipeline_feature_extraction_failure(
        self, mock_features, mock_stage_failed, mock_stage_complete,
        mock_complete_exec, mock_start_exec,
    ):
        mock_start_exec.return_value = {"execution_id": 1, "status": "running"}
        mock_features.side_effect = ValueError("Database connection failed")

        result = PipelineOrchestratorV2Service.run_full_pipeline(Mock(), 1)
        assert result["completed"] is True
        assert result["all_pass"] is False
        assert result["stages"]["feature_extraction"]["status"] == "failed"
        assert len(result["errors"]) > 0

    def test_pipeline_stages_defined(self):
        assert "raw_data" in PIPELINE_STAGES
        assert "feature_extraction" in PIPELINE_STAGES
        assert "creator_dna_update" in PIPELINE_STAGES
        assert "decision_scores" in PIPELINE_STAGES
        assert "executive_intelligence" in PIPELINE_STAGES
        assert "llm_communication" in PIPELINE_STAGES
        assert "ui" in PIPELINE_STAGES
        assert len(PIPELINE_STAGES) >= 14

    def test_version_defined(self):
        import app.services.intelligence_v2.pipeline_orchestrator_v2_service as module
        assert hasattr(module, "PIPELINE_ORCHESTRATOR_VERSION")

    def test_stage_definitions_returned(self):
        defs = PipelineOrchestratorV2Service.get_stage_definitions()
        assert "stages" in defs
        assert "dependencies" in defs
        assert "algorithm_versions" in defs
        assert defs["pipeline_version"] == "2.1"

    def test_critical_stages(self):
        assert PipelineOrchestratorV2Service._is_critical_stage("feature_extraction") is True
        assert PipelineOrchestratorV2Service._is_critical_stage("creator_dna_update") is True
        assert PipelineOrchestratorV2Service._is_critical_stage("decision_scores") is True
        assert PipelineOrchestratorV2Service._is_critical_stage("executive_intelligence") is True
        assert PipelineOrchestratorV2Service._is_critical_stage("ui") is False

    def test_stage_dependencies_topologically_sorted(self):
        sorted_stages = [s for s in PIPELINE_STAGES if s in STAGE_DEPENDENCIES]
        seen = {"raw_data"}
        for stage in sorted_stages:
            deps = STAGE_DEPENDENCIES.get(stage, set())
            for dep in deps:
                assert dep in seen, f"{stage} depends on {dep} which appears later"
            seen.add(stage)

    @patch("app.services.intelligence_v2.pipeline_orchestrator_v2_service.PipelineVersioningService.start_execution")
    @patch("app.services.intelligence_v2.pipeline_orchestrator_v2_service.PipelineVersioningService.complete_execution")
    @patch("app.services.intelligence_v2.pipeline_orchestrator_v2_service.PipelineVersioningService.mark_stage_complete")
    @patch("app.services.intelligence_v2.pipeline_orchestrator_v2_service.PipelineVersioningService.mark_stage_failed")
    def test_partial_pipeline_returns_result(self, mock_sf, mock_sc, mock_complete, mock_start):
        mock_start.return_value = {"execution_id": 1, "status": "running"}
        result = PipelineOrchestratorV2Service.run_partial_pipeline(
            Mock(), 1, stages=["normalization"],
        )
        assert result["completed"] is True

    def test_run_full_pipeline_with_real_db_creates_execution(self, db, sample_user):
        with patch("app.services.intelligence_v2.pipeline_orchestrator_v2_service.FeatureExtractionEngineV2.extract_all") as mock_fe:
            mock_fe.return_value = {"features": {}}
            with patch("app.services.intelligence_v2.pipeline_orchestrator_v2_service.CreatorDNAV2Service.compute_dna") as mock_dna:
                mock_dna.return_value = {"version": "2.1", "communication": {"clarity": {"score": 50}}}
                with patch("app.services.intelligence_v2.pipeline_orchestrator_v2_service.KnowledgeGraphV2Service.build_and_sync") as mock_kg:
                    mock_kg.return_value = {"nodes_created": 0}
                    with patch("app.services.intelligence_v2.pipeline_orchestrator_v2_service.DecisionEngineV2Service.compute_all_scores") as mock_scores:
                        mock_scores.return_value = {}
                        with patch("app.services.intelligence_v2.pipeline_orchestrator_v2_service.ValidationFrameworkService.validate_all") as mock_val:
                            mock_val.return_value = {"passed": True}
                            with patch("app.services.intelligence_v2.pipeline_orchestrator_v2_service.ExecutiveIntelligenceV2Service.get_executive_intelligence") as mock_exec:
                                mock_exec.return_value = {"error": False}

                                result = PipelineOrchestratorV2Service.run_full_pipeline(
                                    db=db, creator_id=sample_user.id,
                                )
                                assert result["completed"] is True
                                assert result["all_pass"] is True
                                assert result["execution_id"] > 0

                                from app.models.pipeline_execution import PipelineExecution
                                record = db.query(PipelineExecution).filter(
                                    PipelineExecution.id == result["execution_id"],
                                ).first()
                                assert record is not None
                                assert record.status == "completed"
                                assert record.overall_success is True

    def test_run_full_pipeline_creates_rollback_on_failure(self, db, sample_user):
        with patch("app.services.intelligence_v2.pipeline_orchestrator_v2_service.FeatureExtractionEngineV2.extract_all") as mock_fe:
            mock_fe.side_effect = ValueError("Critical failure")

            result = PipelineOrchestratorV2Service.run_full_pipeline(
                db=db, creator_id=sample_user.id,
            )
            assert result["completed"] is True
            assert result["all_pass"] is False
            assert result["execution_id"] > 0

            from app.models.pipeline_execution import PipelineExecution
            record = db.query(PipelineExecution).filter(
                PipelineExecution.id == result["execution_id"],
            ).first()
            assert record is not None
            assert record.is_rollback is True

    def test_run_partial_pipeline_with_real_db(self, db, sample_user):
        with patch("app.services.intelligence_v2.pipeline_orchestrator_v2_service.FeatureExtractionEngineV2.extract_all") as mock_fe:
            mock_fe.return_value = {"features": {"test": {"value": 1}}}

            result = PipelineOrchestratorV2Service.run_partial_pipeline(
                db=db, creator_id=sample_user.id,
                stages=["feature_extraction"],
            )
            assert result["completed"] is True
            assert result["execution_id"] > 0
            assert "feature_extraction" in result["stages"]

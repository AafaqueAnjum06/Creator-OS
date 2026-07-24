import pytest
from datetime import datetime, timezone
from unittest.mock import Mock, patch

from app.services.intelligence_v2.validation_framework_service import ValidationFrameworkService


class TestValidationFrameworkService:

    def test_validate_intelligence_object_valid(self):
        obj = {
            "current_situation": "Growing steadily",
            "what_changed": "New video format tested",
            "why": "Experiment with tutorials showed 20% higher retention",
            "biggest_opportunity": {"type": "topic_expansion"},
            "biggest_risk": {"type": "burnout"},
            "next_action": "Create more tutorial content",
            "supporting_evidence": {"metrics": {"avg_views": 5000}},
            "expected_outcome": "Increased views by 15%",
            "confidence": 0.75,
            "tradeoffs": "May reduce variety",
        }
        assert ValidationFrameworkService.validate_intelligence_object(obj) is True

    def test_validate_intelligence_object_missing_key(self):
        obj = {
            "current_situation": "Growing",
            "what_changed": "New format",
        }
        assert ValidationFrameworkService.validate_intelligence_object(obj) is False

    def test_validate_intelligence_object_invalid_confidence(self):
        obj = {
            "current_situation": "Growing",
            "what_changed": "New format",
            "why": "test",
            "biggest_opportunity": {"type": "test"},
            "biggest_risk": {"type": "test"},
            "next_action": "test",
            "supporting_evidence": {"metrics": {}},
            "expected_outcome": "test",
            "confidence": 1.5,
            "tradeoffs": "test",
        }
        assert ValidationFrameworkService.validate_intelligence_object(obj) is False

    def test_validate_intelligence_object_wrong_evidence_type(self):
        obj = {
            "current_situation": "Growing",
            "what_changed": "New format",
            "why": "test",
            "biggest_opportunity": {"type": "test"},
            "biggest_risk": {"type": "test"},
            "next_action": "test",
            "supporting_evidence": "not_a_dict",
            "expected_outcome": "test",
            "confidence": 0.5,
            "tradeoffs": "test",
        }
        assert ValidationFrameworkService.validate_intelligence_object(obj) is False

    def test_validate_decisions_no_scores(self):
        mock_db = Mock()
        with patch("app.services.intelligence_v2.validation_framework_service.CreatorDecisionScoresRepository.get_by_creator_id") as mock_get:
            mock_get.return_value = None
            result = ValidationFrameworkService._validate_decisions(mock_db, 1)
            assert result["passed"] is False

    def test_validate_decisions_with_scores(self):
        mock_db = Mock()
        with patch("app.services.intelligence_v2.validation_framework_service.CreatorDecisionScoresRepository.get_by_creator_id") as mock_get:
            mock_get.return_value = Mock(scores={
                "topic_opportunity": {"score": 0.5},
                "momentum": {"score": 0.7},
            })
            result = ValidationFrameworkService._validate_decisions(mock_db, 1)
            assert result["passed"] is True

    def test_validate_dna_evolution_no_data(self):
        mock_db = Mock()
        with patch("app.services.intelligence_v2.validation_framework_service.CreatorDNARepository.get_by_user_id") as mock_get:
            mock_get.return_value = None
            result = ValidationFrameworkService._validate_dna_evolution(mock_db, 1)
            assert result["passed"] is False

    def test_validate_memory_out_of_range(self):
        mock_db = Mock()
        with patch("app.services.intelligence_v2.validation_framework_service.CreatorMemoryRepository.get_by_user_id") as mock_get:
            memory_mock = Mock(importance_score=1.5)
            mock_get.return_value = [memory_mock]
            result = ValidationFrameworkService._validate_memory(mock_db, 1)
            assert len(result["issues"]) > 0

    def test_validate_memory_valid(self):
        mock_db = Mock()
        with patch("app.services.intelligence_v2.validation_framework_service.CreatorMemoryRepository.get_by_user_id") as mock_get:
            memory_mock = Mock(importance_score=0.5)
            mock_get.return_value = [memory_mock]
            result = ValidationFrameworkService._validate_memory(mock_db, 1)
            assert result["passed"] is True

    def test_validate_experiments_empty(self):
        mock_db = Mock()
        mock_db.query.return_value.filter.return_value.all.return_value = []
        result = ValidationFrameworkService._validate_experiments(mock_db, 1)
        assert result["passed"] is True

    def test_validate_all_returns_all_checks(self):
        mock_db = Mock()
        expected_checks = [
            "prediction_accuracy", "recommendation_quality", "evidence_completeness",
            "decision_consistency", "dna_evolution", "graph_integrity",
            "memory_correctness", "experiment_outcomes",
        ]
        with patch.multiple(
            "app.services.intelligence_v2.validation_framework_service.ValidationFrameworkService",
            _validate_predictions=Mock(return_value={"passed": True}),
            _validate_recommendations=Mock(return_value={"passed": True}),
            _validate_evidence=Mock(return_value={"passed": True}),
            _validate_decisions=Mock(return_value={"passed": True}),
            _validate_dna_evolution=Mock(return_value={"passed": True}),
            _validate_graph_integrity=Mock(return_value={"passed": True}),
            _validate_memory=Mock(return_value={"passed": True}),
            _validate_experiments=Mock(return_value={"passed": True}),
        ):
            result = ValidationFrameworkService.validate_all(mock_db, 1)
            assert result["passed"] is True
            for check in expected_checks:
                assert check in result["checks"]

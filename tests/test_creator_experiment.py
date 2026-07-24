import pytest
from datetime import datetime, timezone
from unittest.mock import patch

from app.models.creator_experiment import CreatorExperiment
from app.models.video import Video
from app.models.video_analytics import VideoAnalytics
from app.models.channel import Channel
from app.models.creator_knowledge_node import CreatorKnowledgeNode
from app.repositories.creator_experiment_repository import CreatorExperimentRepository
from app.repositories.creator_knowledge_repository import CreatorKnowledgeRepository
from app.services.creator_experiment_service import CreatorExperimentService


# ============================================================
# Fixtures
# ============================================================

@pytest.fixture
def sample_channel(db, sample_user):
    channel = Channel(
        youtube_channel_id="UC_exp_test",
        title="Experiment Test Channel",
        user_id=sample_user.id,
        subscriber_count=5000,
        video_count=20,
        view_count=200000,
    )
    db.add(channel)
    db.flush()
    db.refresh(channel)
    return channel


def _create_video_with_analytics(
    db, channel, youtube_id, title, views, likes=100, comments=10,
    published_at=None,
):
    v = Video(
        youtube_video_id=youtube_id,
        title=title,
        description="Description",
        duration=600,
        published_at=published_at or datetime(2026, 6, 1, tzinfo=timezone.utc),
        channel_id=channel.id,
    )
    db.add(v)
    db.flush()
    db.refresh(v)
    a = VideoAnalytics(
        video_id=v.id,
        views=views,
        likes=likes,
        comments=comments,
    )
    db.add(a)
    db.flush()
    return v, a


# ============================================================
# Database — Experiment Model
# ============================================================

class TestCreatorExperimentModel:

    def test_create_experiment(self, db, sample_user):
        exp = CreatorExperimentRepository.create(
            db,
            creator_id=sample_user.id,
            experiment_type="content_format",
            hypothesis="Tutorials perform better than vlogs",
        )
        assert exp.id is not None
        assert exp.experiment_type == "content_format"
        assert exp.hypothesis == "Tutorials perform better than vlogs"
        assert exp.status == "planned"
        assert exp.validation is None
        assert exp.video_id is None

    def test_experiment_types_validation(self):
        assert "content_format" in CreatorExperiment.EXPERIMENT_TYPES
        assert "hook_type" in CreatorExperiment.EXPERIMENT_TYPES
        assert "topic" in CreatorExperiment.EXPERIMENT_TYPES
        assert "style" in CreatorExperiment.EXPERIMENT_TYPES
        assert "difficulty_level" in CreatorExperiment.EXPERIMENT_TYPES
        assert "audience_targeting" in CreatorExperiment.EXPERIMENT_TYPES
        assert "structure_pattern" in CreatorExperiment.EXPERIMENT_TYPES
        assert "cta_strategy" in CreatorExperiment.EXPERIMENT_TYPES
        assert "general" in CreatorExperiment.EXPERIMENT_TYPES

    def test_statuses_validation(self):
        assert "planned" in CreatorExperiment.STATUSES
        assert "in_progress" in CreatorExperiment.STATUSES
        assert "evaluated" in CreatorExperiment.STATUSES
        assert "failed" in CreatorExperiment.STATUSES

    def test_validations_validation(self):
        assert "validated" in CreatorExperiment.VALIDATIONS
        assert "partially_validated" in CreatorExperiment.VALIDATIONS
        assert "failed" in CreatorExperiment.VALIDATIONS

    def test_experiment_with_video(self, db, sample_user, sample_channel):
        v, a = _create_video_with_analytics(
            db, sample_channel, "vid_exp_1", "Test Video", views=5000,
        )
        exp = CreatorExperimentRepository.create(
            db,
            creator_id=sample_user.id,
            experiment_type="topic",
            hypothesis="AI tutorials do well",
            video_id=v.id,
            expected_outcome={"views_comparison": "higher"},
        )
        assert exp.video_id == v.id
        assert exp.expected_outcome == {"views_comparison": "higher"}

    def test_update_experiment(self, db, sample_user):
        exp = CreatorExperimentRepository.create(
            db,
            creator_id=sample_user.id,
            experiment_type="hook_type",
            hypothesis="Storytelling hooks increase retention",
        )
        CreatorExperimentRepository.update(
            db, exp,
            status="evaluated",
            validation="validated",
            confidence_score=0.85,
            learning_summary="Storytelling hooks confirmed effective",
        )
        assert exp.status == "evaluated"
        assert exp.validation == "validated"
        assert exp.confidence_score == 0.85
        assert exp.learning_summary == "Storytelling hooks confirmed effective"

    def test_creator_isolation(self, db, sample_user):
        CreatorExperimentRepository.create(
            db,
            creator_id=sample_user.id,
            experiment_type="content_format",
            hypothesis="User A experiment",
        )
        other = CreatorExperimentRepository.get_by_creator_id(db, 99999)
        assert len(other) == 0

        user_exps = CreatorExperimentRepository.get_by_creator_id(db, sample_user.id)
        assert len(user_exps) == 1

    def test_get_by_creator_and_status(self, db, sample_user):
        CreatorExperimentRepository.create(
            db,
            creator_id=sample_user.id,
            experiment_type="topic",
            hypothesis="Experiment 1",
        )
        CreatorExperimentRepository.create(
            db,
            creator_id=sample_user.id,
            experiment_type="style",
            hypothesis="Experiment 2",
        )
        (
            db.query(CreatorExperiment)
            .filter(CreatorExperiment.creator_id == sample_user.id)
            .update({"status": "evaluated"})
        )
        db.flush()

        evaluated = CreatorExperimentRepository.get_by_creator_and_status(
            db, sample_user.id, "evaluated",
        )
        assert len(evaluated) == 2

        planned = CreatorExperimentRepository.get_by_creator_and_status(
            db, sample_user.id, "planned",
        )
        assert len(planned) == 0

    def test_get_pending_evaluation(self, db, sample_user, sample_channel):
        v, a = _create_video_with_analytics(
            db, sample_channel, "vid_pending", "Test", views=5000,
        )
        CreatorExperimentRepository.create(
            db,
            creator_id=sample_user.id,
            experiment_type="content_format",
            hypothesis="Pending test",
            video_id=v.id,
        )
        CreatorExperimentRepository.create(
            db,
            creator_id=sample_user.id,
            experiment_type="topic",
            hypothesis="No video",
        )

        pending = CreatorExperimentRepository.get_pending_evaluation(
            db, sample_user.id,
        )
        assert len(pending) == 1
        assert pending[0].hypothesis == "Pending test"

    def test_delete_experiment(self, db, sample_user):
        exp = CreatorExperimentRepository.create(
            db,
            creator_id=sample_user.id,
            experiment_type="general",
            hypothesis="To delete",
        )
        exp_id = exp.id
        CreatorExperimentRepository.delete(db, exp)
        assert CreatorExperimentRepository.get_by_id(db, exp_id) is None

    def test_delete_by_creator_id(self, db, sample_user):
        CreatorExperimentRepository.create(
            db,
            creator_id=sample_user.id,
            experiment_type="topic",
            hypothesis="Exp 1",
        )
        CreatorExperimentRepository.create(
            db,
            creator_id=sample_user.id,
            experiment_type="style",
            hypothesis="Exp 2",
        )
        CreatorExperimentRepository.delete_by_creator_id(db, sample_user.id)
        remaining = CreatorExperimentRepository.get_by_creator_id(db, sample_user.id)
        assert len(remaining) == 0

    def test_count_by_creator_and_type(self, db, sample_user):
        CreatorExperimentRepository.create(
            db,
            creator_id=sample_user.id,
            experiment_type="topic",
            hypothesis="Topic exp",
        )
        CreatorExperimentRepository.create(
            db,
            creator_id=sample_user.id,
            experiment_type="topic",
            hypothesis="Another topic",
        )
        CreatorExperimentRepository.create(
            db,
            creator_id=sample_user.id,
            experiment_type="style",
            hypothesis="Style exp",
        )
        assert CreatorExperimentRepository.count_by_creator_and_type(
            db, sample_user.id, "topic",
        ) == 2
        assert CreatorExperimentRepository.count_by_creator_and_type(
            db, sample_user.id, "style",
        ) == 1

    def test_count_by_creator_and_validation(self, db, sample_user):
        for i in range(3):
            exp = CreatorExperimentRepository.create(
                db,
                creator_id=sample_user.id,
                experiment_type="topic",
                hypothesis=f"Exp {i}",
            )
            CreatorExperimentRepository.update(db, exp, validation="validated", status="evaluated")
        for i in range(2):
            exp = CreatorExperimentRepository.create(
                db,
                creator_id=sample_user.id,
                experiment_type="style",
                hypothesis=f"Exp fail {i}",
            )
            CreatorExperimentRepository.update(db, exp, validation="failed", status="evaluated")

        assert CreatorExperimentRepository.count_by_creator_and_validation(
            db, sample_user.id, "validated",
        ) == 3
        assert CreatorExperimentRepository.count_by_creator_and_validation(
            db, sample_user.id, "failed",
        ) == 2


# ============================================================
# Service — Experiment Creation
# ============================================================

class TestCreatorExperimentCreation:

    def test_create_experiment_via_service(self, db, sample_user):
        exp = CreatorExperimentService.create_experiment(
            db,
            creator_id=sample_user.id,
            experiment_type="content_format",
            hypothesis="Tutorials outperform vlogs for this channel",
            expected_outcome={"views_comparison": "higher"},
        )
        assert exp.id is not None
        assert exp.experiment_type == "content_format"
        assert exp.status == "planned"
        assert exp.expected_outcome == {"views_comparison": "higher"}

    def test_duplicate_prevention(self, db, sample_user, sample_channel):
        v, a = _create_video_with_analytics(
            db, sample_channel, "vid_dup", "Test", views=5000,
        )
        hypothesis = "Storytelling hooks improve retention"

        first = CreatorExperimentService.create_experiment(
            db,
            creator_id=sample_user.id,
            experiment_type="hook_type",
            hypothesis=hypothesis,
            video_id=v.id,
        )
        second = CreatorExperimentService.create_experiment(
            db,
            creator_id=sample_user.id,
            experiment_type="hook_type",
            hypothesis=hypothesis,
            video_id=v.id,
        )
        assert first.id == second.id

        experiments = CreatorExperimentRepository.get_by_creator_id(db, sample_user.id)
        assert len(experiments) == 1

    def test_invalid_experiment_type_raises(self, db, sample_user):
        with pytest.raises(ValueError, match="Invalid experiment_type"):
            CreatorExperimentService.create_experiment(
                db,
                creator_id=sample_user.id,
                experiment_type="invalid_type",
                hypothesis="Test",
            )

    def test_missing_video_raises(self, db, sample_user):
        with pytest.raises(ValueError, match="Video not found"):
            CreatorExperimentService.create_experiment(
                db,
                creator_id=sample_user.id,
                experiment_type="topic",
                hypothesis="Test",
                video_id=99999,
            )

    def test_create_experiment_with_video(self, db, sample_user, sample_channel):
        v, a = _create_video_with_analytics(
            db, sample_channel, "vid_create", "Video", views=5000,
        )
        exp = CreatorExperimentService.create_experiment(
            db,
            creator_id=sample_user.id,
            experiment_type="topic",
            hypothesis="AI tutorials perform above average",
            video_id=v.id,
        )
        assert exp.video_id == v.id

    def test_experiment_type_cases(self, db, sample_user):
        for etype in CreatorExperiment.EXPERIMENT_TYPES:
            exp = CreatorExperimentService.create_experiment(
                db,
                creator_id=sample_user.id,
                experiment_type=etype,
                hypothesis=f"Testing {etype}",
            )
            assert exp.experiment_type == etype


# ============================================================
# Service — Outcome Evaluation
# ============================================================

class TestOutcomeEvaluation:

    def _setup_baseline(self, db, sample_channel, sample_user):
        """Create baseline analytics so the test has reference data."""
        for i in range(5):
            _create_video_with_analytics(
                db, sample_channel, f"vid_base_{i}", f"Baseline {i}",
                views=5000, likes=200, comments=30,
            )

    def test_evaluate_validated_experiment(self, db, sample_channel, sample_user):
        self._setup_baseline(db, sample_channel, sample_user)

        v, a = _create_video_with_analytics(
            db, sample_channel, "vid_test_good", "Test Video",
            views=10000, likes=400, comments=60,
        )
        exp = CreatorExperimentService.create_experiment(
            db,
            creator_id=sample_user.id,
            experiment_type="topic",
            hypothesis="AI tutorials perform above average",
            video_id=v.id,
            expected_outcome={"views_comparison": "higher"},
        )
        result = CreatorExperimentService.evaluate_experiment(db, exp.id)

        assert result["status"] == "evaluated"
        assert result["validation"] == "validated"
        assert result["confidence_score"] > 0.5
        assert result["actual_outcome"]["views_ratio"] > 1.0

    def test_evaluate_failed_experiment(self, db, sample_channel, sample_user):
        self._setup_baseline(db, sample_channel, sample_user)

        v, a = _create_video_with_analytics(
            db, sample_channel, "vid_test_bad", "Test Video",
            views=500, likes=10, comments=1,
        )
        exp = CreatorExperimentService.create_experiment(
            db,
            creator_id=sample_user.id,
            experiment_type="topic",
            hypothesis="AI tutorials perform above average",
            video_id=v.id,
            expected_outcome={"views_comparison": "higher"},
        )
        result = CreatorExperimentService.evaluate_experiment(db, exp.id)

        assert result["status"] == "evaluated"
        assert result["validation"] == "failed"
        assert result["confidence_score"] < 0.5

    def test_evaluate_neutral_result(self, db, sample_channel, sample_user):
        self._setup_baseline(db, sample_channel, sample_user)

        v, a = _create_video_with_analytics(
            db, sample_channel, "vid_test_neutral", "Test Video",
            views=5200, likes=210, comments=32,
        )
        exp = CreatorExperimentService.create_experiment(
            db,
            creator_id=sample_user.id,
            experiment_type="topic",
            hypothesis="AI tutorials perform above average",
            video_id=v.id,
            expected_outcome={"views_comparison": "higher"},
        )
        result = CreatorExperimentService.evaluate_experiment(db, exp.id)

        assert result["status"] == "evaluated"
        assert result["validation"] in ("neutral", "partially_validated")

    def test_evaluate_no_video_id(self, db, sample_user):
        exp = CreatorExperimentService.create_experiment(
            db,
            creator_id=sample_user.id,
            experiment_type="topic",
            hypothesis="Test",
        )
        with pytest.raises(ValueError, match="no video_id"):
            CreatorExperimentService.evaluate_experiment(db, exp.id)

    def test_evaluate_no_analytics(self, db, sample_user, sample_channel):
        v, a = _create_video_with_analytics(
            db, sample_channel, "vid_no_analytics", "No Analytics",
            views=5000,
        )
        exp = CreatorExperimentService.create_experiment(
            db,
            creator_id=sample_user.id,
            experiment_type="topic",
            hypothesis="Test",
            video_id=v.id,
        )
        db.delete(a)
        db.flush()

        with pytest.raises(ValueError, match="No analytics found"):
            CreatorExperimentService.evaluate_experiment(db, exp.id)

    def test_evaluate_insufficient_baseline(self, db, sample_user, sample_channel):
        v, a = _create_video_with_analytics(
            db, sample_channel, "vid_insufficient", "Test",
            views=10000,
        )
        exp = CreatorExperimentService.create_experiment(
            db,
            creator_id=sample_user.id,
            experiment_type="topic",
            hypothesis="Test",
            video_id=v.id,
        )
        result = CreatorExperimentService.evaluate_experiment(db, exp.id)

        assert result.get("error") == "insufficient_baseline_data"

    def test_experiment_not_found(self, db):
        with pytest.raises(ValueError, match="Experiment not found"):
            CreatorExperimentService.evaluate_experiment(db, 99999)

    def test_evaluate_lower_expectation(self, db, sample_channel, sample_user):
        self._setup_baseline(db, sample_channel, sample_user)

        v, a = _create_video_with_analytics(
            db, sample_channel, "vid_lower", "Test",
            views=1000, likes=40, comments=5,
        )
        exp = CreatorExperimentService.create_experiment(
            db,
            creator_id=sample_user.id,
            experiment_type="topic",
            hypothesis="Advanced content may have lower views",
            video_id=v.id,
            expected_outcome={"views_comparison": "lower"},
        )
        result = CreatorExperimentService.evaluate_experiment(db, exp.id)

        assert result["status"] == "evaluated"
        assert result["validation"] == "validated"


# ============================================================
# Service — Learning Generation
# ============================================================

class TestLearningGeneration:

    def _setup_baseline(self, db, sample_channel, sample_user):
        for i in range(5):
            _create_video_with_analytics(
                db, sample_channel, f"vid_base_learn_{i}", f"Baseline {i}",
                views=5000, likes=200, comments=30,
            )

    def _create_evaluated_experiment(self, db, sample_channel, sample_user, validation="validated"):
        self._setup_baseline(db, sample_channel, sample_user)
        v, a = _create_video_with_analytics(
            db, sample_channel, "vid_learn", "Test",
            views=10000, likes=400, comments=60,
        )
        exp = CreatorExperimentService.create_experiment(
            db,
            creator_id=sample_user.id,
            experiment_type="topic",
            hypothesis="AI tutorials perform above average",
            video_id=v.id,
            expected_outcome={"views_comparison": "higher"},
        )
        CreatorExperimentRepository.update(
            db, exp,
            status="evaluated",
            validation=validation,
            confidence_score=0.85,
            actual_outcome={"views": 10000, "avg_views": 5000},
            evaluated_at=datetime.now(timezone.utc).replace(tzinfo=None),
        )
        db.flush()
        return exp

    def test_generate_learning_creates_knowledge(self, db, sample_channel, sample_user):
        exp = self._create_evaluated_experiment(db, sample_channel, sample_user, "validated")

        result = CreatorExperimentService.generate_learning(db, exp.id)

        assert result["knowledge_created"] is True
        assert result["knowledge_id"] is not None
        assert "validated" in result["claim"].lower()

        node = CreatorKnowledgeRepository.get_by_id(db, result["knowledge_id"])
        assert node is not None
        assert node.knowledge_type == "winning_pattern"
        assert node.conditions.get("experiment_type") == "topic"

    def test_generate_learning_avoids_duplicates(self, db, sample_channel, sample_user):
        exp = self._create_evaluated_experiment(db, sample_channel, sample_user, "validated")

        first = CreatorExperimentService.generate_learning(db, exp.id)
        second = CreatorExperimentService.generate_learning(db, exp.id)

        assert first["knowledge_created"] is True
        assert second["knowledge_created"] is False
        assert second["knowledge_updated"] is True
        assert first["knowledge_id"] == second["knowledge_id"]

    def test_generate_learning_from_failed_experiment(self, db, sample_channel, sample_user):
        exp = self._create_evaluated_experiment(db, sample_channel, sample_user, "failed")

        result = CreatorExperimentService.generate_learning(db, exp.id)

        assert result["knowledge_created"] is True
        node = CreatorKnowledgeRepository.get_by_id(db, result["knowledge_id"])
        assert node.knowledge_type == "losing_pattern"

    def test_generate_learning_partially_validated(self, db, sample_channel, sample_user):
        exp = self._create_evaluated_experiment(db, sample_channel, sample_user, "partially_validated")

        result = CreatorExperimentService.generate_learning(db, exp.id)

        assert result["knowledge_created"] is True
        node = CreatorKnowledgeRepository.get_by_id(db, result["knowledge_id"])
        assert node.knowledge_type == "content_strategy"

    def test_generate_learning_not_evaluated(self, db, sample_user):
        exp = CreatorExperimentService.create_experiment(
            db,
            creator_id=sample_user.id,
            experiment_type="topic",
            hypothesis="Test",
        )
        with pytest.raises(ValueError, match="must be 'evaluated'"):
            CreatorExperimentService.generate_learning(db, exp.id)

    def test_generate_learning_no_validation(self, db, sample_user):
        exp = CreatorExperimentService.create_experiment(
            db,
            creator_id=sample_user.id,
            experiment_type="topic",
            hypothesis="Test",
        )
        CreatorExperimentRepository.update(db, exp, status="evaluated")
        with pytest.raises(ValueError, match="no validation"):
            CreatorExperimentService.generate_learning(db, exp.id)

    def test_confidence_calculation_in_learning(self, db, sample_channel, sample_user):
        exp = self._create_evaluated_experiment(db, sample_channel, sample_user, "validated")

        result = CreatorExperimentService.generate_learning(db, exp.id)

        assert result["confidence_score"] > 0


# ============================================================
# Service — evaluate_and_learn Pipeline
# ============================================================

class TestEvaluateAndLearn:

    def _setup_baseline(self, db, sample_channel, sample_user):
        for i in range(5):
            _create_video_with_analytics(
                db, sample_channel, f"vid_base_eal_{i}", f"Baseline {i}",
                views=5000, likes=200, comments=30,
            )

    def test_full_pipeline_validated(self, db, sample_channel, sample_user):
        self._setup_baseline(db, sample_channel, sample_user)
        v, a = _create_video_with_analytics(
            db, sample_channel, "vid_eal_good", "Test",
            views=12000, likes=500, comments=70,
        )
        exp = CreatorExperimentService.create_experiment(
            db,
            creator_id=sample_user.id,
            experiment_type="topic",
            hypothesis="AI tutorials outperform",
            video_id=v.id,
            expected_outcome={"views_comparison": "higher"},
        )
        result = CreatorExperimentService.evaluate_and_learn(db, exp.id)

        assert result["status"] == "evaluated"
        assert result["validation"] == "validated"
        assert result.get("knowledge_created") is True
        assert result.get("knowledge_id") is not None

    def test_full_pipeline_insufficient_data(self, db, sample_user, sample_channel):
        v, a = _create_video_with_analytics(
            db, sample_channel, "vid_eal_insuf", "Test", views=5000,
        )
        exp = CreatorExperimentService.create_experiment(
            db,
            creator_id=sample_user.id,
            experiment_type="topic",
            hypothesis="Test",
            video_id=v.id,
        )
        result = CreatorExperimentService.evaluate_and_learn(db, exp.id)

        assert result.get("error") == "insufficient_baseline_data"

    def test_evaluate_pending_experiments(self, db, sample_channel, sample_user):
        self._setup_baseline(db, sample_channel, sample_user)
        v1, a1 = _create_video_with_analytics(
            db, sample_channel, "vid_pend_1", "Test 1",
            views=10000, likes=400, comments=60,
        )
        v2, a2 = _create_video_with_analytics(
            db, sample_channel, "vid_pend_2", "Test 2",
            views=15000, likes=600, comments=90,
        )
        CreatorExperimentService.create_experiment(
            db,
            creator_id=sample_user.id,
            experiment_type="topic",
            hypothesis="Exp 1",
            video_id=v1.id,
            expected_outcome={"views_comparison": "higher"},
        )
        CreatorExperimentService.create_experiment(
            db,
            creator_id=sample_user.id,
            experiment_type="style",
            hypothesis="Exp 2",
            video_id=v2.id,
            expected_outcome={"views_comparison": "higher"},
        )
        results = CreatorExperimentService.evaluate_pending_experiments(
            db, sample_user.id,
        )
        assert len(results) == 2
        for r in results:
            assert r.get("status") == "evaluated" or r.get("error")


# ============================================================
# Memory Integration
# ============================================================

class TestExperimentMemoryIntegration:

    def test_validated_experiment_creates_memory(self, db, sample_channel, sample_user):
        from app.models.creator_memory import CreatorMemory
        from app.repositories.creator_memory_repository import CreatorMemoryRepository

        for i in range(5):
            _create_video_with_analytics(
                db, sample_channel, f"vid_mem_base_{i}", f"Baseline {i}",
                views=5000, likes=200, comments=30,
            )
        v, a = _create_video_with_analytics(
            db, sample_channel, "vid_mem_test", "Test",
            views=10000, likes=400, comments=60,
        )
        exp = CreatorExperimentService.create_experiment(
            db,
            creator_id=sample_user.id,
            experiment_type="topic",
            hypothesis="Memory integration",
            video_id=v.id,
            expected_outcome={"views_comparison": "higher"},
        )
        CreatorExperimentService.evaluate_and_learn(db, exp.id)

        memories = CreatorMemoryRepository.get_by_source(
            db, sample_user.id, "experiment_engine",
        )
        assert len(memories) >= 1
        assert memories[0].memory_type == "successful_strategy"


# ============================================================
# Cascades & Isolation
# ============================================================

class TestExperimentIsolation:

    def test_creator_isolation(self, db, sample_user):
        from app.models.user import User

        user2 = User(
            google_id="test_exp_456",
            email="exp2@example.com",
            name="User Two",
        )
        db.add(user2)
        db.flush()

        CreatorExperimentRepository.create(
            db,
            creator_id=sample_user.id,
            experiment_type="topic",
            hypothesis="Creator A experiment",
        )
        CreatorExperimentRepository.create(
            db,
            creator_id=user2.id,
            experiment_type="topic",
            hypothesis="Creator B experiment",
        )

        a_exps = CreatorExperimentRepository.get_by_creator_id(db, sample_user.id)
        b_exps = CreatorExperimentRepository.get_by_creator_id(db, user2.id)

        assert len(a_exps) == 1
        assert len(b_exps) == 1
        assert a_exps[0].hypothesis != b_exps[0].hypothesis
        assert a_exps[0].creator_id != b_exps[0].creator_id

    def test_video_cascade_set_null(self, db, sample_user, sample_channel):
        v, a = _create_video_with_analytics(
            db, sample_channel, "vid_cascade", "Test", views=5000,
        )
        exp = CreatorExperimentRepository.create(
            db,
            creator_id=sample_user.id,
            experiment_type="topic",
            hypothesis="Cascade test",
            video_id=v.id,
        )
        assert exp.video_id is not None

        db.delete(v)
        db.flush()

        db.refresh(exp)
        assert exp.video_id is None

    def test_user_cascade_definition(self, db, sample_user):
        exp = CreatorExperimentRepository.create(
            db,
            creator_id=sample_user.id,
            experiment_type="topic",
            hypothesis="Cascade",
        )
        assert exp.creator_id == sample_user.id

        from sqlalchemy import inspect
        insp = inspect(db.bind)
        fks = insp.get_foreign_keys("creator_experiments")
        user_fk = next((fk for fk in fks if any(c == "creator_id" for c in fk["constrained_columns"])), None)
        assert user_fk is not None
        assert user_fk["referred_table"] == "users"
        assert "CASCADE" in user_fk.get("options", {}).get("ondelete", "").upper()



# ============================================================
# Edge Cases
# ============================================================

class TestExperimentEdgeCases:

    def test_get_by_video_id(self, db, sample_user, sample_channel):
        v, a = _create_video_with_analytics(
            db, sample_channel, "vid_edge", "Test", views=5000,
        )
        CreatorExperimentRepository.create(
            db,
            creator_id=sample_user.id,
            experiment_type="topic",
            hypothesis="Edge case 1",
            video_id=v.id,
        )
        CreatorExperimentRepository.create(
            db,
            creator_id=sample_user.id,
            experiment_type="style",
            hypothesis="Edge case 2",
            video_id=v.id,
        )

        exps = CreatorExperimentRepository.get_by_video_id(db, v.id)
        assert len(exps) == 2

    def test_get_evaluated_experiments(self, db, sample_user):
        for i in range(3):
            exp = CreatorExperimentRepository.create(
                db,
                creator_id=sample_user.id,
                experiment_type="topic",
                hypothesis=f"Exp {i}",
            )
            CreatorExperimentRepository.update(db, exp, status="evaluated")

        evaluated = CreatorExperimentRepository.get_evaluated_experiments(
            db, sample_user.id,
        )
        assert len(evaluated) == 3
        for e in evaluated:
            assert e.status == "evaluated"

    def test_create_with_full_expected_outcome(self, db, sample_user, sample_channel):
        v, a = _create_video_with_analytics(
            db, sample_channel, "vid_full", "Full", views=5000,
        )
        exp = CreatorExperimentService.create_experiment(
            db,
            creator_id=sample_user.id,
            experiment_type="hook_type",
            hypothesis="Storytelling hooks drive higher engagement",
            video_id=v.id,
            expected_outcome={
                "views_comparison": "higher",
                "min_views": 8000,
                "min_like_ratio": 0.05,
            },
        )
        assert exp.expected_outcome["views_comparison"] == "higher"
        assert exp.expected_outcome["min_views"] == 8000

    def test_long_hypothesis(self, db, sample_user):
        long_hypothesis = "This is a very long hypothesis " * 20
        exp = CreatorExperimentService.create_experiment(
            db,
            creator_id=sample_user.id,
            experiment_type="general",
            hypothesis=long_hypothesis,
        )
        assert len(exp.hypothesis) == len(long_hypothesis)

    def test_empty_expected_outcome(self, db, sample_user, sample_channel):
        for i in range(5):
            _create_video_with_analytics(
                db, sample_channel, f"vid_empty_base_{i}", f"Base {i}",
                views=5000, likes=200, comments=30,
            )
        v, a = _create_video_with_analytics(
            db, sample_channel, "vid_empty_outcome", "Test", views=5000,
        )
        exp = CreatorExperimentService.create_experiment(
            db,
            creator_id=sample_user.id,
            experiment_type="general",
            hypothesis="No expected outcome",
            video_id=v.id,
        )
        assert exp.expected_outcome == {}

        result = CreatorExperimentService.evaluate_and_learn(db, exp.id)

        assert result.get("validation") is not None
        assert result.get("status") == "evaluated"
        assert result.get("knowledge_created") is not None

from datetime import datetime, timezone
from unittest.mock import Mock

from app.services.intelligence_v2.creator_dna_v2_service import CreatorDNAV2Service


class TestCreatorDNAV2Service:

    def setup_method(self):
        self.mock_videos = [
            Mock(id=1, title="How to Code in Python", duration=600, published_at=datetime(2025, 1, 1, tzinfo=timezone.utc), views=5000, likes=400, comments=50),
            Mock(id=2, title="Python Tips and Tricks", duration=300, published_at=datetime(2025, 2, 1, tzinfo=timezone.utc), views=3000, likes=250, comments=30),
            Mock(id=3, title="JavaScript for Beginners", duration=900, published_at=datetime(2025, 3, 1, tzinfo=timezone.utc), views=8000, likes=600, comments=80),
            Mock(id=4, title="Advanced React Patterns", duration=1200, published_at=datetime(2025, 4, 1, tzinfo=timezone.utc), views=12000, likes=900, comments=120),
            Mock(id=5, title="CSS Grid Masterclass", duration=480, published_at=datetime(2025, 5, 1, tzinfo=timezone.utc), views=2000, likes=150, comments=20),
        ]

    def test_compute_communication_dna(self):
        dna = CreatorDNAV2Service._compute_communication_dna(self.mock_videos)
        assert "clarity" in dna
        assert "conciseness" in dna
        assert "score" in dna["clarity"]
        assert "label" in dna["clarity"]

    def test_compute_teaching_dna(self):
        dna = CreatorDNAV2Service._compute_teaching_dna(self.mock_videos)
        assert "depth" in dna
        assert "structure" in dna

    def test_compute_growth_dna(self):
        dna = CreatorDNAV2Service._compute_growth_dna(self.mock_videos)
        assert "momentum" in dna
        assert "scalability" in dna

    def test_compute_audience_dna(self):
        dna = CreatorDNAV2Service._compute_audience_dna(self.mock_videos)
        assert "engagement" in dna
        assert "loyalty" in dna

    def test_compute_experimentation_dna(self):
        dna = CreatorDNAV2Service._compute_experimentation_dna(self.mock_videos)
        assert "risk_tolerance" in dna
        assert "format_variety" in dna

    def test_compute_authority_dna(self):
        dna = CreatorDNAV2Service._compute_authority_dna(self.mock_videos)
        assert "expertise_depth" in dna
        assert "niche_dominance" in dna

    def test_compute_psychology_dna(self):
        dna = CreatorDNAV2Service._compute_psychology_dna(self.mock_videos)
        assert "curiosity_drive" in dna
        assert "emotional_appeal" in dna

    def test_compute_consistency_dna(self):
        dna = CreatorDNAV2Service._compute_consistency_dna(self.mock_videos)
        assert "publishing_reliability" in dna
        assert "quality_consistency" in dna

    def test_compute_learning_dna(self):
        dna = CreatorDNAV2Service._compute_learning_dna(self.mock_videos)
        assert "adaptability" in dna
        assert "improvement_rate" in dna

    def test_empty_dna_structure(self):
        empty = CreatorDNAV2Service._empty_dna()
        for module in ["communication", "teaching", "editing", "storytelling", "audience", "growth", "experimentation", "business", "authority", "brand", "psychology", "consistency", "learning", "decision"]:
            assert module in empty

    def test_diff_dna_no_changes(self):
        snapshot_a = {"communication": {"clarity": {"score": 50}}, "teaching": {"depth": {"score": 60}}}
        snapshot_b = {"communication": {"clarity": {"score": 50}}, "teaching": {"depth": {"score": 60}}}
        result = CreatorDNAV2Service.diff_dna(snapshot_a, snapshot_b)
        assert result["changed_modules"] == 0
        assert result["total_changes"] == 0

    def test_diff_dna_with_changes(self):
        snapshot_a = {"communication": {"clarity": {"score": 50}}, "teaching": {"depth": {"score": 60}}}
        snapshot_b = {"communication": {"clarity": {"score": 70}}, "teaching": {"depth": {"score": 60}}}
        result = CreatorDNAV2Service.diff_dna(snapshot_a, snapshot_b)
        assert result["changed_modules"] == 1
        assert result["total_changes"] == 1
        assert result["details"]["communication"]["clarity"]["from"] == 50
        assert result["details"]["communication"]["clarity"]["to"] == 70

    def test_diff_dna_module_added(self):
        snapshot_a = {"communication": {"clarity": {"score": 50}}}
        snapshot_b = {"communication": {"clarity": {"score": 50}}, "teaching": {"depth": {"score": 60}}}
        result = CreatorDNAV2Service.diff_dna(snapshot_a, snapshot_b)
        # teaching was added, but since score_a is None for it, it's not counted as a change
        # The code only diffs when both scores are not None
        assert result["total_changes"] == 0

    def test_persist_dna_features_stores_in_feature_store(self, db, sample_user):
        dna = {
            "communication": {"clarity": {"score": 80, "confidence": 0.7, "label": "Clear"}},
            "teaching": {"depth": {"score": 60, "confidence": 0.5, "label": "In-depth"}},
            "version": "2.1",
            "video_count": 5,
        }
        CreatorDNAV2Service._persist_dna_features(
            db=db, creator_id=sample_user.id, dna=dna,
            pipeline_execution_id=None,
        )

        from app.services.intelligence_v2.feature_store_service import (
            FeatureStoreService,
        )
        comm = FeatureStoreService.get_latest(
            db, sample_user.id, "dna_module_communication",
        )
        assert comm is not None
        clarity = FeatureStoreService.get_latest(
            db, sample_user.id, "dna_trait_communication_clarity",
        )
        assert clarity is not None
        assert clarity["value"] == 80

    def test_get_dna_snapshot_no_data(self, db, sample_user):
        snapshot = CreatorDNAV2Service.get_dna_snapshot(db, sample_user.id)
        assert snapshot is None

    def test_get_dna_snapshot_after_persist(self, db, sample_user):
        dna = {
            "communication": {"clarity": {"score": 85, "confidence": 0.8, "label": "Clear"}},
            "version": "2.1",
            "video_count": 10,
        }
        CreatorDNAV2Service._persist_dna_features(
            db=db, creator_id=sample_user.id, dna=dna,
        )

        snapshot = CreatorDNAV2Service.get_dna_snapshot(db, sample_user.id)
        assert snapshot is not None
        assert "communication" in snapshot

    def test_get_dna_history(self, db, sample_user):
        dna = {
            "communication": {"clarity": {"score": 80, "confidence": 0.7, "label": "Clear"}},
            "version": "2.1",
            "video_count": 5,
        }
        CreatorDNAV2Service._persist_dna_features(
            db=db, creator_id=sample_user.id, dna=dna,
        )

        history = CreatorDNAV2Service.get_dna_history(
            db, sample_user.id, module_name="communication",
        )
        assert len(history) >= 1

    def test_get_dna_history_all_modules(self, db, sample_user):
        dna = {
            "communication": {"clarity": {"score": 80, "confidence": 0.7, "label": "Clear"}},
            "teaching": {"depth": {"score": 60, "confidence": 0.5, "label": "In-depth"}},
            "version": "2.1",
            "video_count": 5,
        }
        CreatorDNAV2Service._persist_dna_features(
            db=db, creator_id=sample_user.id, dna=dna,
        )

        history = CreatorDNAV2Service.get_dna_history(
            db, sample_user.id, limit=5,
        )
        assert len(history) >= 1

    def test_get_dna_snapshot_by_execution_id(self, db, sample_user):
        dna = {
            "communication": {"clarity": {"score": 90, "confidence": 0.9, "label": "Clear"}},
            "version": "2.1",
            "video_count": 5,
        }
        CreatorDNAV2Service._persist_dna_features(
            db=db, creator_id=sample_user.id, dna=dna,
            pipeline_execution_id=101,
        )

        snapshot = CreatorDNAV2Service.get_dna_snapshot(
            db, sample_user.id, execution_id=101,
        )
        assert snapshot is not None

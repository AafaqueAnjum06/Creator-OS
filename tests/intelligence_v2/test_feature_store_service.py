import pytest

from app.services.intelligence_v2.feature_store_service import FeatureStoreService


class TestFeatureStoreService:

    def test_store_and_retrieve_numeric_feature(self, db, sample_user):
        result = FeatureStoreService.store_feature(
            db=db, creator_id=sample_user.id,
            feature_name="test_numeric", feature_category="test",
            value=42.5, confidence=0.85, data_source="test", algorithm_version="1.0",
        )
        assert result["feature_name"] == "test_numeric"
        assert result["value"] == 42.5
        assert result["confidence"] == 0.85

        latest = FeatureStoreService.get_latest(db, sample_user.id, "test_numeric")
        assert latest is not None
        assert latest["value"] == 42.5

    def test_store_and_retrieve_string_feature(self, db, sample_user):
        result = FeatureStoreService.store_feature(
            db=db, creator_id=sample_user.id,
            feature_name="test_string", feature_category="test",
            value="hello_world", confidence=0.9, data_source="test",
        )
        assert result["value"] == "hello_world"

        latest = FeatureStoreService.get_latest(db, sample_user.id, "test_string")
        assert latest["value"] == "hello_world"

    def test_store_and_retrieve_json_feature(self, db, sample_user):
        json_val = {"key": "value", "nested": [1, 2, 3]}
        result = FeatureStoreService.store_feature(
            db=db, creator_id=sample_user.id,
            feature_name="test_json", feature_category="test",
            value=json_val, confidence=0.7, data_source="test",
        )
        assert result["value"] == json_val

        latest = FeatureStoreService.get_latest(db, sample_user.id, "test_json")
        assert latest["value"] == json_val

    def test_get_latest_returns_none_for_missing(self, db, sample_user):
        assert FeatureStoreService.get_latest(db, sample_user.id, "nonexistent") is None

    def test_get_history_returns_ordered_records(self, db, sample_user):
        for i in range(5):
            FeatureStoreService.store_feature(
                db=db, creator_id=sample_user.id,
                feature_name="hist_feat", feature_category="test",
                value=float(i), confidence=0.5, data_source="test",
            )
        history = FeatureStoreService.get_history(db, sample_user.id, "hist_feat", limit=10)
        assert len(history) == 5
        values = [h["value"] for h in history]
        assert values == [4.0, 3.0, 2.0, 1.0, 0.0]

    def test_get_history_respects_limit(self, db, sample_user):
        for i in range(10):
            FeatureStoreService.store_feature(
                db=db, creator_id=sample_user.id,
                feature_name="hist_limit", feature_category="test",
                value=float(i), confidence=0.5, data_source="test",
            )
        assert len(FeatureStoreService.get_history(db, sample_user.id, "hist_limit", limit=3)) == 3

    def test_record_and_retrieve_lineage(self, db, sample_user):
        FeatureStoreService.store_feature(
            db=db, creator_id=sample_user.id,
            feature_name="output_feat", feature_category="test",
            value=100.0, confidence=0.9, data_source="test",
        )
        lineage = FeatureStoreService.record_lineage(
            db=db, creator_id=sample_user.id,
            output_feature="output_feat",
            input_features=[{"feature": "input_a", "source": "raw_data"},
                            {"feature": "input_b", "source": "derived"}],
            transformation="weighted_sum", algorithm_version="1.0",
        )
        assert lineage["output_feature"] == "output_feat"
        assert lineage["transformation"] == "weighted_sum"

        retrieved = FeatureStoreService.get_lineage(db, sample_user.id, "output_feat")
        assert len(retrieved) == 1
        assert retrieved[0]["transformation"] == "weighted_sum"

    def test_lineage_with_multiple_entries(self, db, sample_user):
        FeatureStoreService.store_feature(
            db=db, creator_id=sample_user.id,
            feature_name="multi_out", feature_category="test",
            value=200.0, confidence=0.9, data_source="test",
        )
        for i in range(3):
            FeatureStoreService.record_lineage(
                db=db, creator_id=sample_user.id,
                output_feature="multi_out",
                input_features=[{"feature": f"in_{i}", "source": "test"}],
                transformation=f"transform_{i}", algorithm_version="1.0",
            )
        assert len(FeatureStoreService.get_lineage(db, sample_user.id, "multi_out")) == 3

    def test_get_provenance_includes_all(self, db, sample_user):
        FeatureStoreService.store_feature(
            db=db, creator_id=sample_user.id,
            feature_name="prov_feat", feature_category="test",
            value=50.0, confidence=0.8, data_source="test",
        )
        FeatureStoreService.record_lineage(
            db=db, creator_id=sample_user.id,
            output_feature="prov_feat",
            input_features=[{"feature": "base_feat", "source": "raw"}],
            transformation="normalize", algorithm_version="1.0",
        )
        provenance = FeatureStoreService.get_provenance(db, sample_user.id, "prov_feat")
        assert provenance["feature"] == "prov_feat"
        assert provenance["current"] is not None
        assert len(provenance["lineage"]) == 1
        assert len(provenance["provenance_chain"]) >= 1

    def test_check_freshness(self, db, sample_user):
        FeatureStoreService.store_feature(
            db=db, creator_id=sample_user.id,
            feature_name="fresh_feat", feature_category="test",
            value=1.0, confidence=0.9, data_source="test",
        )
        freshness = FeatureStoreService.check_freshness(
            db, sample_user.id, ["fresh_feat"], max_age_hours=24,
        )
        assert freshness["fresh_feat"]["fresh"] is True

    def test_check_freshness_never_computed(self, db, sample_user):
        freshness = FeatureStoreService.check_freshness(
            db, sample_user.id, ["never_computed"], max_age_hours=24,
        )
        assert freshness["never_computed"]["fresh"] is False
        assert freshness["never_computed"]["reason"] == "never_computed"

    def test_get_latest_scoped_to_creator(self, db, sample_user):
        FeatureStoreService.store_feature(
            db=db, creator_id=sample_user.id,
            feature_name="scoped", feature_category="test",
            value=1.0, confidence=0.5, data_source="test",
        )
        assert FeatureStoreService.get_latest(db, 99999, "scoped") is None

    def test_get_lineage_empty_for_new_feature(self, db, sample_user):
        assert FeatureStoreService.get_lineage(db, sample_user.id, "never_recorded") == []

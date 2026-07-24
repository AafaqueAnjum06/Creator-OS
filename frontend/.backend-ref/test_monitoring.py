import pytest
from sqlalchemy.orm import Session

from app.models.system_metric import SystemMetric
from app.repositories.system_metric_repository import SystemMetricRepository
from datetime import datetime, timezone, timedelta

from app.services.metrics_service import (
    track_api_time,
    track_api_error,
    track_llm_call,
    track_job_duration,
    track_sync_duration,
    track_analysis_duration,
    MetricsService,
)


class TestSystemMetricModel:
    def test_system_metric_fields(self, db: Session):
        metric = SystemMetric(metric_name="test.metric", metric_value=42.5)
        db.add(metric)
        db.flush()
        assert metric.id is not None
        assert metric.metric_name == "test.metric"
        assert metric.metric_value == 42.5
        assert metric.created_at is not None


class TestSystemMetricRepository:
    def test_record_and_retrieve(self, db: Session):
        SystemMetricRepository.record(db, "api.test.response_time_ms", 150.0)
        results = SystemMetricRepository.get_by_name(db, "api.test.response_time_ms")
        assert len(results) == 1
        assert results[0].metric_value == 150.0

    def test_record_multiple_values(self, db: Session):
        for v in [10.0, 20.0, 30.0]:
            SystemMetricRepository.record(db, "api.counter", v)
        results = SystemMetricRepository.get_by_name(db, "api.counter")
        assert len(results) == 3

    def test_get_latest_by_name(self, db: Session):
        now = datetime.now(timezone.utc)
        entry1 = SystemMetricRepository.record(db, "api.latest_test", 100.0)
        entry1.created_at = now - timedelta(seconds=10)
        entry2 = SystemMetricRepository.record(db, "api.latest_test", 200.0)
        entry2.created_at = now
        db.flush()
        latest = SystemMetricRepository.get_latest_by_name(db, "api.latest_test")
        assert latest is not None
        assert latest.metric_value == 200.0

    def test_get_latest_by_name_nonexistent(self, db: Session):
        latest = SystemMetricRepository.get_latest_by_name(db, "nonexistent.metric")
        assert latest is None

    def test_get_all_metric_names(self, db: Session):
        SystemMetricRepository.record(db, "metric.a", 1.0)
        SystemMetricRepository.record(db, "metric.b", 2.0)
        names = SystemMetricRepository.get_all_metric_names(db)
        assert "metric.a" in names
        assert "metric.b" in names

    def test_get_all_metric_names_empty(self, db: Session):
        names = SystemMetricRepository.get_all_metric_names(db)
        assert names == []

    def test_get_average_in_range(self, db: Session):
        for v in [10.0, 20.0, 30.0]:
            SystemMetricRepository.record(db, "api.avg_test", v)
        avg = SystemMetricRepository.get_average_in_range(db, "api.avg_test", "2000-01-01")
        assert avg is not None
        assert avg == 20.0

    def test_get_average_in_range_empty(self, db: Session):
        avg = SystemMetricRepository.get_average_in_range(db, "nonexistent", "2000-01-01")
        assert avg is None


class TestMetricsTrackingFunctions:
    def test_track_api_time(self, db: Session):
        track_api_time(db, "test_endpoint", 50.0)
        results = SystemMetricRepository.get_by_name(db, "api.test_endpoint.response_time_ms")
        assert len(results) == 1
        assert results[0].metric_value == 50.0
        request_count = SystemMetricRepository.get_by_name(db, "api.request_count")
        assert len(request_count) == 1

    def test_track_api_error(self, db: Session):
        track_api_error(db, "test_endpoint")
        error_total = SystemMetricRepository.get_by_name(db, "api.error_count")
        assert len(error_total) == 1
        error_endpoint = SystemMetricRepository.get_by_name(db, "api.test_endpoint.error_count")
        assert len(error_endpoint) == 1

    def test_track_llm_call_success(self, db: Session):
        track_llm_call(db, "gemini", True)
        call_count = SystemMetricRepository.get_by_name(db, "llm.gemini.call_count")
        assert len(call_count) == 1
        failure_count = SystemMetricRepository.get_by_name(db, "llm.gemini.failure_count")
        assert len(failure_count) == 0

    def test_track_llm_call_failure(self, db: Session):
        track_llm_call(db, "gemini", False)
        call_count = SystemMetricRepository.get_by_name(db, "llm.gemini.call_count")
        assert len(call_count) == 1
        failure_count = SystemMetricRepository.get_by_name(db, "llm.gemini.failure_count")
        assert len(failure_count) == 1
        total_failures = SystemMetricRepository.get_by_name(db, "llm.total_failure_count")
        assert len(total_failures) == 1

    def test_track_job_duration(self, db: Session):
        track_job_duration(db, "sync", 5000.0)
        results = SystemMetricRepository.get_by_name(db, "job.sync.duration_ms")
        assert len(results) == 1
        assert results[0].metric_value == 5000.0

    def test_track_sync_duration(self, db: Session):
        track_sync_duration(db, 3000.0)
        results = SystemMetricRepository.get_by_name(db, "job.sync.duration_ms")
        assert len(results) == 1
        assert results[0].metric_value == 3000.0

    def test_track_analysis_duration(self, db: Session):
        track_analysis_duration(db, 10000.0)
        results = SystemMetricRepository.get_by_name(db, "job.analysis.duration_ms")
        assert len(results) == 1
        assert results[0].metric_value == 10000.0

    def test_track_api_time_does_not_raise_on_error(self, db: Session):
        track_api_time(db, None, 50.0)


class TestMetricsService:
    def test_get_dashboard_empty(self, db: Session):
        dashboard = MetricsService.get_dashboard(db)
        assert dashboard["metrics"] == {}
        assert dashboard["total_metrics"] == 0

    def test_get_dashboard_with_metrics(self, db: Session):
        SystemMetricRepository.record(db, "api.test.value", 100.0)
        dashboard = MetricsService.get_dashboard(db)
        assert dashboard["total_metrics"] == 1
        assert dashboard["metrics"].get("api.test.value") == 100.0

    def test_get_metric(self, db: Session):
        SystemMetricRepository.record(db, "api.custom", 42.0)
        entries = MetricsService.get_metric(db, "api.custom")
        assert len(entries) == 1
        assert entries[0]["metric_value"] == 42.0
        assert "metric_name" in entries[0]
        assert "created_at" in entries[0]

    def test_get_metric_nonexistent(self, db: Session):
        entries = MetricsService.get_metric(db, "nonexistent")
        assert entries == []

    def test_get_all_metric_names(self, db: Session):
        SystemMetricRepository.record(db, "metric.x", 1.0)
        SystemMetricRepository.record(db, "metric.y", 2.0)
        names = MetricsService.get_all_metric_names(db)
        assert "metric.x" in names
        assert "metric.y" in names


class TestMetricsAPIEndpoints:
    def test_metrics_dashboard_authenticated(self, client, db):
        SystemMetricRepository.record(db, "api.test.value", 100.0)
        db.flush()
        response = client.get("/api/v1/metrics/dashboard")
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True
        assert "total_metrics" in data["data"]

    def test_metrics_names_authenticated(self, client, db):
        SystemMetricRepository.record(db, "api.name.test", 1.0)
        db.flush()
        response = client.get("/api/v1/metrics/names")
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is True

    def test_metrics_dashboard_public(self, client_no_auth):
        response = client_no_auth.get("/api/v1/metrics/dashboard")
        assert response.status_code == 200

"""
Locust load testing for Creator Analytics Assistant V2.

Usage:
    locust -f loadtests/locustfile.py --host=https://your-domain.com --users=100 --spawn-rate=10

Requires:
    - LOCUST_TOKEN env var set to a valid JWT for a test user
    - Generate one via: python -c "from app.core.security import create_access_token; print(create_access_token(subject='<test_user_id>'))"

User Classes:
    - AnonymousUser (weight=1): health endpoint only
    - AuthenticatedUser (weight=5): browse dashboard, videos, growth, creator brain, ideas, settings
    - HeavyCreator (weight=2): same as Auth + trigger sync + poll jobs
    - AdminUser (weight=1): admin endpoints + data health
    - LargeChannelUser (weight=1): simulate large channel with more pagination
"""

import os
import json
import random
import time
from locust import HttpUser, task, between, constant, tag
from locust.env import Environment


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

class Metrics:
    """Thread-safe custom metric tracking via environment events."""

    _events = None

    @classmethod
    def init(cls, env: Environment):
        cls._events = env.events

    @classmethod
    def fire(cls, name: str, value: float, **kwargs):
        if cls._events is not None:
            cls._events.request.fire(
                request_type="CUSTOM",
                name=name,
                response_time=int(value * 1000),
                response_length=0,
                exception=None,
                context=kwargs,
            )


def _make_auth_headers(token: str | None) -> dict:
    if token:
        return {"Authorization": f"Bearer {token}"}
    return {}


TOKEN: str | None = os.getenv("LOCUST_TOKEN") or None
PAGE_SIZES = [5, 10, 25, 50]
GROWTH_PERIODS = ["7d", "30d", "90d"]


# ---------------------------------------------------------------------------
# User Classes
# ---------------------------------------------------------------------------

class AnonymousUser(HttpUser):
    """Simulates unauthenticated users hitting public endpoints."""
    wait_time = between(1, 3)
    weight = 1

    @task(1)
    @tag("health", "public")
    def health_check(self):
        with self.client.get(
            "/api/v1/health",
            name="Health Check",
            catch_response=True,
        ) as resp:
            if resp.status_code == 200:
                resp.success()
            else:
                resp.failure(f"health returned {resp.status_code}")


class AuthenticatedUser(HttpUser):
    """Simulates authenticated users navigating the app — read-heavy mixed workload."""
    wait_time = between(2, 5)
    weight = 5

    auth_token = os.getenv("LOCUST_TOKEN")

    def _headers(self):
        return _make_auth_headers(self.auth_token)

    @task(4)
    @tag("dashboard", "read")
    def dashboard_overview(self):
        start = time.time()
        with self.client.get(
            "/api/v1/dashboard/overview",
            headers=self._headers(),
            name="Dashboard Overview",
            catch_response=True,
        ) as resp:
            elapsed = time.time() - start
            Metrics.fire("page_load_time", elapsed, endpoint="dashboard_overview")
            if resp.status_code == 200:
                resp.success()
            else:
                resp.failure(f"overview returned {resp.status_code}")

    @task(3)
    @tag("dashboard", "read")
    def dashboard_videos(self):
        page = random.randint(1, 5)
        size = random.choice(PAGE_SIZES)
        with self.client.get(
            f"/api/v1/dashboard/videos?page={page}&page_size={size}",
            headers=self._headers(),
            name="Dashboard Videos",
            catch_response=True,
        ) as resp:
            if resp.status_code == 200:
                resp.success()
            else:
                resp.failure(f"videos returned {resp.status_code}")

    @task(2)
    @tag("dashboard", "growth", "read")
    def dashboard_growth(self):
        period = random.choice(GROWTH_PERIODS)
        with self.client.get(
            f"/api/v1/dashboard/growth?period={period}",
            headers=self._headers(),
            name="Dashboard Growth",
            catch_response=True,
        ) as resp:
            if resp.status_code == 200:
                resp.success()
            else:
                resp.failure(f"growth returned {resp.status_code}")

    @task(2)
    @tag("dashboard", "read")
    def dashboard_top_videos(self):
        with self.client.get(
            "/api/v1/dashboard/top-videos",
            headers=self._headers(),
            name="Top Videos",
            catch_response=True,
        ) as resp:
            if resp.status_code == 200:
                resp.success()
            else:
                resp.failure(f"top-videos returned {resp.status_code}")

    @task(2)
    @tag("analytics", "read")
    def analytics_daily(self):
        with self.client.get(
            "/api/v1/dashboard/analytics/daily",
            headers=self._headers(),
            name="Analytics Daily",
            catch_response=True,
        ) as resp:
            if resp.status_code == 200:
                resp.success()
            else:
                resp.failure(f"analytics/daily returned {resp.status_code}")

    @task(2)
    @tag("analytics", "read")
    def analytics_weekly(self):
        with self.client.get(
            "/api/v1/dashboard/analytics/weekly",
            headers=self._headers(),
            name="Analytics Weekly",
            catch_response=True,
        ) as resp:
            if resp.status_code == 200:
                resp.success()
            else:
                resp.failure(f"analytics/weekly returned {resp.status_code}")

    @task(2)
    @tag("growth", "read")
    def growth_analytics(self):
        period = random.choice(GROWTH_PERIODS)
        with self.client.get(
            f"/api/v1/dashboard/growth/analytics?period={period}",
            headers=self._headers(),
            name="Growth Analytics",
            catch_response=True,
        ) as resp:
            if resp.status_code == 200:
                resp.success()
            else:
                resp.failure(f"growth/analytics returned {resp.status_code}")

    @task(3)
    @tag("creator-brain", "read")
    def creator_brain_profile(self):
        with self.client.get(
            "/api/v1/creator-brain/profile",
            headers=self._headers(),
            name="Creator Brain Profile",
            catch_response=True,
        ) as resp:
            if resp.status_code == 200:
                resp.success()
            else:
                resp.failure(f"brain/profile returned {resp.status_code}")

    @task(3)
    @tag("creator-brain", "read")
    def creator_brain_insights(self):
        with self.client.get(
            "/api/v1/creator-brain/insights",
            headers=self._headers(),
            name="Creator Brain Insights",
            catch_response=True,
        ) as resp:
            if resp.status_code == 200:
                resp.success()
            else:
                resp.failure(f"brain/insights returned {resp.status_code}")

    @task(2)
    @tag("creator-brain", "read")
    def creator_brain_recommendations(self):
        with self.client.get(
            "/api/v1/creator-brain/recommendations",
            headers=self._headers(),
            name="Creator Brain Recommendations",
            catch_response=True,
        ) as resp:
            if resp.status_code == 200:
                resp.success()
            else:
                resp.failure(f"brain/recommendations returned {resp.status_code}")

    @task(1)
    @tag("scores", "read")
    def creator_scores(self):
        with self.client.get(
            "/api/v1/creator-scores/me",
            headers=self._headers(),
            name="Creator Scores",
            catch_response=True,
        ) as resp:
            if resp.status_code == 200:
                resp.success()
            else:
                resp.failure(f"scores returned {resp.status_code}")

    @task(1)
    @tag("audit", "read")
    def audit_logs(self):
        with self.client.get(
            "/api/v1/audit-logs?limit=10",
            headers=self._headers(),
            name="Audit Logs",
            catch_response=True,
        ) as resp:
            if resp.status_code == 200:
                resp.success()
            else:
                resp.failure(f"audit-logs returned {resp.status_code}")

    @task(1)
    @tag("features", "read")
    def feature_flags(self):
        with self.client.get(
            "/api/v1/feature-flags/user",
            headers=self._headers(),
            name="Feature Flags",
            catch_response=True,
        ) as resp:
            if resp.status_code == 200:
                resp.success()
            else:
                resp.failure(f"feature-flags returned {resp.status_code}")

    @task(1)
    @tag("metrics", "read")
    def metrics_dashboard(self):
        with self.client.get(
            "/api/v1/metrics/dashboard",
            headers=self._headers(),
            name="Metrics Dashboard",
            catch_response=True,
        ) as resp:
            if resp.status_code == 200:
                resp.success()
            else:
                resp.failure(f"metrics returned {resp.status_code}")

    @task(1)
    @tag("memories", "read")
    def creator_memories(self):
        with self.client.get(
            "/api/v1/creator-memories",
            headers=self._headers(),
            name="Creator Memories",
            catch_response=True,
        ) as resp:
            if resp.status_code == 200:
                resp.success()
            else:
                resp.failure(f"memories returned {resp.status_code}")

    @task(1)
    @tag("intelligence", "read")
    def video_intelligence(self):
        page = random.randint(1, 5)
        with self.client.get(
            f"/api/v1/video-intelligence?page={page}&page_size=5",
            headers=self._headers(),
            name="Video Intelligence",
            catch_response=True,
        ) as resp:
            if resp.status_code == 200:
                resp.success()
            else:
                resp.failure(f"video-intelligence returned {resp.status_code}")

    @task(1)
    @tag("settings", "read")
    def user_settings(self):
        with self.client.get(
            "/api/v1/users/me",
            headers=self._headers(),
            name="User Settings",
            catch_response=True,
        ) as resp:
            if resp.status_code == 200:
                resp.success()
            else:
                resp.failure(f"users/me returned {resp.status_code}")


class HeavyCreator(HttpUser):
    """Simulates power users who sync data and poll job status."""
    wait_time = between(5, 15)
    weight = 2

    auth_token = None

    def on_start(self):
        self.auth_token = os.getenv("LOCUST_TOKEN")

    def _headers(self):
        return _make_auth_headers(self.auth_token)

    @task(3)
    @tag("dashboard", "read")
    def dashboard_overview(self):
        with self.client.get(
            "/api/v1/dashboard/overview",
            headers=self._headers(),
            name="Dashboard Overview (Heavy)",
            catch_response=True,
        ) as resp:
            if resp.status_code == 200:
                resp.success()
            else:
                resp.failure(f"overview returned {resp.status_code}")

    @task(3)
    @tag("dashboard", "read")
    def dashboard_growth(self):
        with self.client.get(
            "/api/v1/dashboard/growth",
            headers=self._headers(),
            name="Dashboard Growth (Heavy)",
            catch_response=True,
        ) as resp:
            if resp.status_code == 200:
                resp.success()
            else:
                resp.failure(f"growth returned {resp.status_code}")

    @task(3)
    @tag("creator-brain", "read")
    def creator_brain_profile(self):
        with self.client.get(
            "/api/v1/creator-brain/profile",
            headers=self._headers(),
            name="Creator Brain (Heavy)",
            catch_response=True,
        ) as resp:
            if resp.status_code == 200:
                resp.success()
            else:
                resp.failure(f"brain returned {resp.status_code}")

    @task(1)
    @tag("sync", "write")
    def trigger_youtube_sync(self):
        start = time.time()
        with self.client.post(
            "/api/v1/youtube/sync-full",
            headers=self._headers(),
            name="Trigger YouTube Sync",
            catch_response=True,
        ) as resp:
            elapsed = time.time() - start
            Metrics.fire("sync_duration", elapsed, endpoint="sync_full")
            if resp.status_code in (200, 202):
                resp.success()
            else:
                resp.failure(f"sync trigger failed: {resp.status_code}")

    @task(4)
    @tag("jobs", "read")
    def poll_jobs(self):
        with self.client.get(
            "/api/v1/background-jobs?status=running&limit=5",
            headers=self._headers(),
            name="Poll Running Jobs",
            catch_response=True,
        ) as resp:
            if resp.status_code == 200:
                resp.success()
            else:
                resp.failure(f"jobs returned {resp.status_code}")

    @task(2)
    @tag("sync", "read")
    def check_sync_status(self):
        with self.client.get(
            "/api/v1/channels/sync-status",
            headers=self._headers(),
            name="Sync Status",
            catch_response=True,
        ) as resp:
            if resp.status_code == 200:
                resp.success()
            else:
                resp.failure(f"sync-status returned {resp.status_code}")

    @task(1)
    @tag("sync", "write")
    def trigger_channel_sync(self):
        with self.client.post(
            "/api/v1/channels/sync",
            headers=self._headers(),
            name="Trigger Channel Sync",
            catch_response=True,
        ) as resp:
            if resp.status_code in (200, 202):
                resp.success()
            else:
                resp.failure(f"channel sync returned {resp.status_code}")


class AdminUser(HttpUser):
    """Simulates admin users querying health and data endpoints."""
    wait_time = between(3, 8)
    weight = 1

    auth_token = None

    def on_start(self):
        self.auth_token = os.getenv("LOCUST_TOKEN")

    def _headers(self):
        return _make_auth_headers(self.auth_token)

    @task(2)
    @tag("admin", "health")
    def admin_health(self):
        with self.client.get(
            "/api/v1/admin/health",
            headers=self._headers(),
            name="Admin Health",
            catch_response=True,
        ) as resp:
            if resp.status_code == 200:
                resp.success()
            else:
                resp.failure(f"admin/health returned {resp.status_code}")

    @task(2)
    @tag("admin", "read")
    def admin_users(self):
        with self.client.get(
            "/api/v1/admin/users?limit=20",
            headers=self._headers(),
            name="Admin Users List",
            catch_response=True,
        ) as resp:
            if resp.status_code == 200:
                resp.success()
            else:
                resp.failure(f"admin/users returned {resp.status_code}")

    @task(1)
    @tag("admin", "read")
    def admin_data_health(self):
        with self.client.get(
            "/api/v1/admin/data-health",
            headers=self._headers(),
            name="Admin Data Health",
            catch_response=True,
        ) as resp:
            if resp.status_code == 200:
                resp.success()
            else:
                resp.failure(f"admin/data-health returned {resp.status_code}")

    @task(1)
    @tag("admin", "read")
    def admin_jobs(self):
        with self.client.get(
            "/api/v1/admin/background-jobs?limit=20",
            headers=self._headers(),
            name="Admin Jobs List",
            catch_response=True,
        ) as resp:
            if resp.status_code == 200:
                resp.success()
            else:
                resp.failure(f"admin/jobs returned {resp.status_code}")

    @task(1)
    @tag("admin", "read")
    def admin_metrics(self):
        with self.client.get(
            "/api/v1/admin/metrics",
            headers=self._headers(),
            name="Admin Metrics",
            catch_response=True,
        ) as resp:
            if resp.status_code == 200:
                resp.success()
            else:
                resp.failure(f"admin/metrics returned {resp.status_code}")


class LargeChannelUser(HttpUser):
    """Simulates users with large channels — more data, bigger pages."""
    wait_time = between(4, 10)
    weight = 1

    auth_token = None

    def on_start(self):
        self.auth_token = os.getenv("LOCUST_TOKEN")
        self.large_page = 50
        self.large_limit = 100

    def _headers(self):
        return _make_auth_headers(self.auth_token)

    @task(3)
    @tag("dashboard", "large", "read")
    def dashboard_videos_large(self):
        with self.client.get(
            f"/api/v1/dashboard/videos?page=1&page_size={self.large_page}",
            headers=self._headers(),
            name="Dashboard Videos (Large)",
            catch_response=True,
        ) as resp:
            if resp.status_code == 200:
                resp.success()
            else:
                resp.failure(f"videos large returned {resp.status_code}")

    @task(1)
    @tag("large", "read")
    def all_videos_paginated(self):
        for page in [1, 2, 3]:
            with self.client.get(
                f"/api/v1/dashboard/videos?page={page}&page_size={self.large_page}",
                headers=self._headers(),
                name=f"Videos Page {page} (Large)",
                catch_response=True,
            ) as resp:
                if resp.status_code == 200:
                    resp.success()
                else:
                    resp.failure(f"videos page {page} returned {resp.status_code}")

    @task(2)
    @tag("large", "analytics", "read")
    def analytics_weekly_large(self):
        with self.client.get(
            "/api/v1/dashboard/analytics/weekly",
            headers=self._headers(),
            name="Analytics Weekly (Large)",
            catch_response=True,
        ) as resp:
            if resp.status_code == 200:
                resp.success()
            else:
                resp.failure(f"analytics weekly returned {resp.status_code}")

    @task(2)
    @tag("large", "intelligence", "read")
    def video_intelligence_large(self):
        with self.client.get(
            f"/api/v1/video-intelligence?page=1&page_size={self.large_limit}",
            headers=self._headers(),
            name="Video Intelligence (Large)",
            catch_response=True,
        ) as resp:
            if resp.status_code == 200:
                resp.success()
            else:
                resp.failure(f"intelligence large returned {resp.status_code}")

    @task(1)
    @tag("large", "audit", "read")
    def audit_logs_large(self):
        with self.client.get(
            f"/api/v1/audit-logs?limit={self.large_limit}",
            headers=self._headers(),
            name="Audit Logs (Large)",
            catch_response=True,
        ) as resp:
            if resp.status_code == 200:
                resp.success()
            else:
                resp.failure(f"audit-logs large returned {resp.status_code}")

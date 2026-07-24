# Load Testing Guide

## Locust Overview

Creator OS uses [Locust](https://locust.io/) for load testing — a Python-based, distributed load testing tool. Tests are defined in `loadtests/locustfile.py`.

### Key Concepts

- **User classes:** Define behaviors for different types of virtual users
- **Tasks:** HTTP requests that users perform at intervals
- **Weight:** Controls the proportion of each user type
- **Wait time:** Simulates think time between actions
- **Spawn rate:** How quickly users are added per second

---

## Available User Classes

Three user classes simulate different access patterns. Weights control their proportion in the test.

### AnonymousUser (weight: 1)

Simulates unauthenticated visitors hitting public endpoints.

| Task | Weight | Endpoint |
|------|--------|----------|
| Health check | 1 | `GET /api/v1/health` |

**Think time:** 1–3 seconds

### AuthenticatedUser (weight: 3)

Simulates logged-in users performing a mixed read-heavy workload.

| Task | Weight | Endpoint |
|------|--------|----------|
| Dashboard Overview | 3 | `GET /api/v1/dashboard/overview` |
| Dashboard Videos | 2 | `GET /api/v1/dashboard/videos?page=1&page_size=10` |
| Dashboard Growth | 2 | `GET /api/v1/dashboard/growth` |
| Top Videos | 2 | `GET /api/v1/dashboard/top-videos` |
| Analytics Daily | 2 | `GET /api/v1/dashboard/analytics/daily` |
| Analytics Weekly | 2 | `GET /api/v1/dashboard/analytics/weekly` |
| Growth Analytics | 2 | `GET /api/v1/dashboard/growth/analytics` |
| Creator Brain Profile | 3 | `GET /api/v1/creator-brain/profile` |
| Creator Brain Insights | 3 | `GET /api/v1/creator-brain/insights` |
| Creator Brain Recommendations | 2 | `GET /api/v1/creator-brain/recommendations` |
| Creator Scores | 1 | `GET /api/v1/creator-scores/me` |
| Audit Logs | 1 | `GET /api/v1/audit-logs?limit=10` |
| Feature Flags | 1 | `GET /api/v1/feature-flags/user` |
| Metrics Dashboard | 1 | `GET /api/v1/metrics/dashboard` |
| Creator Memories | 1 | `GET /api/v1/creator-memories` |
| Video Intelligence | 1 | `GET /api/v1/video-intelligence?page=1&page_size=5` |

**Think time:** 2–5 seconds

### SyncUser (weight: 1)

Simulates users triggering sync operations and polling for results.

| Task | Weight | Endpoint |
|------|--------|----------|
| Trigger YouTube Sync | 1 | `POST /api/v1/youtube/sync-full` |
| Poll Running Jobs | 3 | `GET /api/v1/background-jobs?status=running&limit=5` |
| Check Sync Status | 2 | `GET /api/v1/channels/sync-status` |

**Think time:** 10–30 seconds (longer between sync triggers)

---

## Running Load Tests

### Prerequisites

```bash
# Install Locust
pip install locust

# Generate a JWT token for the test user
python -c "from app.core.security import create_access_token; print(create_access_token(subject='<test_user_id>'))"
```

### Authentication

The app uses Google OAuth only (no password grant). Pass a pre-generated JWT:

```powershell
$env:LOCUST_TOKEN = "eyJhbGciOiJIUzI1NiIs..."
locust -f loadtests/locustfile.py --host=https://staging.domain.com
```

### Web UI Mode

```powershell
locust -f loadtests/locustfile.py --host=http://localhost:8000
```

Open `http://localhost:8089` to configure:
- **Number of users:** 100
- **Spawn rate:** 10 users/second
- **Host:** Pre-filled from `--host`

### Headless Mode (CI-Friendly)

```powershell
locust -f loadtests/locustfile.py --host=http://localhost:8000 --users=50 --spawn-rate=5 --headless --run-time=5m

# Export results
locust -f loadtests/locustfile.py --host=http://localhost:8000 --users=50 --spawn-rate=5 --headless --run-time=5m --html=loadtests/reports/report.html --csv=loadtests/reports/results
```

---

## Interpreting Results

### Key Metrics

| Metric | What It Measures | Target |
|--------|-----------------|--------|
| **Requests/s** | Throughput | Scales linearly with users |
| **Response Time (p50)** | Median response | < 200ms |
| **Response Time (p95)** | 95th percentile | < 500ms |
| **Response Time (p99)** | 99th percentile | < 2s |
| **Error Rate** | Failed requests | < 1% |
| **Users** | Concurrent active users | Configurable |
| **Failures/s** | Failed requests per second | 0 |

### Locust Web UI Tabs

| Tab | Use |
|-----|-----|
| **Statistics** | Per-endpoint request stats, response times, error counts |
| **Charts** | Real-time throughput and response time graphs |
| **Failures** | Detailed failure reasons and stack traces |
| **Download Data** | Export CSV of all statistics |

### Response Time Percentiles

```
Good:    p50 < 200ms, p95 < 500ms, p99 < 2s
Acceptable: p50 < 500ms, p95 < 2s, p99 < 5s
Poor:   p50 > 500ms, p95 > 2s, p99 > 5s
```

---

## Performance Thresholds

| Endpoint Group | p95 Target | p99 Target | Notes |
|----------------|-----------|-----------|-------|
| Dashboard reads | < 500ms | < 2s | Cached responses expected |
| Creator Brain | < 500ms | < 2s | Aggregation queries |
| Video Intelligence | < 1s | < 3s | Pagination helps |
| Sync trigger | < 2s | < 5s | Fire-and-forget, 202 accepted |
| Job polling | < 200ms | < 500ms | Lightweight DB query |
| Health check | < 100ms | < 200ms | No auth overhead |

Thresholds are monitored via Prometheus alerts (`deploy/prometheus/alert.rules.yml`):

| Alert | Threshold |
|-------|-----------|
| `HighErrorRate` | Error rate > 5% over 5m |
| `SlowResponses` | P95 response > 5s over 5m |

---

## Scaling Users

### Estimating Capacity

```powershell
# Light load (dev/QA)
--users=10 --spawn-rate=2

# Moderate load (staging)
--users=50 --spawn-rate=5

# Heavy load (production scale)
--users=200 --spawn-rate=20

# Stress test (find breaking point)
--users=500 --spawn-rate=50
```

### Distributed Mode (Multiple Workers)

```powershell
# Start coordinator
locust -f loadtests/locustfile.py --master --host=http://localhost:8000

# Start worker (on same or different machine)
locust -f loadtests/locustfile.py --worker

# Workers connect to master on port 5557 by default
```

### User Distribution

With default weights (1:3:1 Anonymous:Authenticated:Sync):

| Total Users | Anonymous | Authenticated | Sync |
|-------------|-----------|---------------|------|
| 10 | 2 | 6 | 2 |
| 50 | 10 | 30 | 10 |
| 100 | 20 | 60 | 20 |
| 200 | 40 | 120 | 40 |

---

## CI Integration

Load testing is **not yet automated in CI** — it requires a running staging environment. The recommended approach:

### Staging Pipeline

```yaml
# .github/workflows/load-test.yml (future)
name: Load Test
on:
  workflow_dispatch:
    inputs:
      users:
        description: 'Number of users'
        required: true
        default: '100'
      duration:
        description: 'Test duration (minutes)'
        required: true
        default: '10'

jobs:
  load-test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: Install Locust
        run: pip install locust
      - name: Run load test
        env:
          LOCUST_TOKEN: ${{ secrets.LOCUST_TOKEN }}
        run: |
          locust -f loadtests/locustfile.py \
            --host=${{ secrets.STAGING_URL }} \
            --users=${{ github.event.inputs.users }} \
            --spawn-rate=10 \
            --headless \
            --run-time=${{ github.event.inputs.duration }}m \
            --html=loadtests/reports/report.html \
            --csv=loadtests/reports/results
      - name: Upload report
        uses: actions/upload-artifact@v4
        with:
          name: load-test-report
          path: loadtests/reports/
```

---

## Grafana Dashboards

A pre-configured Grafana dashboard is available at `deploy/grafana/dashboards/creator-os-overview.json`.

### Panels

| Panel | Metric Source | Purpose |
|-------|-------------|---------|
| API Request Rate | Prometheus | Requests per second |
| Error Rate | Prometheus | % of failed requests |
| Response Time (p95) | Prometheus | Latency heat map |
| Active Users | Custom metric | Concurrent users |
| Background Jobs | Custom metric | Job queue depth |
| Redis Operations | Redis exporter | Cache hit ratio |
| DB Connections | PostgreSQL exporter | Connection pool |
| System Resources | Node exporter | CPU, memory, disk |

### Importing

```bash
# Deploy Grafana and Prometheus via docker-compose
# Then import dashboard via UI or API:
curl -X POST http://admin:admin@localhost:3000/api/dashboards/db \
  -H "Content-Type: application/json" \
  -d @deploy/grafana/dashboards/creator-os-overview.json
```

---

## Alerts

Pre-configured Prometheus alerts are in `deploy/prometheus/alert.rules.yml`:

| Alert | Severity | Condition | For |
|-------|----------|-----------|-----|
| `HighErrorRate` | Critical | Error rate > 5% | 5m |
| `DatabaseDown` | Critical | PostgreSQL unreachable | 1m |
| `RedisDown` | Critical | Redis unreachable | 1m |
| `CeleryWorkerDown` | High | No workers responding | 2m |
| `SlowResponses` | Warning | P95 response > 5s | 5m |
| `HighJobFailureRate` | High | Job failures > 10% | 10m |
| `SyncStuck` | Warning | No sync progress > 1h | 30m |
| `DiskSpaceLow` | High | Disk < 10% free | 5m |
| `HighMemoryUsage` | High | Memory > 90% | 5m |

Alert rules target each other and should be deployed with Prometheus:

```bash
# Include in Prometheus config
rule_files:
  - "/etc/prometheus/alert.rules.yml"
```

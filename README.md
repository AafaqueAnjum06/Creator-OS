# Creator Analytics Assistant V2

[![Backend CI](https://github.com/YOUR_ORG/creator-analytics-assistant-v2/actions/workflows/backend.yml/badge.svg)](https://github.com/YOUR_ORG/creator-analytics-assistant-v2/actions/workflows/backend.yml)
[![Frontend CI](https://github.com/YOUR_ORG/creator-analytics-assistant-v2/actions/workflows/frontend.yml/badge.svg)](https://github.com/YOUR_ORG/creator-analytics-assistant-v2/actions/workflows/frontend.yml)
[![Full Stack CI](https://github.com/YOUR_ORG/creator-analytics-assistant-v2/actions/workflows/full-stack.yml/badge.svg)](https://github.com/YOUR_ORG/creator-analytics-assistant-v2/actions/workflows/full-stack.yml)

AI-powered YouTube analytics platform. Track performance, discover insights, and optimize your content strategy.

## Architecture

```
┌──────────────────────────────────────────────────────────────────┐
│                    Frontend (Next.js 16)                         │
│                    Port 3000                                     │
└──────────────────────┬───────────────────────────────────────────┘
                       │ HTTP (withCredentials)
                       ▼
┌──────────────────────────────────────────────────────────────────┐
│              Backend (FastAPI + Uvicorn)                         │
│              Port 8000                                           │
│                                                                  │
│  ┌──────────┐  ┌──────────┐  ┌─────────────┐  ┌─────────────┐  │
│  │  Auth    │  │ YouTube  │  │ Creator     │  │  Audit      │  │
│  │  Routes  │  │  Routes  │  │ Brain       │  │  Logs       │  │
│  └──────────┘  └──────────┘  └─────────────┘  └─────────────┘  │
│  ┌──────────┐  ┌──────────┐  ┌─────────────┐  ┌─────────────┐  │
│  │  Feature │  │ Creator  │  │  Metrics    │  │  Dashboard  │  │
│  │  Flags   │  │ Scores   │  │  Endpoints  │  │  Routes     │  │
│  └──────────┘  └──────────┘  └─────────────┘  └─────────────┘  │
│                                                                  │
│  ┌───────────────────────────────────────────────────────────┐   │
│  │  Middleware Stack                                         │   │
│  │  CORSMiddleware → RequestID → SecurityHeaders → Metrics   │   │
│  │  → Session → RateLimit → APIVersion                      │   │
│  └───────────────────────────────────────────────────────────┘   │
│                                                                  │
│  ┌──────────────────────────────────────────────┐               │
│  │  Services Layer                              │               │
│  │  ┌──────────┐ ┌──────────┐ ┌──────────────┐ │               │
│  │  │ Analytics │ │ Creator  │ │ LLM Engine   │ │               │
│  │  │ Engine    │ │ Profile  │ │ (Gemini,     │ │               │
│  │  │           │ │ Service  │ │  NVIDIA,      │ │               │
│  │  │           │ │          │ │  Grok)        │ │               │
│  │  └──────────┘ └──────────┘ └──────────────┘ │               │
│  │  ┌──────────┐ ┌──────────┐ ┌──────────────┐ │               │
│  │  │ Feature  │ │ Creator  │ │ Environment   │ │               │
│  │  │ Flag     │ │ Score    │ │ Validation    │ │               │
│  │  │ Service  │ │ Service  │ │ Service       │ │               │
│  │  └──────────┘ └──────────┘ └──────────────┘ │               │
│  └──────────────────────────────────────────────────────────┘   │
│                                                                  │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │  PostgreSQL  ◄── SQLAlchemy ── Models + Repositories    │   │
│  └──────────────────────────────────────────────────────────┘   │
└──────────────────────┬───────────────────────────────────────────┘
                       │
         ┌─────────────┴─────────────┐
         ▼                           ▼
  ┌──────────────┐            ┌──────────────┐
  │   Redis      │            │  PostgreSQL  │
  │  (Queue)     │            │  (Database)  │
  └──────┬───────┘            └──────┬───────┘
         │                           │
         ▼                           ▼
  ┌──────────────────────────────────────────────────────────────┐
  │  Celery Workers                                              │
  │  ┌──────────────┐  ┌──────────────────────┐                 │
  │  │  Sync Worker  │  │  Analysis Worker     │                 │
  │  │  (youtube)    │  │  (creator analysis)  │                 │
  │  └──────────────┘  └──────────────────────┘                 │
  │  ┌──────────────────────────────────────────────────────────┐│
  │  │  Celery Beat (every 6h auto-sync + analysis)             ││
  │  └──────────────────────────────────────────────────────────┘│
  │  ┌──────────────────────────────────────────────────────────┐│
  │  │  Flower (Celery monitoring UI on port 5555)              ││
  │  └──────────────────────────────────────────────────────────┘│
  └──────────────────────────────────────────────────────────────┘
```

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Backend | Python 3.12, FastAPI, SQLAlchemy 2.0 |
| Database | PostgreSQL 16 |
| Queue | Redis 7, Celery 5 |
| Frontend | Next.js 16, React 19, TypeScript |
| UI | Tailwind CSS v4, shadcn/ui, Radix UI |
| State | TanStack Query v5, Axios |
| Charts | Recharts |
| Monitoring | Sentry, Flower, System Metrics |
| Auth | Google OAuth 2.0, JWT, httpOnly cookies |
| CI/CD | GitHub Actions (Backend + Frontend + Full Stack) |
| LLM | Gemini 2.0 Flash, NVIDIA NIM, Grok |

## Database Schema

### Core Tables

| Table | Description |
|-------|-------------|
| `users` | User accounts with Google OAuth |
| `channels` | Connected YouTube channels |
| `videos` | Synced video metadata |
| `video_analytics` | Latest video statistics |
| `video_analytics_snapshots` | Time-series analytics snapshots |
| `token_blacklist` | Revoked JWT tokens |

### Intelligence Tables

| Table | Description |
|-------|-------------|
| `creator_features` | Extracted channel features (niche, topics, growth) |
| `ai_insights` | AI-generated channel insights |
| `recommendations` | AI-powered content recommendations |
| `creator_analysis_runs` | Analysis execution history |
| `creator_scores` | Creator Intelligence Score (0-100) |

### Operations Tables

| Table | Description |
|-------|-------------|
| `background_jobs` | Async job tracking (sync, analysis) |
| `llm_usage_logs` | LLM API usage tracking |
| `audit_logs` | User action audit trail |
| `system_metrics` | API performance and system metrics |
| `backup_logs` | Database backup metadata |

### Feature Management

| Table | Description |
|-------|-------------|
| `feature_flags` | Global feature toggles |
| `user_feature_flags` | Per-user feature flag assignments |

## Local Setup

### Prerequisites

- Python 3.12+
- Node.js 20+
- PostgreSQL 16+
- Redis 7+

### Backend

```bash
# Clone and enter project
cd creator-analytics-assistant-v2

# Create virtual environment
python -m venv venv
.\venv\Scripts\activate  # Windows
# source venv/bin/activate  # Linux/macOS

# Install dependencies
pip install -r requirements.txt

# Copy environment file
cp .env.example .env
# Edit .env with your credentials

# Run database migrations
alembic upgrade head

# Start backend
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

### Celery Workers

```bash
# Terminal 1: Worker
celery -A app.tasks.celery_app worker --loglevel=info

# Terminal 2: Beat scheduler
celery -A app.tasks.celery_app beat --loglevel=info

# Terminal 3 (optional): Flower monitoring
celery -A app.tasks.celery_app flower --port=5555
```

## Docker Deployment

### Development

```bash
docker compose up -d
```

### Production

```bash
docker compose -f docker-compose.prod.yml up -d
```

See `.env.production.example` for production environment configuration and `docs/production-checklist.md` for the full deployment checklist.

### Production Architecture

```
                         ┌──────────────┐
                         │   Nginx      │
                         │  Port 443    │
                         │ (HTTPS)      │
                         └──────┬───────┘
                    ┌───────────┴───────────┐
                    ▼                       ▼
             ┌──────────┐           ┌──────────────┐
             │  Backend  │           │   Frontend   │
             │  Port 8000│           │  Port 3000   │
             └─────┬─────┘           └──────────────┘
        ┌──────────┼──────────┐
        ▼          ▼          ▼
  ┌────────┐ ┌────────┐ ┌──────────────┐
  │Postgres│ │ Redis  │ │ Celery       │
  │Port 5432││Port 6379│ │ Workers      │
  └────────┘ └────────┘ ├──────────────┤
                        │ Beat (6h)    │
                        │ Flower:5555  │
                        └──────────────┘
```

Nginx handles HTTPS termination, rate limiting, security headers, and reverse proxying. See `nginx/nginx.conf` for details.

### Services

| Service | Port | Description | Resource Limits |
|---------|------|-------------|-----------------|
| `backend` | 8000 | FastAPI application (4 workers) | 512MB RAM, 1 CPU |
| `frontend` | 3000 | Next.js application | 512MB RAM, 0.5 CPU |
| `postgres` | 5432 | PostgreSQL 16 database | 512MB RAM, 1 CPU |
| `redis` | 6379 | Redis 7 queue & cache (256MB max) | 256MB RAM, 0.5 CPU |
| `celery-worker` | - | Celery task worker (4 concurrency) | 512MB RAM, 1 CPU |
| `celery-beat` | - | Scheduled task scheduler | 256MB RAM, 0.5 CPU |
| `flower` | 5555 | Celery task monitoring UI | 256MB RAM, 0.5 CPU |

### Health Checks

All services include Docker health checks:

```bash
# Verify deployment
curl http://localhost:8000/api/v1/health

# Response:
# {"success":true,"data":{"status":"healthy","database":"connected","version":"2.1.0"}}
```

### Graceful Shutdown

All services support graceful shutdown with:
- `stop_grace_period: 30s` for workers and backend
- `SIGTERM` signal for clean container termination
- `stop_signal: SIGTERM` configured explicitly

## Environment Variables

See `.env.example` for all required variables.

Key variables:

| Variable | Description |
|----------|-------------|
| `DATABASE_URL` | PostgreSQL connection string |
| `JWT_SECRET_KEY` | JWT signing secret (min 16 chars) |
| `GOOGLE_CLIENT_ID` | Google OAuth client ID |
| `GOOGLE_CLIENT_SECRET` | Google OAuth client secret |
| `GEMINI_API_KEY` | Google Gemini API key (Priority 1 LLM) |
| `NVIDIA_API_KEY` | NVIDIA NIM API key (Priority 2 LLM) |
| `GROK_API_KEY` | Grok API key (Priority 3 LLM) |
| `REDIS_URL` | Redis connection URL |
| `CELERY_BROKER_URL` | Celery broker URL |
| `CELERY_RESULT_BACKEND` | Celery result backend URL |
| `SENTRY_DSN` | Sentry error monitoring DSN |
| `SECURE_COOKIES` | Enable secure cookie flag (production) |
| `BACKEND_URL` | Backend public URL |
| `FRONTEND_URL` | Frontend public URL (CORS origin) |

## CI/CD Setup

### GitHub Actions Workflows

Three CI/CD workflows run on push/PR to `main` and `develop`:

| Workflow | Triggers | Actions |
|----------|----------|---------|
| `backend.yml` | `app/**`, `tests/**`, `requirements.txt`, `alembic/**` | Lint (ruff), migrate, test (pytest with coverage) |
| `frontend.yml` | `frontend/**` | Typecheck, lint, test (vitest), production build |
| `full-stack.yml` | All pushes to `main` | Backend tests + Frontend tests + Frontend build |

### Required Secrets

| Secret | Description |
|--------|-------------|
| `JWT_SECRET_KEY` | JWT signing key for CI |
| `GOOGLE_CLIENT_ID` | Test OAuth client ID |
| `GOOGLE_CLIENT_SECRET` | Test OAuth client secret |

## Backup Strategy

### Automated Database Backups

The backup system uses `pg_dump` for daily PostgreSQL backups stored in `backups/`.

**Backup script:** `scripts/backup_db.py`

Features:
- Daily SQL dumps with timestamped filenames
- Metadata logged to `backup_logs` table
- Retention policy: keeps last 30 successful backups
- Older backups automatically deleted

**Restore script:** `scripts/restore_db.py`

Usage:
```bash
# List available backups
python scripts/restore_db.py --list

# Restore latest backup
python scripts/restore_db.py --latest

# Restore specific backup
python scripts/restore_db.py creator_analytics_backup_20260623_120000.sql
```

### Backup Log Fields

| Field | Type | Description |
|-------|------|-------------|
| `id` | Integer | Primary key |
| `file_name` | String | Backup filename |
| `file_size` | Integer | File size in bytes |
| `status` | String | `completed` or `failed` |
| `created_at` | DateTime | Backup timestamp |

## Monitoring Setup

### System Metrics

API observability with `system_metrics` table:

| Metric | Format | Description |
|--------|--------|-------------|
| `api.{endpoint}.response_time_ms` | Float | API endpoint response time |
| `api.request_count` | Counter | Total API requests |
| `api.error_count` | Counter | API error count |
| `api.{endpoint}.error_count` | Counter | Per-endpoint errors |
| `llm.{provider}.call_count` | Counter | LLM provider calls |
| `llm.{provider}.failure_count` | Counter | LLM provider failures |
| `llm.total_failure_count` | Counter | Total LLM failures |
| `job.sync.duration_ms` | Float | Sync job duration |
| `job.analysis.duration_ms` | Float | Analysis job duration |

**Dashboard endpoint:** `GET /api/v1/metrics/dashboard`

### Sentry Error Tracking

- Error monitoring with performance traces (0.1 sample rate)
- Profiling enabled (0.1 sample rate)
- Configured via `SENTRY_DSN` environment variable

### Flower Monitoring

- Celery task monitoring on port 5555
- Real-time worker status and task history

## Audit Logging

All sensitive user actions are automatically logged to the `audit_logs` table:

| Action | Trigger |
|--------|---------|
| `user_login` | OAuth login callback |
| `user_logout` | Logout with token revocation |
| `youtube_connect` | YouTube channel connection |
| `youtube_sync_videos` | Video metadata sync |
| `youtube_sync_analytics` | Analytics sync |
| `youtube_sync_full` | Full sync queued |
| `sync_started` | Background sync starts |
| `sync_completed` | Background sync completes |
| `creator_analysis_generated` | Analysis queued |
| `recommendation_generated` | Analysis completes |
| `creator_score_calculated` | Creator score calculated |

**Endpoint:** `GET /api/v1/audit-logs` (authenticated, user-scoped)

### Audit Log Fields

| Field | Type | Description |
|-------|------|-------------|
| `id` | Integer | Primary key |
| `user_id` | Integer | Acting user (nullable for system actions) |
| `action` | String | Action identifier |
| `resource_type` | String | Affected resource type |
| `resource_id` | String | Affected resource ID |
| `metadata_json` | Text | JSON metadata payload |
| `ip_address` | String | Client IP address (max 45 chars for IPv6) |
| `created_at` | DateTime | Action timestamp |

## Feature Flags

### Purpose

Enable future modules only for selected users without redeployment.

### Available Flags

| Flag | Description |
|------|-------------|
| `creator_brain_v2` | Creator Brain V2 - Enhanced AI analysis |
| `video_intelligence` | Video Intelligence - Advanced video analysis |
| `prediction_engine` | Prediction Engine - View/engagement forecasting |
| `competitor_intelligence` | Competitor Intelligence - Competitor channel analysis |
| `copilot_chat` | Copilot Chat - AI chat assistant |

### Data Flow

```
FeatureFlag (global enabled)
  ├── True → all users see the feature
  └── False → only users in user_feature_flags see it
```

### API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/v1/feature-flags` | List all flags |
| GET | `/api/v1/feature-flags/user` | List enabled flags for current user |
| GET | `/api/v1/feature-flags/check/{name}` | Check if flag is enabled for user |
| POST | `/api/v1/feature-flags/{id}/toggle` | Toggle global flag state |
| POST | `/api/v1/feature-flags/{id}/assign/{user_id}` | Assign flag to user |
| DELETE | `/api/v1/feature-flags/{id}/assign/{user_id}` | Remove flag from user |

## Creator Score System

### Score Range

| Category | Score Range |
|----------|-------------|
| Elite | 90-100 |
| Strong | 75-89 |
| Developing | 60-74 |
| Weak | 40-59 |
| Critical | 0-39 |

### Score Components

| Component | Weight | Source |
|-----------|--------|--------|
| Consistency | 25% | Upload cadence vs expected rate |
| Topic | 25% | Niche identification and topic diversity |
| Growth | 25% | Channel growth metrics and views/sub ratio |
| Engagement | 25% | Like rate and comment rate on videos |

### API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/v1/creator-scores/me` | Get current creator score |
| POST | `/api/v1/creator-scores/recalculate` | Force recalculation |

Automatically calculated after each creator analysis run.

## Production Checklist

See `docs/production-checklist.md` for the complete production deployment checklist covering:

- **Pre-Deployment**: environment config, database, SSL/TLS
- **Deployment**: Docker, verification, nginx
- **Post-Deployment**: monitoring, backup, security, performance
- **Emergency Procedures**: database restore, rollback
- **Incident Response**: step-by-step troubleshooting
- **Capacity Planning**: warning/critical thresholds

### Quick Reference

```bash
# Health check
curl https://your-domain.com/api/v1/health

# Verify migrations applied
alembic current

# Test backup system
python scripts/backup_db.py

# Verify Celery workers
celery -A app.tasks.celery_app inspect ping

# Check system metrics
curl https://your-domain.com/api/v1/metrics/dashboard
```

## Celery Tasks

| Task | Schedule | Description |
|------|----------|-------------|
| `sync_all_users` | Every 6 hours | Sync YouTube data + run analysis for all users |
| `sync_youtube_channel` | On demand / scheduled | Sync videos + analytics for a specific user |
| `run_creator_analysis` | On demand / scheduled | Generate AI-powered creator insights + calculate score |

### Task Configuration

- Max retries: 3
- Retry delay: 60s
- Soft time limit: 30 minutes
- Hard time limit: 35 minutes
- Task tracking: enabled (started, succeeded, failed)
- Result expiry: 24 hours
- Worker concurrency: 4
- Max tasks per child: 50

## Background Jobs (API)

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/v1/youtube/sync-full` | POST | Queue full YouTube sync |
| `/api/v1/creator-brain/analyze` | POST | Queue creator analysis |
| `/api/v1/jobs/{job_id}` | GET | Poll job status |

If Redis/Celery unavailable, endpoints return `503 Service Unavailable` with message "Background processing unavailable".

## LLM Architecture

Providers tried in priority order:

1. Gemini 2.0 Flash
2. NVIDIA NIM DeepSeek V4 Pro
3. Grok

Every provider returns a normalized `LLMResult` with:
- `provider` - provider name
- `model` - model name
- `content` - generated text
- `tokens_input` - prompt tokens
- `tokens_output` - completion tokens
- `latency_ms` - response time

Usage is tracked in `llm_usage_logs` table for cost analysis and provider comparison.

## Database Indexes

| Table | Index | Columns |
|-------|-------|---------|
| `creator_analysis_runs` | `ix_creator_analysis_runs_user_id_created_at` | `(user_id, created_at)` |
| `background_jobs` | `ix_background_jobs_user_id_status` | `(user_id, status)` |
| `llm_usage_logs` | `ix_llm_usage_logs_user_id_created_at` | `(user_id, created_at)` |
| `audit_logs` | `ix_audit_logs_user_id` | `(user_id)` |
| `audit_logs` | `ix_audit_logs_action` | `(action)` |
| `audit_logs` | `ix_audit_logs_created_at` | `(created_at)` |
| `creator_scores` | `ix_creator_scores_user_id` | `(user_id)` |
| `system_metrics` | `ix_system_metrics_metric_name` | `(metric_name)` |

## Testing

### Backend

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=app --cov-report=term-missing

# Run specific test file
pytest tests/test_health.py -v
```

#### Test Files

| Test File | Coverage |
|-----------|----------|
| `tests/test_auth.py` | Authentication flow |
| `tests/test_jwt.py` | JWT token creation/verification |
| `tests/test_security_audit.py` | Security headers, CORS, rate limiting |
| `tests/test_security_isolation.py` | User data isolation across all resources |
| `tests/test_security_middleware.py` | Middleware stack (request ID, API version) |
| `tests/test_user_journey.py` | Full user lifecycle integration |
| `tests/test_backup.py` | Backup log repository, URL parsing, retention |
| `tests/test_monitoring.py` | System metrics, metrics tracking functions, API |
| `tests/test_health.py` | Health check endpoint (healthy/unhealthy) |
| `tests/test_background_jobs.py` | Background job CRUD and isolation |
| `tests/test_dashboard.py` | Dashboard analytics endpoints |
| `tests/test_growth.py` | Growth metrics endpoints |
| `tests/test_connection.py` | YouTube connection flow |
| `tests/test_fetch_videos.py` | Video fetching and sync |
| `tests/test_full_sync.py` | Full sync orchestration |
| `tests/test_sync_analytics.py` | Analytics sync |
| `tests/test_upload_playlist.py` | Upload playlist retrieval |
| `tests/test_video_repository.py` | Video repository CRUD |
| `tests/test_video_statistics.py` | Video statistics batching |
| `tests/test_repository.py` | Generic repository layer |
| `tests/test_llm_usage.py` | LLM usage tracking |
| `tests/test_ai_cost_protection.py` | AI cost protection limits |
| `tests/test_analysis_history.py` | Analysis run history |
| `tests/test_verify_jwt.py` | JWT verification edge cases |
| `tests/test_refresh_token.py` | Token refresh flow |

### Frontend

```bash
cd frontend

# Run tests
npm test

# Watch mode
npm run test:watch

# Production build
npm run build
```

### Load Testing

```bash
# Install Locust
pip install locust

# Run load tests (web UI at http://localhost:8089)
locust -f loadtests/locustfile.py --host=http://localhost:8000

# Headless mode (10 users, 2 spawn rate, 60s)
locust -f loadtests/locustfile.py --host=http://localhost:8000 \
  --headless -u 10 -r 2 -t 60s
```

See `loadtests/locustfile.py` for all endpoint scenarios (anonymous health check + 15 authenticated endpoints).

## Production Security

- Cookies: `httponly=True`, `samesite=strict`, `secure` in production
- Rate limiting: 100 requests per 120s per IP
- Request ID: Every request gets `X-Request-ID` header for tracing
- JWT: Token blacklist for revocation
- CORS: Restricted to `FRONTEND_URL`
- Session: Signed with dedicated `SESSION_SECRET_KEY`
- Sentry: Error tracking with performance monitoring
- Security headers: X-Frame-Options, X-Content-Type-Options, Referrer-Policy, CSP, Permissions-Policy, HSTS
- Environment validation: Fails fast on missing/invalid configuration
- Audit logging: All user actions recorded with IP and metadata

## API Version

Current API version: `2.1.0`

- Version returned in `X-API-Version` response header
- Health endpoint returns version in response body
- Version tracked in system metrics for deployment monitoring

## Deployment Notes

### Production Setup

```bash
# 1. Clone and configure
git clone https://github.com/YOUR_ORG/creator-analytics-assistant-v2.git
cd creator-analytics-assistant-v2

# 2. Configure environment
cp .env.production.example .env
# Edit .env with production values

# 3. Build and start
docker compose -f docker-compose.prod.yml up -d

# 4. Verify deployment
curl http://localhost:8000/api/v1/health

# 5. Check logs
docker compose -f docker-compose.prod.yml logs -f backend
docker compose -f docker-compose.prod.yml logs -f celery-worker
```

### Production Docker Compose

Use `docker-compose.prod.yml` in production:
- Nginx reverse proxy with HTTPS, rate limiting, and security headers (`nginx/nginx.conf`)
- Resource limits with reservations (CPU/memory)
- JSON structured logging (`x-logging` anchor)
- Graceful shutdown with `stop_grace_period: 30s`
- Health checks on all services
- Flower with basic auth for Celery monitoring
- Environment-based configuration via `.env`

### Database Migrations

```bash
# Create new migration
alembic revision --autogenerate -m "description"

# Apply migrations
alembic upgrade head

# Rollback
alembic downgrade -1
```

### Monitoring

- Flower: http://localhost:5555 (Celery task monitoring)
- Health: GET `/api/v1/health`
- Metrics dashboard: GET `/api/v1/metrics/dashboard`
- API version: `X-API-Version` header
- Request tracing: `X-Request-ID` header
- Response time: `X-Response-Time-Ms` header
- Sentry: Error tracking configured via `SENTRY_DSN`

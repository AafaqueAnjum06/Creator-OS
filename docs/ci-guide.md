# CI/CD Guide

## Pipeline Overview

Creator OS uses GitHub Actions for continuous integration. Four workflows provide layered validation:

```
                    ┌─────────────────────┐
                    │   Push / PR to main │
                    └──────────┬──────────┘
                               │
            ┌──────────────────┼──────────────────┐
            ▼                  ▼                  ▼
     ┌──────────┐      ┌────────────┐      ┌───────────┐
     │ backend  │      │  frontend  │      │ playwright│
     │   .yml   │      │   .yml     │      │   .yml    │
     └────┬─────┘      └─────┬──────┘      └─────┬─────┘
          │                  │                    │
          ▼                  ▼                    ▼
    ┌─────────────────────────────────────────────────┐
    │            full-stack.yml (on PR to main)       │
    └─────────────────────────────────────────────────┘
```

---

## Available Workflows

### Backend CI (`backend.yml`)

**Triggers:** Push to `main`/`develop`, PR to `main` (backend paths)

**Paths:**
- `app/**`, `tests/**`, `requirements.txt`, `alembic/**`, `alembic.ini`, `.github/workflows/backend.yml`

**Jobs:**

| Step | What it does |
|------|-------------|
| Set up Python 3.12 | Cached pip dependencies |
| Install dependencies | `pip install -r requirements.txt` + pytest, pytest-cov, ruff |
| Run linting | `ruff check app/ tests/` |
| Run migrations check | `alembic upgrade head` against PostgreSQL service |
| Run tests | `pytest --cov=app --cov-report=term-missing --cov-fail-under=80 -v` |

**Services:** PostgreSQL 16 (ephemeral container)

**Coverage threshold:** 80% (fails if below)

### Frontend CI (`frontend.yml`)

**Triggers:** Push to `main`/`develop`, PR to `main` (frontend paths)

**Paths:**
- `frontend/**`, `.github/workflows/frontend.yml`

**Jobs:**

| Step | What it does |
|------|-------------|
| Set up Node.js 20 | Cached npm dependencies |
| Install dependencies | `npm ci` |
| Run typecheck | `npm run typecheck --if-present` |
| Run lint | `npm run lint --if-present` |
| Run tests | `npm test` |
| Run production build | `npm run build` with `NEXT_PUBLIC_API_URL` |

### Full Stack CI (`full-stack.yml`)

**Triggers:** Push/PR to `main`

**Jobs:** Backend + Frontend (parallel)

Runs both test suites in independent jobs. No E2E tests run in this workflow.

### Playwright Tests (`playwright.yml`)

**Triggers:** Push/PR to `main`/`master`

**Timeout:** 60 minutes

**Jobs:**

| Step | What it does |
|------|-------------|
| Set up Node.js LTS | — |
| Install dependencies | `npm ci` |
| Install Playwright browsers | `npx playwright install --with-deps` |
| Run Playwright tests | `npx playwright test` |
| Upload report artifact | `playwright-report/` (30-day retention) |

---

## PR Checks

Every PR to `main` triggers:

1. **Backend CI** — ruff lint, alembic migration check, pytest with 80% coverage
2. **Frontend CI** — typecheck, lint, unit tests, production build
3. **Playwright** — full E2E suite across all projects

All three must pass before merging. Check status via:

```bash
gh pr checks <pr-number>
gh pr view <pr-number> --web
```

### Required Status Checks (configured in GitHub repo settings)

- `Backend CI / test` — Python tests pass
- `Frontend CI / test` — Node.js tests pass
- `Playwright Tests / test` — E2E tests pass

---

## Artifacts

| Workflow | Artifact | Retention | Contents |
|----------|----------|-----------|----------|
| Playwright | `playwright-report` | 30 days | HTML report, traces, screenshots, videos |

Download from GitHub Actions UI or via CLI:

```bash
gh run download <run-id> --name playwright-report
```

### Local Artifact Locations

| Test Type | Output Directory |
|-----------|-----------------|
| Playwright HTML report | `e2e/reports/html/` |
| Playwright JUnit | `e2e/reports/junit/results.xml` |
| Playwright JSON | `e2e/reports/json/results.json` |
| Playwright traces | `e2e/reports/traces/` (on first retry) |
| Playwright screenshots | `e2e/reports/screenshots/` (on failure) |
| Playwright videos | `e2e/reports/videos/` (on failure) |

---

## Coverage Thresholds

| Area | Threshold | Enforced In | Check |
|------|-----------|-------------|-------|
| Backend (pytest) | 80% | `backend.yml`, `full-stack.yml` | `--cov-fail-under=80` |
| Frontend | N/A | `frontend.yml` | `npm test` (pass/fail) |

Coverage reports are printed to the console in CI:

```bash
pytest --cov=app --cov-report=term-missing --cov-fail-under=80 -v
```

To check coverage locally:

```bash
pytest --cov=app --cov-report=term-missing
pytest --cov=app --cov-report=html
# Open htmlcov/index.html in browser
```

---

## Performance Budgets

Performance budgets are enforced via Playwright tests in `e2e/performance/performance.spec.ts`:

| Metric | Budget | Enforced In |
|--------|--------|-------------|
| Page load time | < 3s | Playwright CI |
| First Contentful Paint | < 2s | Playwright CI |
| Total JS bundle size | < 500KB | Playwright CI |
| Long tasks | < 5 | Playwright CI |
| API responses (p95) | < 1s | Monitored (Prometheus) |

These are soft budgets — exceeding them fails the Playwright test suite, blocking the PR.

---

## Security Scanning

### CI Security Checks

| Check | Tool | Location | Frequency |
|-------|------|----------|-----------|
| Code linting | Ruff | `backend.yml` | Every push |
| OWASP audit | Manual | `tests/test_security_audit.py` | Per-release |
| Dependency audit | Manual | `pip-audit`, `npm audit` | Per-release |
| Secret scanning | GitHub Secret Scanning | Repository settings | Continuous |

### Security Tests

| Test File | Coverage |
|-----------|----------|
| `tests/test_security_audit.py` | OWASP Top 10 verification |
| `tests/test_security_isolation.py` | Data isolation between users |
| `tests/test_security_middleware.py` | CORS, CSP, HSTS headers |
| `e2e/security/security.spec.ts` | XSS, CSRF, data exposure, auth headers |

### OWASP Audit

A formal OWASP Top 10 audit was performed on July 2, 2026. Key findings and fixes are documented in `docs/production-validation-report.md`. Critical items resolved:

- `SECURE_COOKIES` default changed to `True`
- `/metrics` endpoint restricted to admin
- CORS restricted to specific methods/headers
- Pydantic field constraints added

---

## Load Testing Pipeline

Load testing uses Locust and is **not yet integrated into CI**. Run manually:

```bash
locust -f loadtests/locustfile.py --host=https://staging.domain.com --users=100 --spawn-rate=10
```

See [Load Testing Guide](load-testing-guide.md) for full details.

### Load Test Artifacts

| Artifact | Location | Format |
|----------|----------|--------|
| Locust report (HTML) | `loadtests/reports/` | HTML |
| Locust report (CSV) | `loadtests/reports/` | CSV |
| Grafana dashboard | `deploy/grafana/dashboards/creator-os-overview.json` | JSON |
| Prometheus alerts | `deploy/prometheus/alert.rules.yml` | YAML |

---

## Troubleshooting CI Failures

### Backend CI Failures

| Symptom | Likely Cause | Fix |
|---------|-------------|-----|
| `ModuleNotFoundError` | Missing dependency | Run `pip install -r requirements.txt` locally |
| `ruff check` fails | Linting violations | Run `ruff check --fix app/ tests/` |
| `alembic upgrade head` fails | Migration conflict | Run `alembic check` locally, resolve conflicts |
| `pytest` fails | Test regression | Run `pytest -x --tb=long` to find first failure |
| `Coverage failure: 78%` | Below 80% threshold | Add tests or exclude uncovered code |

### Frontend CI Failures

| Symptom | Likely Cause | Fix |
|---------|-------------|-----|
| `npm ci` fails | lockfile mismatch | Run `npm install` and commit updated lockfile |
| Typecheck errors | TypeScript violations | Run `npm run typecheck` locally |
| Build fails | Compilation error | Run `npm run build` with `NEXT_PUBLIC_API_URL` set |

### Playwright CI Failures

| Symptom | Likely Cause | Fix |
|---------|-------------|-----|
| Tests timeout | Server not starting | Check `webServer` config in `playwright.config.ts` |
| Visual diff failures | UI changes | Review screenshots, update with `--update-snapshots` |
| Browser installation fails | Missing deps | Ensure `npx playwright install --with-deps` runs |
| Flaky tests | Race conditions | Check wait strategies, add retry assertion |

### Common Debugging Steps

```bash
# 1. Check workflow status
gh run list --limit 5

# 2. View workflow logs
gh run view <run-id> --log

# 3. Download artifacts
gh run download <run-id> --name playwright-report

# 4. Re-run failed jobs
gh run rerun <run-id> --failed

# 5. Check specific job
gh run view <run-id> --job <job-id>
```

### CI Configuration Tips

- Playwright workflow has a 60-minute timeout — increase if test count grows significantly
- PostgreSQL service container uses `creator_secret` password — override via secrets in production
- All CI workflows use `ubuntu-latest` runners — ensure no OS-specific code sneaks in
- Cache keys include `pip` and `npm` for faster dependency installation

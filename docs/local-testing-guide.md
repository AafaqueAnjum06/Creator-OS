# Local Development Testing Guide

## Prerequisites

| Dependency | Version | Check |
|------------|---------|-------|
| Python | 3.12+ | `python --version` |
| Node.js | 20+ | `node --version` |
| npm | 10+ | `npm --version` |
| PostgreSQL | 16 (optional) | `psql --version` |
| Redis | 7+ (optional) | `redis-cli --version` |

### Python Setup

```powershell
# Create virtual environment
python -m venv venv
.\venv\Scripts\Activate

# Install dependencies
pip install -r requirements.txt

# Install dev extras
pip install pytest pytest-cov ruff locust
```

### Node Setup

```powershell
cd frontend
npm install
```

### Playwright Browsers

```powershell
# From repo root
npx playwright install --with-deps
```

---

## Environment Setup

Backend tests auto-configure defaults in `tests/conftest.py`. For most local development, no additional setup is needed — tests use SQLite in-memory by default.

### Default Test Configuration

```powershell
# These are set automatically by conftest.py:
$env:JWT_SECRET_KEY = "test-secret-key-for-testing-only"
$env:DATABASE_URL = "sqlite:///:memory:"
$env:TESTING = "1"
```

### Running with PostgreSQL (Optional)

```powershell
# Start PostgreSQL (via Docker for convenience)
docker run -d --name pg-test -e POSTGRES_DB=creator_analytics_test -e POSTGRES_USER=creator -e POSTGRES_PASSWORD=creator_secret -p 5432:5432 postgres:16-alpine

# Run tests against PostgreSQL
$env:DATABASE_URL = "postgresql+psycopg2://creator:creator_secret@localhost:5432/creator_analytics_test"
pytest -v
```

---

## Running Backend Tests

### All Tests

```powershell
# From repo root (venv must be active)
pytest

# With coverage
pytest --cov=app --cov-report=term-missing

# With coverage HTML report
pytest --cov=app --cov-report=html
# Open htmlcov/index.html
```

### By File

```powershell
pytest tests/test_auth.py -v
pytest tests/test_idempotency.py -v
pytest tests/test_user_journey.py -v
```

### By Keyword

```powershell
pytest -k "sync" -v
pytest -k "security" -v
pytest -k "idempotency and not benchmark" -v
```

### Single Test

```powershell
pytest tests/test_auth.py::test_login_success -v
pytest tests/test_auth.py::TestAuth::test_token_validation -v
```

### Debug Flags

```powershell
# Verbose with stdout
pytest -vvs

# Stop on first failure
pytest -x

# Long traceback
pytest --tb=long

# Enter debugger on failure
pytest --pdb

# Show slowest tests
pytest --durations=10
```

---

## Running Frontend Tests

```powershell
cd frontend

# Run all tests
npm test

# Run with coverage
npm test -- --coverage

# Run in watch mode
npm test -- --watch
```

### Type Checking

```powershell
npm run typecheck
```

### Linting

```powershell
npm run lint
npm run lint -- --fix
```

### Production Build Verification

```powershell
$env:NEXT_PUBLIC_API_URL = "http://localhost:8000/api/v1"
npm run build
```

---

## Running Playwright Tests

### All E2E Tests

```powershell
# Start backend first (separate terminal)
# From repo root with venv active
uvicorn app.main:app --reload --port 8000

# In another terminal, start frontend
cd frontend
npm run dev

# In third terminal, run tests
$env:BASE_URL = "http://localhost:3000"
npx playwright test
```

### By Project

```powershell
npx playwright test --project=visual-regression
npx playwright test --project=accessibility
npx playwright test --project=performance
npx playwright test --project=mobile-chrome
npx playwright test --project=security
npx playwright test --project=network
npx playwright test --project=dark-mode
```

### By Directory or File

```powershell
npx playwright test e2e/auth/
npx playwright test e2e/dashboard/
npx playwright test e2e/visual-regression/visual.spec.ts
```

### Single Test

```powershell
npx playwright test -g "dashboard page screenshot matches"
npx playwright test e2e/auth/ --grep "login"
```

### Interactive / Debug Mode

```powershell
# UI mode (recommended for debugging)
npx playwright test --ui

# Headed mode
npx playwright test --headed

# Debug mode
npx playwright test --debug
$env:PWDEBUG=1; npx playwright test

# View report
npx playwright show-report
```

---

## Running Load Tests

```powershell
# Generate a JWT token for load testing
python -c "from app.core.security import create_access_token; print(create_access_token(subject='<test_user_id>'))"

# Start Locust
$env:LOCUST_TOKEN = "eyJhbGciOi..."
locust -f loadtests/locustfile.py --host=http://localhost:8000

# Or run headless
locust -f loadtests/locustfile.py --host=http://localhost:8000 --users=50 --spawn-rate=5 --headless --run-time=5m
```

Open `http://localhost:8089` for the Locust web UI.

See [Load Testing Guide](load-testing-guide.md) for full details.

---

## Running Accessibility Tests

```powershell
# All a11y tests
npx playwright test --project=accessibility

# Single page
npx playwright test -g "dashboard page has no critical accessibility violations"
```

See [Accessibility Guide](accessibility-guide.md) for full details.

---

## Running Visual Regression Tests

```powershell
# Run visual tests
npx playwright test --project=visual-regression

# Update all screenshots (run when UI intentionally changes)
npx playwright test --project=visual-regression --update-snapshots

# Update specific screenshot
npx playwright test -g "dashboard page screenshot matches" --update-snapshots
```

Screenshots are stored alongside tests in `e2e/visual-regression/`.

---

## Test Mode Configuration

### Backend Test Mode

Set `TESTING=1` (auto-configured by `conftest.py`):

- Disables external API calls
- Uses in-memory SQLite by default
- Enables debug logging
- Bypasses OAuth (uses mock auth headers)

### E2E Test Mode

Set `TEST_MODE=true`:

- Adds `X-Test-Mode: true` header to all requests
- Adds `X-Deterministic-Responses: true` header
- Enables mock data paths in the frontend

```powershell
$env:TEST_MODE = "true"
npx playwright test
```

This is also configurable in `playwright.config.ts` via `extraHTTPHeaders`.

---

## Common Issues and Solutions

### Backend

| Issue | Solution |
|-------|----------|
| `ModuleNotFoundError: No module named 'app'` | Activate venv: `.\venv\Scripts\Activate` |
| `sqlite3.OperationalError: no such table` | Ensure `conftest.py` creates tables (automatic) |
| Tests fail with PostgreSQL but pass on SQLite | Check for PostgreSQL-specific SQL in code |
| `ruff: command not found` | Install ruff: `pip install ruff` |
| Alembic migration errors | Run `alembic upgrade head` |
| Tests timeout | Check for infinite loops or network calls |

### Frontend

| Issue | Solution |
|-------|----------|
| `npm ERR! code E404` | Run `npm install` from `frontend/` directory |
| TypeScript errors | Run `npm run typecheck` to see all errors |
| Build fails | Ensure `NEXT_PUBLIC_API_URL` is set |
| Port 3000 in use | `npx kill-port 3000` or set `PORT` env var |

### Playwright

| Issue | Solution |
|-------|----------|
| `Error: browserType.launch: Executable doesn't exist` | Run `npx playwright install --with-deps` |
| Tests fail with timeout | Check that backend and frontend are running |
| Visual diff failures | Review screenshots, update with `--update-snapshots` |
| Auth tests fail | Ensure test auth cookies are being set correctly |
| Mobile tests fail | Check viewport emulation in `playwright.config.ts` |
| `ERR_CONNECTION_REFUSED` | Start the dev servers first |
| Screenshots don't match | Check for OS-level font/rendering differences |

### Database

| Issue | Solution |
|-------|----------|
| `connection refused` | Start PostgreSQL: `docker start pg-test` |
| `role "creator" does not exist` | Create user: `CREATE USER creator WITH PASSWORD 'creator_secret';` |
| Permission denied | Grant all on database: `GRANT ALL ON DATABASE creator_analytics_test TO creator;` |

### General

| Issue | Solution |
|-------|----------|
| Git hooks fail | Check pre-commit config: `cat .git/hooks/pre-commit` |
| Docker not running | Start Docker Desktop or Docker Engine |
| Port conflicts | Check running processes: `netstat -ano \| findstr :3000` |

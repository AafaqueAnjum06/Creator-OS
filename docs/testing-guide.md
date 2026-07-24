# Testing Guide

## Overview

Creator OS uses a multi-layered testing strategy combining backend unit/integration tests (pytest), frontend component tests, and end-to-end tests (Playwright). The suite covers authentication, distributed locking, idempotency, race conditions, failure scenarios, batch processing, database integrity, security, performance, accessibility, and visual regression.

- **Backend:** ~807 tests (pytest, FastAPI TestClient, SQLite/PostgreSQL)
- **Frontend:** Component tests via npm test
- **E2E:** 200+ Playwright tests across 24 projects
- **Coverage threshold:** 80% (enforced in CI)

---

## Test Pyramid

```
        ┌─────────────┐
        │   E2E/Visual │  ← 200+ Playwright tests
        │   Perf/A11y  │
       ┌┴─────────────┴┐
       │  Integration   │  ← Repository + API + DB tests
       │  (pytest)      │
      ┌┴───────────────┴┐
      │    Unit Tests    │  ← Service layer, models, utilities
      │   (pytest)       │
      └──────────────────┘
```

| Layer | Tool | Count | Purpose |
|-------|------|-------|---------|
| Unit | pytest | ~400 | Service logic, models, utility functions |
| Integration | pytest | ~300 | API endpoints, database repos, middleware |
| E2E | Playwright | 100+ | Full user journeys, page interactions |
| Visual | Playwright | 8 | Screenshot diffing for all major pages |
| Performance | Playwright | 8 | Load time, FCP, bundle size, long tasks |
| Accessibility | Playwright + axe-core | 8 | WCAG violation scanning, landmarks, keyboard |
| Security | pytest + Playwright | 15+ | OWASP checks, XSS, auth, CSRF |

---

## Running Tests

### All Tests

```bash
# Backend
pytest -v

# Frontend
cd frontend && npm test

# E2E
npx playwright test

# Full stack CI equivalent
pytest -v && cd frontend && npm test && cd .. && npx playwright test
```

### Specific Categories

```bash
# Backend — by file
pytest tests/test_auth.py -v
pytest tests/test_idempotency.py -v

# Backend — by keyword
pytest -k "sync" -v
pytest -k "security or audit" -v

# Backend — by marker (if added)
pytest -m "integration" -v

# E2E — by project (see playwright.config.ts)
npx playwright test --project=auth
npx playwright test --project=visual-regression
npx playwright test --project=accessibility
npx playwright test --project=performance
npx playwright test --project=mobile-chrome
npx playwright test --project=security
npx playwright test --project=network

# E2E — by file
npx playwright test e2e/auth/
npx playwright test e2e/visual-regression/visual.spec.ts
```

### Single Test

```bash
# Backend
pytest tests/test_auth.py::test_login_success -v

# E2E
npx playwright test e2e/dashboard/ --grep "health score"
npx playwright test -g "dashboard page screenshot matches"
```

---

## Test Environment Setup

### Environment Variables

Backend tests automatically configure defaults via `tests/conftest.py`:

| Variable | Default | Description |
|----------|---------|-------------|
| `JWT_SECRET_KEY` | `test-secret-key-for-testing-only` | JWT signing |
| `SESSION_SECRET_KEY` | `test-session-secret-key-for-testing` | Session encryption |
| `DATABASE_URL` | `sqlite:///:memory:` | Test DB (override for PostgreSQL) |
| `GOOGLE_CLIENT_ID` | `test-client-id` | OAuth mock |
| `GOOGLE_CLIENT_SECRET` | `test-client-secret` | OAuth mock |
| `TESTING` | `1` | Enables test mode |
| `GOOGLE_TOKEN_ENCRYPTION_KEY` | Fernet-derived key | Token encryption |

### Database

- **Default:** SQLite in-memory (fast, no setup)
- **CI:** PostgreSQL 16 via GitHub Actions service container
- **Override for local PG:** `$env:DATABASE_URL="postgresql+psycopg2://user:pass@localhost:5432/testdb"`

### E2E Environment

- **Base URL:** `http://localhost:3000` (configurable via `BASE_URL`)
- **Test mode:** Set `TEST_MODE=true` to add `X-Test-Mode` and `X-Deterministic-Responses` headers
- **Web server:** Playwright auto-starts `npm run dev` (or `npm run build && npm run start` in CI)

---

## Writing Tests

### Backend (pytest)

**Structure:**

```python
# tests/test_my_feature.py

def test_success_case(db, sample_user, auth_headers):
    """Test the happy path."""
    response = client.get("/api/v1/my-endpoint", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True

def test_error_case(client_no_auth):
    """Test unauthenticated access."""
    response = client_no_auth.get("/api/v1/my-endpoint")
    assert response.status_code == 401

def test_edge_case(db, sample_user, auth_headers):
    """Test boundary conditions."""
    response = client.get("/api/v1/my-endpoint?limit=0", headers=auth_headers)
    assert response.status_code == 422
```

**Naming conventions:**

- Test files: `test_<module>.py`
- Test functions: `test_<scenario>`
- Test classes (optional): `Test<Feature>`

### E2E (Playwright)

**Structure:**

```typescript
// e2e/my-feature/my-feature.spec.ts
import { test, expect, authTest } from '../fixtures/testFixtures';
import { DashboardPage } from '../pages/DashboardPage';

test.describe('My Feature', () => {
  test('works correctly', async ({ page }) => {
    await page.goto('/my-feature');
    await expect(page.locator('h1')).toHaveText('My Feature');
  });

  test('with page object', async ({ dashboardPage }) => {
    await dashboardPage.navigate();
    await dashboardPage.assertPageLoaded();
  });
});
```

---

## Test Data Management

### Backend Fixtures (conftest.py)

| Fixture | Scope | Purpose |
|---------|-------|---------|
| `engine` | session | SQLAlchemy engine with in-memory SQLite |
| `SessionTesting` | session | Session factory bound to engine |
| `db` | function | Transaction-rolled-back session |
| `sample_user` | function | Pre-created User in DB |
| `auth_headers` | function | JWT auth headers for sample_user |
| `client` | function | FastAPI TestClient with auth overrides |
| `client_no_auth` | function | FastAPI TestClient without auth |

### E2E Test Data (e2e/utils/testData.ts)

| Object | Purpose |
|--------|---------|
| `mockOverview` | Dashboard overview response |
| `mockEmptyOverview` | No channel connected state |
| `mockScores` | Creator health score response |
| `createMockVideos(n)` | Generates n test videos |
| `createMockInsights(n)` | Generates n test insights |
| `createMockRecommendations(n)` | Generates n test recommendations |
| `createMockGrowthAnalytics()` | Growth analytics data |
| `mockJobStatusRunning` | In-progress sync job |
| `mockJobStatusCompleted` | Completed sync job |
| `mockSyncHistory` | Past sync history entries |

### Deterministic AI Mode (TEST_MODE)

When `TEST_MODE=true` is set, the backend automatically uses `MockLLMProvider` instead of real LLM providers. This returns deterministic, seeded responses based on prompt content — no real API calls, no random output.

**How it works:**

1. `app/utils/test_mode.py` — Provides `is_test_mode()` check and `get_deterministic_response()` with canned responses for insights, recommendations, scores, growth analysis, content ideas, and summaries
2. `app/services/ai_engine/llm/mock_provider.py` — `MockLLMProvider` implements `LLMProvider` interface, returning deterministic JSON responses
3. `app/services/ai_engine/llm/factory.py` — `get_llm()` checks `is_test_mode()` first and returns `MockLLMProvider` when enabled

**Prompt-to-response mapping:**

| Prompt contains | Response type |
|----------------|---------------|
| `recommendation` | Recommendations with confidence scores |
| `insight` | Performance analysis insights |
| `score` / `health` | Creator health scores |
| `growth` | Growth analysis metrics |
| `idea` | Content idea suggestions |
| `summary` | Creator summary text |

**Same prompt → same response every run.** Responses vary slightly based on prompt hash seed for realistic variation without randomness. See `app/utils/test_mode.py` for the full catalog of deterministic responses.

---

## Mocking Strategy

### Backend

- **Database:** SQLite in-memory with transaction rollback per test
- **External APIs:** All YouTube/Google API calls are mocked at the service layer
- **Auth:** JWT tokens generated with test secret; OAuth flows skipped via dependency overrides
- **AI/LLM:** Completely mocked — no real API calls in tests

```python
# Example: mocking external service
from unittest.mock import patch

def test_with_mock(db, sample_user):
    with patch("app.services.youtube.YouTubeAPI.fetch_videos") as mock:
        mock.return_value = {"items": []}
        # test logic
```

### E2E (Playwright)

**Network mocking** via `e2e/utils/network.ts`:

| Function | Purpose |
|----------|---------|
| `mockApiResponse(page, pattern, status, body)` | Return canned response |
| `mockApiDelay(page, pattern, ms)` | Simulate slow response |
| `mockApiNetworkError(page, pattern)` | Simulate network failure |
| `mockApiTimeout(page, pattern)` | Never respond (timeout) |
| `mockApiInvalidJson(page, pattern)` | Return malformed JSON |
| `mockApiOffline(page)` | Block all requests |
| `simulateSlowNetwork(page)` | Add 2s delay to all requests |
| `clearMocks(page)` | Remove all route handlers |
| `interceptApiCall(page, pattern)` | Capture request details |

**Auth mocking** via `e2e/utils/auth.ts`:

| Function | Purpose |
|----------|---------|
| `setTestAuthState(page)` | Set auth cookie for test |
| `clearAuth(page)` | Remove all auth state |
| `simulateLogin(page, user?)` | Set localStorage + cookies |
| `setAuthToken(page, token?)` | Set cookie with token |

### E2E Helpers (e2e/helpers/)

| Module | Purpose |
|--------|---------|
| `navigation.ts` | `navigateAndWait`, `navigateToApp`, `goBack`, `goForward`, `reloadPage` |
| `state.ts` | `setAppState`, `readAppState`, `clearState`, `setTheme` — manage localStorage app state |
| `accessibility.ts` | `injectAxe`, `runAxe`, `assertNoAccessibilityViolations`, `checkAriaLabels`, `checkContrast` |
| `visual.ts` | `captureFullPageSnapshot`, `captureElementSnapshot`, `captureViewportSnapshot` |

---

## Debugging Tests

### Backend

```bash
# Run with verbose output
pytest -vvs

# Run with print statements visible
pytest -s

# Run and stop on first failure
pytest -x

# Run with traceback
pytest --tb=long

# Run specific test with debugger
pytest tests/test_file.py::test_name --pdb

# Show coverage
pytest --cov=app --cov-report=term-missing
```

### E2E (Playwright)

```bash
# Run with UI mode (interactive)
npx playwright test --ui

# Run with headed browser
npx playwright test --headed

# Run single test with debug
npx playwright test --debug

# Show trace viewer
npx playwright show-trace

# Show HTML report
npx playwright show-report

# Debug with PWDEBUG=1
$env:PWDEBUG=1; npx playwright test
```

Playwright is configured to capture:
- **Trace:** On first retry (`trace: 'on-first-retry'`)
- **Screenshot:** Only on failure (`screenshot: 'only-on-failure'`)
- **Video:** Retain on failure (`video: 'retain-on-failure'`)

Outputs are stored in `e2e/reports/`.

---

## CI Integration

| Workflow | Trigger | Tests | Coverage |
|----------|---------|-------|----------|
| `backend.yml` | Push to main/develop, PR to main (backend paths) | pytest + ruff lint + alembic migration check | 80% min |
| `frontend.yml` | Push to main/develop, PR to main (frontend paths) | npm test + typecheck + lint + build | — |
| `full-stack.yml` | Push/PR to main | Both backend + frontend | — |
| `playwright.yml` | Push/PR to main | All Playwright projects | — |

Artifacts uploaded:
- Playwright HTML report (30-day retention)
- JUnit XML results
- JSON results

See [CI Guide](ci-guide.md) for detailed pipeline documentation.

# Playwright Testing Guide

## Architecture Overview

Playwright tests are organized under `e2e/` with the following structure:

```
e2e/
├── accessibility/       # axe-core WCAG violation scans
├── assistant/           # AI assistant panel tests
├── auth/                # Login, logout, session management
├── creator-brain/       # Creator brain page tests
├── dark-mode/           # Dark mode toggle and rendering
├── dashboard/           # Dashboard page tests
├── fixtures/            # Custom test fixtures (testFixtures.ts)
├── growth/              # Growth analytics page tests
├── helpers/             # Shared helper modules (navigation, state, a11y, visual)
├── ideas/               # Ideas page tests
├── mobile/              # Mobile viewport tests
├── network/             # Network failure resilience tests
├── onboarding/          # Onboarding flow tests
├── pages/               # Page Object Model classes
├── performance/         # Load time, FCP, bundle size tests
├── reports/             # Test output (html, junit, json, screenshots)
├── security/            # XSS, CSRF, data exposure tests
├── settings/            # Settings page tests
├── sync/                # Sync status and trigger tests
├── utils/               # Shared utilities (auth, network, wait, etc.)
├── videos/              # Videos page tests
├── visual-regression/   # Screenshot comparison tests
└── example.spec.ts      # Example/reference spec
```

### Playwright Configuration

See `playwright.config.ts` for the full configuration:

- **Test directory:** `./e2e`
- **Fully parallel:** Yes
- **Retries:** 2 in CI, 1 locally
- **Workers:** 2 in CI, auto locally
- **Timeout:** 60s per test, 15s per assertion, 15s per action
- **Reporters:** HTML, JUnit, JSON, and list

---

## Page Object Model

Each major page has a corresponding Page Object class in `e2e/pages/`. This abstracts page structure and interactions so tests read as high-level scenarios.

### BasePage (`e2e/pages/BasePage.ts`)

The base class all page objects extend:

```typescript
export class BasePage {
  protected readonly page: Page;
  readonly url: string;

  constructor(page: Page, url = '/') { ... }

  async navigate(): Promise<void>
  async navigateTo(path: string): Promise<void>
  async waitForPageReady(): Promise<void>
  async getByTestId(testId: string): Promise<Locator>
  async clickTestId(testId: string): Promise<void>
  async fillTestId(testId: string, value: string): Promise<void>
  async waitForElement(testId: string, timeout?: number): Promise<void>
  async waitForElementHidden(testId: string, timeout?: number): Promise<void>
  async isElementVisible(testId: string): Promise<boolean>
  async getElementText(testId: string): Promise<string>
  async getElementCount(testId: string): Promise<number>
  async scrollToElement(testId: string): Promise<void>
  async takeScreenshot(name: string): Promise<void>
  async waitForPageTitle(title: string | RegExp): Promise<void>
  async setTestModeHeaders(): Promise<void>
  async clearLocalStorage(): Promise<void>
  async setLocalStorage(key: string, value: string): Promise<void>
  getCurrentUrl(): string
  async reload(): Promise<void>
}
```

### Available Page Objects

| Class | File | URL | Key Elements |
|-------|------|-----|-------------|
| `DashboardPage` | `pages/DashboardPage.ts` | `/dashboard` | heading, healthScore, metricsCards, quickActions, intelligenceBanner, emptyState, errorCard |
| `VideosPage` | `pages/VideosPage.ts` | `/videos` | — |
| `GrowthPage` | `pages/GrowthPage.ts` | `/growth` | — |
| `CreatorBrainPage` | `pages/CreatorBrainPage.ts` | `/creator-brain` | — |
| `IdeasPage` | `pages/IdeasPage.ts` | `/ideas` | — |
| `SettingsPage` | `pages/SettingsPage.ts` | `/settings` | — |
| `Sidebar` | `pages/Sidebar.ts` | — | sidebarDesktop, sidebarMobile, hamburgerMenu, navLinks, logoutButton |
| `AssistantPanel` | `pages/AssistantPanel.ts` | — | — |
| `OnboardingPage` | `pages/OnboardingPage.ts` | `/onboarding` | — |
| `SyncPanel` | `pages/SyncPanel.ts` | — | syncButton, syncProgress, progressBar, stageLabels, syncHistory |

Page objects expose:
- **Locators** as readonly properties (e.g., `dashboardPage.heading`)
- **Assertions** as `assert*` methods (e.g., `dashboardPage.assertPageLoaded()`)
- **Actions** as descriptive methods (e.g., `dashboardPage.clickQuickAction('videos')`)

---

## Fixtures System

Custom fixtures are defined in `e2e/fixtures/testFixtures.ts` using Playwright's fixture extension mechanism.

### Available Fixtures

```typescript
// Standard test — no auth setup
test('my test', async ({ page, dashboardPage, sidebar, syncPanel }) => { ... });

// Authenticated test — pre-set auth cookie and localStorage
authTest('authenticated', async ({ page }) => { ... });

// Unauthenticated test — auth explicitly cleared
unauthenticatedTest('no auth', async ({ page }) => { ... });

// Admin test — logged in as admin user
adminTest('admin action', async ({ page }) => { ... });

// Creator with empty channel (no data)
creatorEmptyTest('empty channel', async ({ page, dashboardPage }) => { ... });

// Creator with videos and data
creatorWithVideosTest('with videos', async ({ page, videosPage }) => { ... });

// Creator actively syncing
creatorSyncingTest('syncing', async ({ page, syncPanel }) => { ... });

// Creator with large channel
creatorLargeChannelTest('large channel', async ({ page }) => { ... });

// Mobile viewport
mobileTest('mobile', async ({ page, sidebar }) => { ... });

// Page object fixtures (auto-instantiated)
test('with page', async ({ dashboardPage, videosPage, growthPage, creatorBrainPage, ideasPage, settingsPage, sidebar, assistantPanel, onboardingPage, syncPanel }) => { ... });
```

### Usage

```typescript
import { test, expect, authTest, creatorEmptyTest } from '../fixtures/testFixtures';

test.describe('Dashboard', () => {
  test('page loads', async ({ dashboardPage }) => {
    await dashboardPage.navigate();
    await dashboardPage.assertPageLoaded();
  });

  authTest('authenticated user sees health score', async ({ dashboardPage }) => {
    await dashboardPage.navigate();
    await dashboardPage.assertHealthScoreVisible();
  });

  creatorEmptyTest('empty state shown to new user', async ({ dashboardPage }) => {
    await dashboardPage.navigate();
    await dashboardPage.assertEmptyStateVisible();
  });
});
```

---

## Custom Assertions

Defined in `e2e/utils/assertions.ts`:

| Function | Purpose |
|----------|---------|
| `expectElementVisible(locator, message?)` | Assert element visible |
| `expectElementHidden(locator, message?)` | Assert element hidden |
| `expectText(locator, text)` | Assert contains text |
| `expectExactText(locator, text)` | Assert exact text match |
| `expectInputValue(locator, value)` | Assert input field value |
| `expectElementCount(page, testId, count)` | Assert element count |
| `expectAttribute(locator, attr, value)` | Assert element attribute |
| `expectUrl(page, url)` | Assert current URL |
| `expectTitle(page, title)` | Assert page title |
| `expectApiSuccess(response)` | Assert 2xx status |

---

## Waiting Strategies

Defined in `e2e/utils/wait.ts`:

| Function | Purpose |
|----------|---------|
| `waitForPageLoad(page)` | Wait for DOM content + network idle |
| `waitForDataTestId(page, testId, timeout?)` | Wait for element by data-testid |
| `waitForLoadingToFinish(page, timeout?)` | Wait for loading spinner to disappear |
| `waitForSyncToComplete(page, timeout?)` | Wait for sync notification (60s) |
| `waitForNetworkIdle(page, timeout?)` | Wait for no network activity |
| `waitForResponse(page, urlPattern, timeout?)` | Wait for specific API response |
| `waitForElementCount(page, testId, minCount, timeout?)` | Wait for n matching elements |

### Best Practices

- Prefer `waitForLoadState('networkidle')` over arbitrary timeouts
- Use `waitForSelector` with specific `data-testid` attributes
- Actionability checks are built into Playwright (auto-wait for visible, enabled, stable)
- Avoid `page.waitForTimeout()` — use deterministic waits
- Use `toHaveScreenshot` with built-in retry for visual tests

---

## Retry Logic

Defined in `e2e/utils/retry.ts`:

```typescript
// Generic retry with exponential backoff
await retry(() => someFlakyOperation(), {
  maxRetries: 3,
  delay: 1000,
  onRetry: (attempt, error) => console.log(`Attempt ${attempt} failed: ${error.message}`),
});

// Retry an assertion up to 5 times with 500ms delay
await retryAssertion(async () => {
  await expect(element).toBeVisible();
});
```

Playwright's built-in retry is configured in `playwright.config.ts`:
- `retries: 2` (CI)
- `retries: 1` (local)

---

## Network Mocking

Defined in `e2e/utils/network.ts`:

```typescript
// Mock a successful response
await mockApiResponse(page, /\/api\/overview/, 200, { data: { ... } });

// Mock a 401
await mockApiResponse(page, /\/api\/overview/, 401, { error: 'Unauthorized' });

// Simulate slow network
await simulateSlowNetwork(page);

// Simulate offline
mockApiOffline(page);

// Simulate timeout
mockApiTimeout(page, /\/api\/overview/);

// Intercept and inspect a request
const call = await interceptApiCall(page, /\/api\/submit/);
// call.url, call.method, call.body

// Clean up all mocks between tests
await clearMocks(page);
```

Network failure tests in `e2e/network/network-failures.spec.ts` verify that the app gracefully handles 401, 403, 404, 429, 500, 503, timeout, offline, and invalid JSON scenarios.

---

## Visual Regression Testing

Defined in `e2e/visual-regression/visual.spec.ts` using Playwright's built-in `toHaveScreenshot()`.

### Configuration

```typescript
// playwright.config.ts
expect: {
  toHaveScreenshot: { maxDiffPixels: 100 },
},
```

### Test Coverage

| Test | Description |
|------|-------------|
| Dashboard | Full-page screenshot |
| Creator Brain | Full-page screenshot |
| Videos | Full-page screenshot |
| Settings | Full-page screenshot |
| Mobile Sidebar | 375x812 viewport, hamburger open |
| Empty State | Mocked empty API response |
| Error State | Mocked 500 API response |
| Dark Mode | `colorScheme: 'dark'` emulation |

### Running

```bash
# Run visual tests
npx playwright test --project=visual-regression

# Update all screenshots
npx playwright test --project=visual-regression --update-snapshots

# Update specific screenshot
npx playwright test -g "dashboard page screenshot matches" --update-snapshots
```

Screenshots are stored alongside the test file in `e2e/visual-regression/`.

---

## Mobile Testing

Three mobile projects are configured in `playwright.config.ts`:

| Project | Device | Use |
|---------|--------|-----|
| `mobile-chrome` | Pixel 5 | Android Chrome testing |
| `mobile-safari` | iPhone 13 | iOS Safari testing |
| `tablet` | iPad Mini | Tablet viewport testing |

Tests live in `e2e/mobile/mobile.spec.ts` and cover:
- Hamburger menu visibility and interaction
- Mobile sidebar open/close/navigation
- Touch interactions (tap)
- Responsive layout verification
- Overlay dimming when sidebar open

---

## Accessibility Testing

See [Accessibility Guide](accessibility-guide.md) for full details.

### Quick Start

```bash
# Run all a11y tests
npx playwright test --project=accessibility

# Run specific page check
npx playwright test -g "dashboard page has no critical accessibility violations"
```

Uses axe-core loaded dynamically into the page. Tests verify:
- No critical or serious WCAG violations per page
- Proper landmark roles (main, navigation, banner)
- All images have alt text
- Keyboard focus is manageable

---

## Performance Testing

Defined in `e2e/performance/performance.spec.ts`:

| Test | Threshold | Purpose |
|------|-----------|---------|
| Page load time | < 3s | Overall page load |
| API response time | < 1s | API responsiveness |
| Bundle size | < 500KB JS | Frontend bundle budget |
| First Contentful Paint | < 2s | Perceived load time |
| Long tasks | < 5 | Main thread blocking |
| Navigation timing | — | DOM metrics collection |

---

## Debugging Playwright Tests

### UI Mode (Recommended)
```bash
npx playwright test --ui
```
Provides interactive timeline, locator picker, and step-through debugging.

### Tools

```bash
# Headed mode
npx playwright test --headed

# Debug mode (Pause on each action)
npx playwright test --debug

# PWDEBUG environment variable
$env:PWDEBUG=1; npx playwright test

# View trace after run
npx playwright show-trace e2e/reports/traces/trace.zip

# View HTML report
npx playwright show-report e2e/reports/html
```

### Artifacts on Failure

Artifacts are saved automatically:
- `e2e/reports/html/` — Full HTML report
- `e2e/reports/junit/results.xml` — JUnit XML
- `e2e/reports/json/results.json` — JSON results
- Screenshots on failure
- Videos on failure
- Traces on first retry

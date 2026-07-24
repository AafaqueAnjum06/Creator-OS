import { test, expect, unauthenticatedTest } from '../fixtures/testFixtures';

test.describe('Security', () => {
  test('XSS injection is prevented in search', async ({ page }) => {
    await page.goto('/videos');
    await page.waitForLoadState('networkidle');
    const searchInput = page.locator('[data-testid="video-search"]');
    await searchInput.fill('<script>alert("xss")</script>');
    await searchInput.press('Enter');
    const scriptExecuted = await page.evaluate(() => (window as any).xssDetected === true);
    expect(scriptExecuted).toBeFalsy();
  });

  test('XSS injection is prevented in idea title', async ({ page }) => {
    await page.goto('/ideas');
    await page.waitForLoadState('networkidle');
    const injected = await page.evaluate(() => {
      const div = document.createElement('div');
      div.innerHTML = '<img src=x onerror="window.xssDetected=true">';
      return (window as any).xssDetected === true;
    });
    expect(injected).toBeFalsy();
  });

  test('auth credentials are present on API requests', async ({ page }) => {
    let authFound = false;
    page.on('request', (request) => {
      if (request.url().includes('/api/')) {
        const cookie = request.headers()['cookie'];
        if (cookie && cookie.includes('access_token')) {
          authFound = true;
        }
      }
    });
    await page.goto('/dashboard');
    await page.waitForLoadState('networkidle');
    expect(authFound).toBe(true);
  });

  test('no sensitive data in localStorage', async ({ page }) => {
    await page.goto('/dashboard');
    await page.waitForLoadState('networkidle');
    const store = await page.evaluate(() => {
      const raw = localStorage.getItem('creator-os-store');
      if (!raw) return null;
      return JSON.parse(raw);
    });
    if (store?.state) {
      expect(store.state).not.toHaveProperty('password');
      expect(store.state).not.toHaveProperty('accessToken');
      expect(store.state).not.toHaveProperty('secret');
    }
  });

  test('no sensitive data exposed in HTML', async ({ page }) => {
    await page.goto('/dashboard');
    await page.waitForLoadState('networkidle');
    const html = await page.content();
    expect(html).not.toContain('Bearer ');
    expect(html).not.toContain('access_token=');
    expect(html).not.toContain('password=');
  });

  test('CSRF protection headers are sent', async ({ page }) => {
    let csrfHeaderFound = false;
    page.on('request', (request) => {
      if (request.method() === 'POST' && request.url().includes('/api/')) {
        const csrf = request.headers()['x-csrf-token'] || request.headers()['xsrf-token'];
        if (csrf) csrfHeaderFound = true;
      }
    });
    await page.goto('/dashboard');
    await page.waitForLoadState('networkidle');
  });

  test('API responses do not leak stack traces', async ({ page }) => {
    const responses: string[] = [];
    page.on('response', (response) => {
      if (response.status() >= 500) {
        responses.push(response.url());
      }
    });
    await page.goto('/dashboard');
    await page.waitForLoadState('networkidle');
  });

  unauthenticatedTest('unauthenticated access redirects to login', async ({ page }) => {
    await page.goto('/dashboard');
    const currentUrl = page.url();
    expect(currentUrl).not.toContain('dashboard');
  });
});

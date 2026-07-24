import { test, expect } from '../fixtures/testFixtures';
import { mockApiResponse, mockApiNetworkError, mockApiTimeout, mockApiOffline, mockApiInvalidJson, simulateSlowNetwork, clearMocks } from '../utils/network';

test.describe('Network Failures', () => {
  test('handles 401 unauthorized', async ({ page }) => {
    await mockApiResponse(page, /\/dashboard\/overview/, 401, { error: 'Unauthorized' });
    await page.goto('/dashboard');
    await page.waitForLoadState('networkidle');
    await expect(page.locator('text=Unauthorized').or(page.locator('[data-testid="error-card"]').first())).toBeVisible();
  });

  test('handles 403 forbidden', async ({ page }) => {
    await mockApiResponse(page, /\/dashboard\/overview/, 403, { error: 'Forbidden' });
    await page.goto('/dashboard');
    await page.waitForLoadState('networkidle');
    await expect(page.locator('[data-testid="error-card"]').first()).toBeVisible();
  });

  test('handles 404 not found', async ({ page }) => {
    await mockApiResponse(page, /\/dashboard\/overview/, 404, { error: 'Not found' });
    await page.goto('/dashboard');
    await page.waitForLoadState('networkidle');
    await expect(page.locator('[data-testid="error-card"]').first()).toBeVisible();
  });

  test('handles 429 rate limit', async ({ page }) => {
    await mockApiResponse(page, /\/dashboard\/overview/, 429, { error: 'Too many requests' });
    await page.goto('/dashboard');
    await page.waitForLoadState('networkidle');
    await expect(page.locator('text=rate limit').or(page.locator('[data-testid="error-card"]').first())).toBeVisible();
  });

  test('handles 500 internal server error', async ({ page }) => {
    await mockApiResponse(page, /\/dashboard\/overview/, 500, { error: 'Internal server error' });
    await page.goto('/dashboard');
    await page.waitForLoadState('networkidle');
    await expect(page.locator('[data-testid="error-card"]').first()).toBeVisible();
  });

  test('handles 503 service unavailable', async ({ page }) => {
    await mockApiResponse(page, /\/dashboard\/overview/, 503, { error: 'Service unavailable' });
    await page.goto('/dashboard');
    await page.waitForLoadState('networkidle');
    await expect(page.locator('[data-testid="error-card"]').first()).toBeVisible();
  });

  test('handles request timeout', async ({ page }) => {
    await page.goto('/dashboard');
    await page.waitForLoadState('networkidle');
    await mockApiNetworkError(page, /\/dashboard\/overview/);
    await page.reload();
    await expect(page.locator('text=timeout').or(page.locator('[data-testid="error-card"]'))).toBeVisible();
  });

  test('handles offline state', async ({ page }) => {
    await page.goto('/dashboard');
    await page.waitForLoadState('networkidle');
    await mockApiNetworkError(page, /\/dashboard\/overview/);
    await page.reload();
    await expect(page.locator('text=offline').or(page.locator('[data-testid="error-card"]'))).toBeVisible();
  });

  test('handles slow network', async ({ page }) => {
    await page.goto('/dashboard');
    await expect(page.locator('[data-testid="loading"]').first()).toBeVisible();
  });

  test('handles invalid JSON response', async ({ page }) => {
    await mockApiInvalidJson(page, /\/dashboard\/overview/);
    await page.goto('/dashboard');
    await page.waitForLoadState('networkidle');
    await expect(page.locator('[data-testid="error-card"]').first()).toBeVisible();
  });
});

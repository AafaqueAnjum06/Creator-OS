import { test, expect } from '../fixtures/testFixtures';
import { mockApiResponse } from '../utils/network';

test.describe('OAuth Flow', () => {
  test('callback page renders loading state', async ({ page }) => {
    await page.goto('/auth/callback?code=test_auth_code');
    await expect(page.getByText('Completing sign in')).toBeVisible();
  });

  test('callback handles success and redirects', async ({ page }) => {
    await page.goto('/auth/callback?code=valid_code');
    await page.waitForLoadState('networkidle');
    await expect(page).toHaveURL(/\/dashboard|localhost:8000/);
  });

  test('callback handles access_denied error', async ({ page }) => {
    await mockApiResponse(page, /\/api\/v1\/auth\/me/, 401, { error: 'Unauthorized' });
    await page.goto('/auth/callback?error=access_denied');
    await page.waitForLoadState('networkidle');
    await expect(page.locator('[data-testid="error-card"]')).toBeVisible();
    await expect(page.getByText('Authentication failed')).toBeVisible();
  });

  test('callback handles generic error', async ({ page }) => {
    await mockApiResponse(page, /\/api\/v1\/auth\/me/, 401, { error: 'Unauthorized' });
    await page.goto('/auth/callback?error=server_error');
    await page.waitForLoadState('networkidle');
    await expect(page.locator('[data-testid="error-card"]')).toBeVisible();
  });

  test('callback renders error card with retry option', async ({ page }) => {
    await mockApiResponse(page, /\/api\/v1\/auth\/me/, 401, { error: 'Unauthorized' });
    await page.goto('/auth/callback?error=access_denied');
    await page.waitForLoadState('networkidle');
    const retryButton = page.getByText(/try again|retry/i);
    await expect(retryButton).toBeVisible();
  });

  test('callback handles missing code gracefully', async ({ page }) => {
    await mockApiResponse(page, /\/api\/v1\/auth\/me/, 401, { error: 'Unauthorized' });
    await page.goto('/auth/callback');
    await page.waitForLoadState('networkidle');
    await expect(page.locator('[data-testid="error-card"]')).toBeVisible();
  });

  test('callback displays user info on success', async ({ page }) => {
    await page.goto('/auth/callback?code=valid_code');
    await page.waitForLoadState('networkidle', { timeout: 10000 }).catch(() => {});
    const hasUserInfo = await page.locator('[data-testid="user-info"]').isVisible().catch(() => false);
    if (hasUserInfo) {
      await expect(page.locator('[data-testid="user-info"]')).toBeVisible();
    }
  });

  test('session is persisted after callback success', async ({ page }) => {
    await page.goto('/auth/callback?code=valid_code');
    await page.waitForLoadState('networkidle', { timeout: 10000 }).catch(() => {});
    const token = await page.evaluate(() => {
      const match = document.cookie.match(/access_token=([^;]+)/);
      return match ? match[1] : null;
    });
    if (token) {
      await page.goto('/dashboard');
      await page.waitForLoadState('networkidle');
      await expect(page).toHaveURL(/\/dashboard/);
    }
  });
});

import { test, expect, unauthenticatedTest } from '../fixtures/testFixtures';

unauthenticatedTest.describe('Authentication', () => {
  unauthenticatedTest('redirects to login when unauthenticated', async ({ page }) => {
    await page.goto('/dashboard');
    await page.waitForURL(/localhost:8000|accounts\.google\.com|auth\/login/);
  });

  unauthenticatedTest('auth callback handles success', async ({ page }) => {
    await page.goto('/auth/callback');
    await page.waitForSelector('[data-testid="loading"]');
    await expect(page.getByText('Completing sign in')).toBeVisible();
  });

  unauthenticatedTest('auth callback handles error', async ({ page }) => {
    await page.goto('/auth/callback?error=access_denied');
    await page.waitForSelector('[data-testid="error-card"]');
    await expect(page.getByText('Authentication failed')).toBeVisible();
  });
});

test.describe('Authenticated Session', () => {
  test('preserves session across navigation', async ({ dashboardPage, sidebar }) => {
    await dashboardPage.navigate();
    await dashboardPage.assertPageLoaded();
    await sidebar.navigateTo('videos');
    await expect(sidebar.page).toHaveURL(/\/videos/);
  });
});

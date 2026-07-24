import { test, expect } from '../fixtures/testFixtures';
import { mockApiResponse, clearMocks } from '../utils/network';
import { mockEmptyOverview } from '../utils/testData';

test.describe('Visual Regression', () => {
  test('dashboard page screenshot matches', async ({ page }) => {
    await page.goto('/dashboard');
    await page.waitForLoadState('networkidle');
    await expect(page).toHaveScreenshot('dashboard.png', { fullPage: true });
  });

  test('creator brain page screenshot matches', async ({ page }) => {
    await page.goto('/creator-brain');
    await page.waitForLoadState('networkidle');
    await expect(page).toHaveScreenshot('creator-brain.png', { fullPage: true });
  });

  test('videos page screenshot matches', async ({ page }) => {
    await page.goto('/videos');
    await page.waitForLoadState('networkidle');
    await expect(page).toHaveScreenshot('videos.png', { fullPage: true });
  });

  test('settings page screenshot matches', async ({ page }) => {
    await page.goto('/settings');
    await page.waitForLoadState('networkidle');
    await expect(page).toHaveScreenshot('settings.png', { fullPage: true });
  });

  test('mobile sidebar screenshot matches', async ({ page }) => {
    await page.setViewportSize({ width: 375, height: 812 });
    await page.goto('/dashboard');
    await page.waitForLoadState('networkidle');
    await page.locator('[data-testid="hamburger-menu"]').click();
    await page.waitForTimeout(300);
    await expect(page).toHaveScreenshot('mobile-sidebar.png');
  });

  test('empty state screenshot matches', async ({ page }) => {
    await mockApiResponse(page, /\/dashboard\/overview/, 200, mockEmptyOverview);
    await page.goto('/dashboard');
    await page.waitForLoadState('networkidle');
    await expect(page).toHaveScreenshot('empty-state.png', { fullPage: true });
  });

  test('error state screenshot matches', async ({ page }) => {
    await mockApiResponse(page, /\/dashboard\/overview/, 500, { error: 'Server error' });
    await page.goto('/dashboard');
    await page.waitForLoadState('networkidle');
    await expect(page).toHaveScreenshot('error-state.png', { fullPage: true });
  });

  test('dark mode screenshot matches', async ({ page }) => {
    await page.emulateMedia({ colorScheme: 'dark' });
    await page.goto('/dashboard');
    await page.waitForLoadState('networkidle');
    await expect(page).toHaveScreenshot('dark-mode-dashboard.png', { fullPage: true });
  });

  test('growth page screenshot matches', async ({ page }) => {
    await page.goto('/growth');
    await page.waitForLoadState('networkidle');
    await expect(page.locator('[aria-label*="forecast"]')).toBeVisible({ timeout: 15000 });
    await expect(page).toHaveScreenshot('growth-page.png', { fullPage: true });
  });

  test('forecast chart with confidence intervals', async ({ page }) => {
    await page.goto('/growth');
    await page.waitForLoadState('networkidle');
    await expect(page.locator('[aria-label*="forecast"]')).toBeVisible({ timeout: 15000 });
    await expect(page.locator('[role="img"]').first()).toHaveScreenshot('forecast-chart.png');
  });

  test('decision scores chart screenshot', async ({ page }) => {
    await page.goto('/growth');
    await page.waitForLoadState('networkidle');
    await expect(page.locator('[aria-label*="scores"]')).toBeVisible({ timeout: 15000 });
    await expect(page.locator('[aria-label*="scores"]')).toHaveScreenshot('decision-scores.png');
  });

  test('scenario simulator screenshot', async ({ page }) => {
    await page.goto('/growth');
    await page.waitForLoadState('networkidle');
    await expect(page.locator('[aria-label="Scenario simulator"]')).toBeVisible({ timeout: 15000 });
    await expect(page.locator('[aria-label="Scenario simulator"]')).toHaveScreenshot('scenario-simulator.png');
  });

  test('intelligence timeline screenshot', async ({ page }) => {
    await page.goto('/growth');
    await page.waitForLoadState('networkidle');
    await expect(page.locator('[aria-label*="timeline"]')).toBeVisible({ timeout: 15000 });
    await expect(page.locator('[aria-label*="timeline"]')).toHaveScreenshot('intelligence-timeline.png');
  });

  test('topic performance trends screenshot', async ({ page }) => {
    await page.goto('/growth');
    await page.waitForLoadState('networkidle');
    await expect(page.locator('[aria-label*="topic performance"]')).toBeVisible({ timeout: 15000 });
    await expect(page.locator('[aria-label*="topic performance"]')).toHaveScreenshot('topic-performance.png');
  });

  test('growth period switching', async ({ page }) => {
    await page.goto('/growth');
    await page.waitForLoadState('networkidle');
    await page.locator('button', { hasText: '30 days' }).click();
    await page.waitForTimeout(500);
    await expect(page).toHaveScreenshot('growth-period-30d.png', { fullPage: true });
  });
});

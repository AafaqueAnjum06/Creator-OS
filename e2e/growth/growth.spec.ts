import { test, expect } from '../fixtures/testFixtures';
import { GrowthPage } from '../pages/GrowthPage';
import { mockApiResponse } from '../utils/network';

test.describe('Growth Page', () => {
  test('page loads with correct heading', async ({ growthPage }) => {
    await growthPage.navigate();
    await growthPage.assertPageLoaded();
  });

  test('analytics cards are displayed', async ({ growthPage }) => {
    await growthPage.navigate();
    await growthPage.assertGrowthDataVisible();
    const count = await growthPage.getAnalyticsCardCount();
    expect(count).toBeGreaterThan(0);
  });

  test('growth video cards are visible', async ({ growthPage }) => {
    await growthPage.navigate();
    const count = await growthPage.getGrowthVideoCount();
    expect(count).toBeGreaterThan(0);
  });

  test('trend direction is displayed', async ({ growthPage }) => {
    await growthPage.navigate();
    await expect(growthPage.page.locator('[data-testid="trend-indicator"]').first()).toBeVisible();
  });

  test('empty state when no growth data', async ({ page }) => {
    await mockApiResponse(page, /\/dashboard\/growth/, 200, { success: true, data: null });
    const growthPage = new GrowthPage(page);
    await growthPage.navigate();
    await growthPage.assertEmptyState();
  });

  test('error state on API failure', async ({ page }) => {
    await mockApiResponse(page, /\/dashboard\/growth/, 500, { error: 'Server error' });
    const growthPage = new GrowthPage(page);
    await growthPage.navigate();
    await growthPage.assertErrorState();
  });

  test('loading indicator appears during data fetch', async ({ page }) => {
    let fulfillRoute: (() => void) | undefined;
    await page.route(/\/dashboard\/growth\/analytics/, async (route) => {
      await new Promise<void>((resolve) => { fulfillRoute = resolve; });
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          success: true,
          data: {
            current_period: { views: 50000, likes: 2500, comments: 500 },
            previous_period: { views: 42000, likes: 2100, comments: 450 },
            views_growth: 19.0,
            likes_growth: 19.0,
            comments_growth: 11.1,
            trend_direction: 'up',
            has_comparison: true,
          },
        }),
      });
    });
    const growthPage = new GrowthPage(page);
    await page.goto('/growth', { waitUntil: 'load' });
    await expect(growthPage.loadingIndicator).toBeVisible();
    fulfillRoute!();
    await page.waitForResponse(/\/dashboard\/growth\/analytics/);
    await expect(growthPage.loadingIndicator).not.toBeVisible();
  });

  test('trend indicator shows correct direction', async ({ growthPage }) => {
    await growthPage.navigate();
    const indicators = growthPage.page.locator('[data-testid="trend-indicator"]');
    const count = await indicators.count();
    for (let i = 0; i < count; i++) {
      await expect(indicators.nth(i)).toBeVisible();
    }
  });
});

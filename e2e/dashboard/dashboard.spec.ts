import { test, expect } from '../fixtures/testFixtures';
import { DashboardPage } from '../pages/DashboardPage';
import { mockApiResponse } from '../utils/network';
import { mockEmptyOverview } from '../utils/testData';

test.describe('Dashboard', () => {
  test('page loads with correct heading', async ({ dashboardPage }) => {
    await dashboardPage.navigate();
    await dashboardPage.assertPageLoaded();
  });

  test('health score is visible', async ({ dashboardPage }) => {
    await dashboardPage.navigate();
    await dashboardPage.assertHealthScoreVisible();
    await dashboardPage.assertScoreValue(0);
  });

  test('metrics cards are displayed', async ({ dashboardPage, page }) => {
    await dashboardPage.navigate();
    await expect(dashboardPage.channelMetricsHeading).toBeVisible();
    const count = await dashboardPage.getMetricsCount();
    expect(count).toBeGreaterThan(0);
  });

  test('quick actions render four items', async ({ dashboardPage }) => {
    await dashboardPage.navigate();
    await dashboardPage.assertQuickActionsVisible();
  });

  test('intelligence banner is visible', async ({ dashboardPage }) => {
    await dashboardPage.navigate();
    await dashboardPage.assertIntelligenceBannerVisible();
  });

  test('empty state when no channel is connected', async ({ page }) => {
    await mockApiResponse(page, /\/api\/v1\/dashboard\/overview/, 200, mockEmptyOverview);
    const dashboardPage = new DashboardPage(page);
    await dashboardPage.navigate();
    await expect(dashboardPage.emptyState).toBeVisible();
  });

  test('error state when API fails', async ({ page }) => {
    await mockApiResponse(page, /\/api\/v1\/dashboard\/overview/, 500, { error: 'Server error' });
    const dashboardPage = new DashboardPage(page);
    await dashboardPage.navigate();
    await expect(dashboardPage.errorCard).toBeVisible();
  });

  test('channel metrics heading is visible', async ({ dashboardPage }) => {
    await dashboardPage.navigate();
    await dashboardPage.assertMetricsVisible();
  });
});

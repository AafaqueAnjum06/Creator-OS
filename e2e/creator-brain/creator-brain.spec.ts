import { test, expect } from '../fixtures/testFixtures';
import { CreatorBrainPage } from '../pages/CreatorBrainPage';
import { mockApiResponse } from '../utils/network';

test.describe('Creator Brain Page', () => {
  test('page loads with correct heading', async ({ creatorBrainPage }) => {
    await creatorBrainPage.navigate();
    await creatorBrainPage.assertPageLoaded();
  });

  test('insights section is visible with cards', async ({ creatorBrainPage }) => {
    await creatorBrainPage.navigate();
    await creatorBrainPage.assertInsightsVisible();
    const count = await creatorBrainPage.getInsightCount();
    expect(count).toBeGreaterThan(0);
  });

  test('recommendations section is visible with cards', async ({ creatorBrainPage }) => {
    await creatorBrainPage.navigate();
    await creatorBrainPage.assertRecommendationsVisible();
    const count = await creatorBrainPage.getRecommendationCount();
    expect(count).toBeGreaterThan(0);
  });

  test('feedback buttons work on recommendations', async ({ creatorBrainPage }) => {
    await creatorBrainPage.navigate();
    const count = await creatorBrainPage.getRecommendationCount();
    if (count > 0) {
      await creatorBrainPage.clickFeedback(0, 'applied');
      await creatorBrainPage.clickFeedback(0, 'not_useful');
      await creatorBrainPage.clickFeedback(0, 'remind_later');
    }
  });

  test('empty state for insights when none exist', async ({ page }) => {
    await mockApiResponse(page, /\/creator-brain\/insights/, 200, { success: true, data: [] });
    const creatorBrainPage = new CreatorBrainPage(page);
    await creatorBrainPage.navigate();
    await creatorBrainPage.assertEmptyState();
  });

  test('empty state for recommendations when none exist', async ({ page }) => {
    await mockApiResponse(page, /\/creator-brain\/recommendations/, 200, { success: true, data: [] });
    const creatorBrainPage = new CreatorBrainPage(page);
    await creatorBrainPage.navigate();
    await creatorBrainPage.assertEmptyState();
  });

  test('error state on API failure', async ({ page }) => {
    await mockApiResponse(page, /\/creator-brain\//, 500, { error: 'Server error' });
    const creatorBrainPage = new CreatorBrainPage(page);
    await creatorBrainPage.navigate();
    await creatorBrainPage.assertErrorState();
  });

  test('loading indicator appears during fetch', async ({ page }) => {
    let fulfillInsights: (() => void) | undefined;
    let fulfillRecommendations: (() => void) | undefined;
    await page.route(/\/creator-brain\/insights/, async (route) => {
      await new Promise<void>((resolve) => { fulfillInsights = resolve; });
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          success: true,
          data: {
            insights: [
              {
                id: 1,
                title: 'Increase Upload Frequency',
                description: 'Posting 3+ times per week can boost engagement by 40%',
                confidence: 0.85,
                priority: 'high',
                source: 'verified',
                created_at: new Date().toISOString(),
              },
            ],
          },
        }),
      });
    });
    await page.route(/\/creator-brain\/recommendations/, async (route) => {
      await new Promise<void>((resolve) => { fulfillRecommendations = resolve; });
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          success: true,
          data: {
            recommendations: [
              {
                id: 1,
                content: 'Try creating a video series on trending topics in your niche',
                confidence: 0.82,
                recommendation_type: 'content',
                created_at: new Date().toISOString(),
              },
            ],
          },
        }),
      });
    });
    const loadingIndicator = page.locator('[data-testid="loading"]');
    await page.goto('/creator-brain', { waitUntil: 'load' });
    await expect(loadingIndicator.first()).toBeVisible();
    fulfillInsights!();
    fulfillRecommendations!();
    await expect(loadingIndicator).toHaveCount(0);
  });
});

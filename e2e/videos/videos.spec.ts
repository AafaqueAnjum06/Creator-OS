import { test, expect } from '../fixtures/testFixtures';
import { VideosPage } from '../pages/VideosPage';
import { mockApiResponse } from '../utils/network';

test.describe('Videos Page', () => {
  test('page loads with correct heading', async ({ videosPage }) => {
    await videosPage.navigate();
    await videosPage.assertPageLoaded();
  });

  test('search input works', async ({ videosPage }) => {
    await videosPage.navigate();
    await expect(videosPage.searchInput).toBeVisible();
    await videosPage.searchVideos('test');
    await expect(videosPage.searchInput).toHaveValue('test');
  });

  test('sort buttons are visible and clickable', async ({ videosPage }) => {
    await videosPage.navigate();
    const sortCount = await videosPage.sortButtons.count();
    expect(sortCount).toBeGreaterThan(0);
    await videosPage.sortBy('views');
    await videosPage.sortBy('date');
  });

  test('video cards are rendered', async ({ videosPage }) => {
    await videosPage.navigate();
    const count = await videosPage.getVideoCount();
    expect(count).toBeGreaterThan(0);
  });

  test('empty state is shown when no videos exist', async ({ page }) => {
    await mockApiResponse(page, /\/dashboard\/videos/, 200, { success: true, data: [] });
    const videosPage = new VideosPage(page);
    await videosPage.navigate();
    await videosPage.assertEmptyState();
  });

  test('error state is shown on API failure', async ({ page }) => {
    await mockApiResponse(page, /\/dashboard\/videos/, 500, { error: 'Failed to load' });
    const videosPage = new VideosPage(page);
    await videosPage.navigate();
    await videosPage.assertErrorState();
  });

  test('loading state is visible during fetch', async ({ page }) => {
    let fulfillRoute: (() => void) | undefined;
    await page.route(/\/api\/v1\/dashboard\/videos/, async (route) => {
      await new Promise<void>((resolve) => { fulfillRoute = resolve; });
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          success: true,
          data: { items: [
            { id: 1, youtube_video_id: 'v1', title: 'V1', published_at: new Date().toISOString(), views: 100, likes: 10, comments: 1, thumbnail_url: null },
          ], page: 1, page_size: 50, total: 1 },
        }),
      });
    });
    const videosPage = new VideosPage(page);
    await page.goto('/videos', { waitUntil: 'load' });
    await expect(videosPage.loadingIndicator).toBeVisible();
    fulfillRoute!();
    await page.waitForResponse(/\/dashboard\/videos/);
    await expect(videosPage.loadingIndicator).not.toBeVisible();
  });

  test('video card click navigates to detail', async ({ videosPage, page }) => {
    await videosPage.navigate();
    const count = await videosPage.getVideoCount();
    if (count > 0) {
      await videosPage.clickVideoCard(0);
      await expect(page).toHaveURL(/\/videos\//);
    }
  });
});

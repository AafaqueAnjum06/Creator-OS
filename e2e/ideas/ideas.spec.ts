import { test, expect } from '../fixtures/testFixtures';
import { IdeasPage } from '../pages/IdeasPage';
import { mockApiResponse } from '../utils/network';

test.describe('Ideas Page', () => {
  test('page loads with correct heading', async ({ ideasPage }) => {
    await ideasPage.navigate();
    await ideasPage.assertPageLoaded();
  });

  test('idea cards are rendered', async ({ ideasPage }) => {
    await ideasPage.navigate();
    const count = await ideasPage.getIdeaCount();
    expect(count).toBeGreaterThan(0);
  });

  test('save toggle works on idea cards', async ({ ideasPage }) => {
    await ideasPage.navigate();
    const count = await ideasPage.getIdeaCount();
    if (count > 0) {
      await ideasPage.toggleSaveIdea(0);
      await expect(ideasPage.saveButtons.nth(0)).toHaveAttribute('aria-pressed', 'true');
      await ideasPage.toggleSaveIdea(0);
    }
  });

  test('empty state when no ideas', async ({ page }) => {
    await mockApiResponse(page, /\/creator-brain\/recommendations/, 200, { success: true, data: [] });
    const ideasPage = new IdeasPage(page);
    await ideasPage.navigate();
    await ideasPage.assertEmptyState();
  });

  test('error state on API failure', async ({ page }) => {
    await mockApiResponse(page, /\/creator-brain\/recommendations/, 500, { error: 'Server error' });
    const ideasPage = new IdeasPage(page);
    await ideasPage.navigate();
    await ideasPage.assertErrorState();
  });

  test('loading indicator during fetch', async ({ page }) => {
    let fulfillRoute: (() => void) | undefined;
    await page.route(/\/api\/v1\/creator-brain\/recommendations/, async (route) => {
      await new Promise<void>((resolve) => { fulfillRoute = resolve; });
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          success: true,
          data: {
            recommendations: [
              { id: 1, recommendation_type: 'content', content: 'Test idea', confidence: 0.8, created_at: new Date().toISOString() },
            ],
          },
        }),
      });
    });
    const ideasPage = new IdeasPage(page);
    await page.goto('/ideas', { waitUntil: 'load' });
    await expect(ideasPage.loadingIndicator).toBeVisible();
    fulfillRoute!();
    await page.waitForResponse(/\/creator-brain\/recommendations/);
    await expect(ideasPage.loadingIndicator).not.toBeVisible();
  });

  test('idea text is displayed', async ({ ideasPage }) => {
    await ideasPage.navigate();
    const count = await ideasPage.getIdeaCount();
    if (count > 0) {
      const text = await ideasPage.getIdeaText(0);
      expect(text.length).toBeGreaterThan(0);
    }
  });
});

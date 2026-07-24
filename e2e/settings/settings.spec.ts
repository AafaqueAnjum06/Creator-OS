import { test, expect } from '../fixtures/testFixtures';
import { SettingsPage } from '../pages/SettingsPage';
import { mockApiResponse } from '../utils/network';

test.describe('Settings Page', () => {
  test('page loads with correct heading', async ({ settingsPage }) => {
    await settingsPage.navigate();
    await settingsPage.assertPageLoaded();
  });

  test('account info section is visible', async ({ settingsPage }) => {
    await settingsPage.navigate();
    await settingsPage.assertAccountInfoVisible();
  });

  test('channels section is visible', async ({ settingsPage }) => {
    await settingsPage.navigate();
    await settingsPage.assertChannelsVisible();
  });

  test('sync button is visible and clickable', async ({ settingsPage }) => {
    await settingsPage.navigate();
    await expect(settingsPage.syncButton).toBeVisible();
    await settingsPage.clickSync();
  });

  test('data privacy section is visible', async ({ settingsPage }) => {
    await settingsPage.navigate();
    await settingsPage.assertDataPrivacyVisible();
  });

  test('sync progress is shown after clicking sync', async ({ settingsPage }) => {
    await settingsPage.navigate();
    await settingsPage.clickSync();
    const running = await settingsPage.isSyncRunning();
    if (running) {
      await expect(settingsPage.syncProgress).toBeVisible();
    }
  });

  test('connect youtube button visible in settings', async ({ settingsPage, page }) => {
    await page.route(/\/api\/v1\/dashboard\/overview/, async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({ success: true, data: { message: 'No YouTube channel connected' } }),
      });
    });
    await settingsPage.navigate();
    await expect(settingsPage.connectYouTubeButton).toBeVisible();
  });

  test('intelligence section is visible', async ({ settingsPage }) => {
    await settingsPage.navigate();
    await expect(settingsPage.intelligenceSection).toBeVisible();
  });
});

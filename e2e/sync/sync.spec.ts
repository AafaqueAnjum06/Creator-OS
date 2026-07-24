import { test, expect } from '../fixtures/testFixtures';
import { SettingsPage } from '../pages/SettingsPage';
import { mockApiResponse } from '../utils/network';
import { mockJobStatusRunning, mockJobStatusCompleted } from '../utils/testData';

const MOCK_FULL_SYNC_RESPONSE = {
  success: true,
  data: { job_id: 1, status: 'pending' },
};

test.describe('Sync', () => {
  test('sync button is visible on settings page', async ({ settingsPage }) => {
    await settingsPage.navigate();
    await expect(settingsPage.syncButton).toBeVisible();
  });

  test('sync progress appears after clicking sync', async ({ settingsPage, page }) => {
    await mockApiResponse(page, /\/channels\/\d+\/full-sync/, 200, MOCK_FULL_SYNC_RESPONSE);
    await mockApiResponse(page, /\/jobs\/\d+/, 200, mockJobStatusRunning);
    await settingsPage.navigate();
    await settingsPage.clickSync();
    await expect(settingsPage.syncProgress).toBeVisible({ timeout: 10000 });
  });

  test('sync progress bar is visible during active sync', async ({ page }) => {
    await mockApiResponse(page, /\/channels\/\d+\/full-sync/, 200, MOCK_FULL_SYNC_RESPONSE);
    await mockApiResponse(page, /\/jobs\/\d+/, 200, mockJobStatusRunning);
    const settingsPage = new SettingsPage(page);
    await settingsPage.navigate();
    await settingsPage.clickSync();
    await expect(settingsPage.syncProgress).toBeVisible({ timeout: 10000 });
  });

  test('complete notification appears after sync', async ({ page }) => {
    await mockApiResponse(page, /\/channels\/\d+\/full-sync/, 200, MOCK_FULL_SYNC_RESPONSE);
    await mockApiResponse(page, /\/jobs\/\d+/, 200, mockJobStatusCompleted);
    const settingsPage = new SettingsPage(page);
    await settingsPage.navigate();
    await settingsPage.clickSync();
    await settingsPage.assertSyncComplete();
  });

  test('error notification on sync failure', async ({ page }) => {
    await mockApiResponse(page, /\/channels\/\d+\/full-sync/, 200, MOCK_FULL_SYNC_RESPONSE);
    await mockApiResponse(page, /\/jobs\/\d+/, 200, {
      success: true,
      data: { id: 1, job_type: 'sync', status: 'failed', progress: 100, error: 'Sync failed', created_at: new Date().toISOString(), completed_at: null, stages: [], stage_summary: { total: 0, completed: 0, running: 0, failed: 0, pending: 0 } },
    });
    const settingsPage = new SettingsPage(page);
    await settingsPage.navigate();
    await settingsPage.clickSync();
    await settingsPage.assertSyncFailed();
  });

  test('sync history section is accessible', async ({ settingsPage }) => {
    await settingsPage.navigate();
    await expect(settingsPage.syncHistory).toBeVisible();
  });

  test('channel selector visible after sync', async ({ settingsPage }) => {
    await settingsPage.navigate();
    await expect(settingsPage.channelSelector).toBeVisible();
  });
});

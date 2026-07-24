import { expect, type Locator } from '@playwright/test';
import { BasePage } from './BasePage';

export class SettingsPage extends BasePage {
  readonly url = '/settings';

  readonly heading: Locator;
  readonly accountSection: Locator;
  readonly channelsSection: Locator;
  readonly syncButton: Locator;
  readonly syncProgress: Locator;
  readonly connectYouTubeButton: Locator;
  readonly channelSelector: Locator;
  readonly syncHistory: Locator;
  readonly dataPrivacySection: Locator;
  readonly intelligenceSection: Locator;

  constructor(page: import('@playwright/test').Page) {
    super(page, '/settings');
    this.heading = page.locator('h1');
    this.accountSection = page.locator('main').getByRole('heading', { name: 'Account' });
    this.channelsSection = page.getByText('Connected Channels');
    this.syncButton = page.locator('[data-testid="sync-button"]');
    this.syncProgress = page.locator('[data-testid="sync-progress"]');
    this.connectYouTubeButton = page.getByText('Connect YouTube');
    this.channelSelector = page.locator('button').filter({ hasText: /Connected/ });
    this.syncHistory = page.locator('main').getByRole('heading', { name: 'Sync History' });
    this.dataPrivacySection = page.getByText('Data & Privacy');
    this.intelligenceSection = page.getByText('Creator Intelligence');
  }

  async assertPageLoaded(): Promise<void> {
    await expect(this.page).toHaveURL(/\/settings/);
    await expect(this.heading).toContainText('Settings');
  }

  async assertAccountInfoVisible(): Promise<void> {
    await expect(this.accountSection).toBeVisible();
  }

  async assertChannelsVisible(): Promise<void> {
    await expect(this.channelsSection).toBeVisible();
  }

  async assertDataPrivacyVisible(): Promise<void> {
    await expect(this.dataPrivacySection).toBeVisible();
  }

  async clickSync(): Promise<void> {
    await this.syncButton.click();
  }

  async isSyncRunning(): Promise<boolean> {
    return this.syncProgress.isVisible().catch(() => false);
  }

  async clickConnectYouTube(): Promise<void> {
    await this.connectYouTubeButton.click();
  }

  async assertSyncComplete(): Promise<void> {
    await expect(this.page.locator('text=Intelligence updated successfully')).toBeVisible({ timeout: 60000 });
  }

  async assertSyncFailed(): Promise<void> {
    await expect(this.page.locator('text=Sync failed')).toBeVisible({ timeout: 60000 });
  }

  async openChannelSelector(): Promise<void> {
    await this.channelSelector.click();
  }
}

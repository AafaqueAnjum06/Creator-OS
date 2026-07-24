import { expect, type Locator, type Page } from '@playwright/test';
import { waitForPageLoad, waitForLoadingToFinish } from '../utils/wait';

export class SyncPanel {
  readonly page: Page;

  readonly syncButton: Locator;
  readonly syncProgress: Locator;
  readonly syncNotification: Locator;
  readonly syncDetails: Locator;
  readonly syncHistory: Locator;
  readonly channelSelector: Locator;
  readonly progressBar: Locator;
  readonly stageLabels: Locator;
  readonly currentStage: Locator;
  readonly errorNotification: Locator;
  readonly loadingIndicator: Locator;

  constructor(page: Page) {
    this.page = page;
    this.syncButton = page.locator('[data-testid="sync-button"]');
    this.syncProgress = page.locator('[data-testid="sync-progress"]');
    this.syncNotification = page.locator('[data-testid="sync-notification"]');
    this.syncDetails = page.locator('[data-testid="sync-details"]');
    this.syncHistory = page.locator('[data-testid="sync-history"]');
    this.channelSelector = page.locator('[data-testid="channel-select"]');
    this.progressBar = page.locator('[data-testid="progress-bar"]');
    this.stageLabels = page.locator('[data-testid="sync-stage"]');
    this.currentStage = page.locator('[data-testid="current-stage"]');
    this.errorNotification = page.locator('[data-testid="sync-error"]');
    this.loadingIndicator = page.locator('[data-testid="loading"]');
  }

  async startSync(): Promise<void> {
    await this.syncButton.click();
  }

  async selectChannel(channelName: string): Promise<void> {
    await this.channelSelector.selectOption(channelName);
  }

  async waitForSyncComplete(timeout = 60000): Promise<void> {
    await this.page.waitForFunction(
      () => {
        const el = document.querySelector('[data-testid="sync-notification"]');
        return el !== null && el.textContent?.includes('successfully');
      },
      { timeout }
    );
  }

  async waitForSyncError(timeout = 60000): Promise<void> {
    await this.errorNotification.waitFor({ state: 'visible', timeout });
  }

  async assertSyncButtonVisible(): Promise<void> {
    await expect(this.syncButton).toBeVisible();
  }

  async assertProgressVisible(): Promise<void> {
    await expect(this.syncProgress).toBeVisible();
  }

  async assertSyncDetailsVisible(): Promise<void> {
    await expect(this.syncDetails).toBeVisible();
  }

  async assertSyncCompleted(): Promise<void> {
    await expect(this.syncNotification).toContainText('successfully');
  }

  async assertSyncErrorVisible(): Promise<void> {
    await expect(this.errorNotification).toBeVisible();
  }

  async assertStageProgressVisible(): Promise<void> {
    await expect(this.stageLabels.first()).toBeVisible();
  }

  async assertSyncHistoryVisible(): Promise<void> {
    await expect(this.syncHistory).toBeVisible();
  }

  async getStageCount(): Promise<number> {
    return this.stageLabels.count();
  }

  async getCurrentStageText(): Promise<string> {
    return (await this.currentStage.textContent()) ?? '';
  }

  async getProgressPercentage(): Promise<number> {
    const value = await this.progressBar.getAttribute('aria-valuenow');
    return value ? parseInt(value, 10) : 0;
  }
}

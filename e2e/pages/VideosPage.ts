import { expect, type Locator } from '@playwright/test';
import { BasePage } from './BasePage';

export class VideosPage extends BasePage {
  readonly url = '/videos';

  readonly heading: Locator;
  readonly searchInput: Locator;
  readonly sortButtons: Locator;
  readonly videoCards: Locator;
  readonly emptyState: Locator;
  readonly errorCard: Locator;
  readonly loadingIndicator: Locator;

  constructor(page: import('@playwright/test').Page) {
    super(page, '/videos');
    this.heading = page.locator('h1');
    this.searchInput = page.locator('[data-testid="video-search"]');
    this.sortButtons = page.locator('[data-testid="video-sort"]');
    this.videoCards = page.locator('[data-testid="video-card"]');
    this.emptyState = page.locator('[data-testid="empty-state"]');
    this.errorCard = page.locator('[data-testid="error-card"]');
    this.loadingIndicator = page.locator('[data-testid="loading"]').first();
  }

  async assertPageLoaded(): Promise<void> {
    await expect(this.page).toHaveURL(/\/videos/);
    await expect(this.heading).toContainText('Videos');
  }

  async searchVideos(query: string): Promise<void> {
    await this.searchInput.fill(query);
    await this.page.waitForTimeout(300);
  }

  async sortBy(sort: 'views' | 'likes' | 'date'): Promise<void> {
    await this.page.locator(`[data-testid="video-sort"]`).filter({ hasText: sort }).click();
  }

  async getVideoCount(): Promise<number> {
    return this.videoCards.count();
  }

  async assertVideosVisible(): Promise<void> {
    await expect(this.searchInput).toBeVisible();
  }

  async assertEmptyState(): Promise<void> {
    await expect(this.emptyState).toBeVisible();
  }

  async assertErrorState(): Promise<void> {
    await expect(this.errorCard).toBeVisible();
  }

  async clickVideoCard(index = 0): Promise<void> {
    await this.videoCards.nth(index).click();
  }

  async getVideoTitle(index = 0): Promise<string> {
    return this.videoCards.nth(index).locator('h3').textContent() ?? '';
  }
}

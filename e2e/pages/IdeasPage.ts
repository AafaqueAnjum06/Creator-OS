import { expect, type Locator } from '@playwright/test';
import { BasePage } from './BasePage';

export class IdeasPage extends BasePage {
  readonly url = '/ideas';

  readonly heading: Locator;
  readonly ideaCards: Locator;
  readonly saveButtons: Locator;
  readonly emptyState: Locator;
  readonly errorCard: Locator;
  readonly loadingIndicator: Locator;

  constructor(page: import('@playwright/test').Page) {
    super(page, '/ideas');
    this.heading = page.locator('h1');
    this.ideaCards = page.locator('[data-testid="idea-card"]');
    this.saveButtons = page.locator('[data-testid="idea-save"]');
    this.emptyState = page.locator('[data-testid="empty-state"]');
    this.errorCard = page.locator('[data-testid="error-card"]');
    this.loadingIndicator = page.locator('[data-testid="loading"]').first();
  }

  async assertPageLoaded(): Promise<void> {
    await expect(this.page).toHaveURL(/\/ideas/);
    await expect(this.heading).toContainText('Ideas');
  }

  async getIdeaCount(): Promise<number> {
    return this.ideaCards.count();
  }

  async toggleSaveIdea(index = 0): Promise<void> {
    await this.saveButtons.nth(index).click();
  }

  async assertEmptyState(): Promise<void> {
    await expect(this.emptyState).toBeVisible();
  }

  async assertErrorState(): Promise<void> {
    await expect(this.errorCard).toBeVisible();
  }

  async getIdeaText(index = 0): Promise<string> {
    return this.ideaCards.nth(index).locator('p').first().textContent() ?? '';
  }
}

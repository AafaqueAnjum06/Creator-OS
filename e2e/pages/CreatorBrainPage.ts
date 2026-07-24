import { expect, type Locator } from '@playwright/test';
import { BasePage } from './BasePage';

export class CreatorBrainPage extends BasePage {
  readonly url = '/creator-brain';

  readonly heading: Locator;
  readonly insightCards: Locator;
  readonly recommendationCards: Locator;
  readonly feedbackButtons: Locator;
  readonly emptyState: Locator;
  readonly errorCard: Locator;
  readonly loadingIndicator: Locator;
  readonly insightsHeading: Locator;
  readonly recommendationsHeading: Locator;

  constructor(page: import('@playwright/test').Page) {
    super(page, '/creator-brain');
    this.heading = page.locator('h1');
    this.insightCards = page.locator('[data-testid="insight-card"]');
    this.recommendationCards = page.locator('[data-testid="recommendation-card"]');
    this.feedbackButtons = page.locator('[data-testid="feedback-button"]');
    this.emptyState = page.locator('[data-testid="empty-state"]');
    this.errorCard = page.locator('[data-testid="error-card"]');
    this.loadingIndicator = page.locator('[data-testid="loading"]');
    this.insightsHeading = page.getByRole('heading', { name: 'Insights' });
    this.recommendationsHeading = page.getByRole('heading', { name: /Recommendations/ });
  }

  async assertPageLoaded(): Promise<void> {
    await expect(this.page).toHaveURL(/\/creator-brain/);
    await expect(this.heading).toContainText('Creator Brain');
  }

  async assertInsightsVisible(): Promise<void> {
    await expect(this.insightsHeading).toBeVisible();
  }

  async assertRecommendationsVisible(): Promise<void> {
    await expect(this.recommendationsHeading).toBeVisible();
  }

  async getInsightCount(): Promise<number> {
    return this.insightCards.count();
  }

  async getRecommendationCount(): Promise<number> {
    return this.recommendationCards.count();
  }

  async clickFeedback(recommendationIndex: number, type: 'applied' | 'not_useful' | 'remind_later'): Promise<void> {
    const card = this.recommendationCards.nth(recommendationIndex);
    await card.locator(`[data-testid="feedback-button"][data-feedback-type="${type}"]`).click();
  }

  async assertEmptyState(): Promise<void> {
    await expect(this.emptyState).toBeVisible();
  }

  async assertErrorState(): Promise<void> {
    await expect(this.errorCard).toBeVisible();
  }
}

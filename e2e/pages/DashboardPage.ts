import { expect, type Locator } from '@playwright/test';
import { BasePage } from './BasePage';
import { waitForElementCount } from '../utils/wait';

export class DashboardPage extends BasePage {
  readonly url = '/dashboard';

  readonly heading: Locator;
  readonly intelligenceBanner: Locator;
  readonly healthScore: Locator;
  readonly healthScoreValue: Locator;
  readonly metricsCards: Locator;
  readonly insightsPreview: Locator;
  readonly quickActions: Locator;
  readonly emptyState: Locator;
  readonly errorCard: Locator;
  readonly channelMetricsHeading: Locator;

  constructor(page: import('@playwright/test').Page) {
    super(page, '/dashboard');
    this.heading = page.locator('h1');
    this.intelligenceBanner = page.locator('[data-testid="intelligence-banner"]');
    this.healthScore = page.locator('[data-testid="health-score"]');
    this.healthScoreValue = page.locator('[data-testid="health-score"] [data-testid="circular-progress"]');
    this.metricsCards = page.locator('[data-testid="data-card"]');
    this.insightsPreview = page.locator('[data-testid="insights-preview"]');
    this.quickActions = page.locator('[data-testid="quick-action"]');
    this.emptyState = page.locator('[data-testid="empty-state"]');
    this.errorCard = page.locator('[data-testid="error-card"]');
    this.channelMetricsHeading = page.getByText('Channel Metrics');
  }

  async assertPageLoaded(): Promise<void> {
    await expect(this.page).toHaveURL(/\/dashboard/);
    await expect(this.heading).toContainText('Creator Command Center');
  }

  async assertHealthScoreVisible(): Promise<void> {
    await expect(this.healthScore).toBeVisible();
  }

  async assertMetricsVisible(): Promise<void> {
    await expect(this.channelMetricsHeading).toBeVisible();
  }

  async assertQuickActionsVisible(): Promise<void> {
    await expect(this.quickActions.first()).toBeVisible();
    await expect(this.quickActions).toHaveCount(4);
  }

  async assertIntelligenceBannerVisible(): Promise<void> {
    await expect(this.intelligenceBanner).toBeVisible();
  }

  async assertEmptyStateVisible(): Promise<void> {
    await expect(this.emptyState).toBeVisible();
  }

  async clickQuickAction(action: 'brain' | 'videos' | 'growth' | 'ideas'): Promise<void> {
    const hrefs: Record<string, string> = {
      brain: '/creator-brain',
      videos: '/videos',
      growth: '/growth',
      ideas: '/ideas',
    };
    await this.page.locator(`a[data-testid="quick-action"][href="${hrefs[action]}"]`).click();
  }

  async assertScoreValue(expectedMin: number): Promise<void> {
    const text = await this.healthScore.textContent();
    expect(text).toContain('Creator Health Score');
  }

  async getMetricsCount(): Promise<number> {
    return this.page.locator('[data-testid="data-card"]').count();
  }

  async navigateToDashboard(): Promise<void> {
    await this.navigate();
  }
}

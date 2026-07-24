import { expect, type Locator } from '@playwright/test';
import { BasePage } from './BasePage';

export class GrowthPage extends BasePage {
  readonly url = '/growth';

  readonly heading: Locator;
  readonly periodButtons: Locator;
  readonly forecastChart: Locator;
  readonly decisionScoreChart: Locator;
  readonly scenarioSimulator: Locator;
  readonly timelineChart: Locator;
  readonly growthVideoCards: Locator;
  readonly emptyState: Locator;
  readonly errorCard: Locator;
  readonly loadingIndicator: Locator;
  readonly velocityCard: Locator;
  readonly periodComparisonCard: Locator;

  constructor(page: import('@playwright/test').Page) {
    super(page, '/growth');
    this.heading = page.locator('h1');
    this.periodButtons = page.locator('button', { hasText: /7 days|14 days|30 days|90 days/ });
    this.forecastChart = page.locator('[role="figure"][aria-label*="forecast"]');
    this.decisionScoreChart = page.locator('[role="figure"][aria-label*="scores"]');
    this.scenarioSimulator = page.locator('[aria-label="Scenario simulator"]');
    this.timelineChart = page.locator('[aria-label*="timeline"]');
    this.growthVideoCards = page.locator('[data-testid="growth-video-card"]');
    this.emptyState = page.locator('[data-testid="empty-state"]');
    this.errorCard = page.locator('[data-testid="error-card"]');
    this.loadingIndicator = page.locator('[data-testid="loading"]');
    this.velocityCard = page.locator('text=Growth Velocity').locator('..');
    this.periodComparisonCard = page.locator('text=Period Comparison').locator('..');
  }

  async assertPageLoaded(): Promise<void> {
    await expect(this.page).toHaveURL(/\/growth/);
    await expect(this.heading).toContainText('Growth');
  }

  async selectPeriod(period: '7 days' | '14 days' | '30 days' | '90 days'): Promise<void> {
    await this.page.locator('button', { hasText: period }).click();
    await this.page.waitForTimeout(500);
  }

  async assertForecastChartVisible(): Promise<void> {
    await expect(this.forecastChart).toBeVisible({ timeout: 10000 });
  }

  async assertDecisionScoreChartVisible(): Promise<void> {
    await expect(this.decisionScoreChart).toBeVisible({ timeout: 10000 });
  }

  async assertScenarioSimulatorVisible(): Promise<void> {
    await expect(this.scenarioSimulator).toBeVisible({ timeout: 10000 });
  }

  async assertTimelineVisible(): Promise<void> {
    await expect(this.timelineChart).toBeVisible({ timeout: 10000 });
  }

  async getGrowthVideoCount(): Promise<number> {
    return this.growthVideoCards.count();
  }

  async assertEmptyState(): Promise<void> {
    await expect(this.emptyState).toBeVisible();
  }

  async assertErrorState(): Promise<void> {
    await expect(this.errorCard).toBeVisible();
  }

  async runScenario(scenarioLabel: string): Promise<void> {
    await this.scenarioSimulator.locator('button[role="tab"]', { hasText: scenarioLabel }).click();
    await this.page.waitForTimeout(200);
    await this.scenarioSimulator.locator('button', { hasText: 'Run Simulation' }).click();
    await this.page.waitForTimeout(1000);
  }
}

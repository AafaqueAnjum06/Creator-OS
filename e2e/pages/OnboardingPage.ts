import { expect, type Locator } from '@playwright/test';
import { BasePage } from './BasePage';

export class OnboardingPage extends BasePage {
  readonly url = '/onboarding';

  readonly stepContainers: Locator;
  readonly continueButton: Locator;
  readonly connectYouTubeButton: Locator;
  readonly backButton: Locator;
  readonly tryAgainButton: Locator;
  readonly skipToDashboardButton: Locator;
  readonly goToDashboardButton: Locator;
  readonly progressIndicator: Locator;
  readonly syncProgressBar: Locator;

  constructor(page: import('@playwright/test').Page) {
    super(page, '/onboarding');
    this.stepContainers = page.locator('[data-testid="onboarding-step"]');
    this.continueButton = page.getByText('Continue');
    this.connectYouTubeButton = page.getByText('Connect YouTube');
    this.backButton = page.getByText('Back');
    this.tryAgainButton = page.getByText('Try Again');
    this.skipToDashboardButton = page.getByText('Skip to Dashboard');
    this.goToDashboardButton = page.getByText('Go to Dashboard');
    this.progressIndicator = page.locator('.flex.items-center.justify-between');
    this.syncProgressBar = page.locator('.bg-primary.h-2\\.5');
  }

  async assertPageLoaded(): Promise<void> {
    await expect(this.page).toHaveURL(/\/onboarding/);
  }

  async assertStep(step: string): Promise<void> {
    await expect(this.page.locator(`[data-testid="onboarding-step"][data-step="${step}"]`)).toBeVisible();
  }

  async clickContinue(): Promise<void> {
    await this.continueButton.click();
  }

  async clickBack(): Promise<void> {
    await this.backButton.click();
  }

  async clickConnectYouTube(): Promise<void> {
    await this.connectYouTubeButton.click();
  }

  async clickTryAgain(): Promise<void> {
    await this.tryAgainButton.click();
  }

  async clickSkipToDashboard(): Promise<void> {
    await this.skipToDashboardButton.click();
  }

  async clickGoToDashboard(): Promise<void> {
    await this.goToDashboardButton.click();
  }

  async assertWelcomeStep(): Promise<void> {
    await this.assertStep('welcome');
  }

  async assertYoutubeStep(): Promise<void> {
    await this.assertStep('youtube');
  }

  async assertSyncingStep(): Promise<void> {
    await this.assertStep('syncing');
  }

  async assertCompleteStep(): Promise<void> {
    await this.assertStep('complete');
  }

  async assertErrorStep(): Promise<void> {
    await this.assertStep('error');
  }
}

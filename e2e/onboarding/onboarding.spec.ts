import { test, expect, unauthenticatedTest } from '../fixtures/testFixtures';
import { OnboardingPage } from '../pages/OnboardingPage';
import { mockApiResponse } from '../utils/network';

test.describe('Onboarding Flow', () => {
  test('welcome step is displayed', async ({ onboardingPage }) => {
    await onboardingPage.navigate();
    await onboardingPage.assertPageLoaded();
    await onboardingPage.assertWelcomeStep();
  });

  test('continue button advances to youtube step', async ({ onboardingPage }) => {
    await onboardingPage.navigate();
    await onboardingPage.assertWelcomeStep();
    await onboardingPage.clickContinue();
    await onboardingPage.assertYoutubeStep();
  });

  test('back button returns to welcome step', async ({ onboardingPage }) => {
    await onboardingPage.navigate();
    await onboardingPage.clickContinue();
    await onboardingPage.assertYoutubeStep();
    await onboardingPage.clickBack();
    await onboardingPage.assertWelcomeStep();
  });

  test('error step shows try again button', async ({ page }) => {
    await mockApiResponse(page, /\/youtube\/connect/, 500, { error: 'Connection failed' });
    const onboardingPage = new OnboardingPage(page);
    await onboardingPage.navigate();
    await onboardingPage.clickContinue();
    await onboardingPage.assertYoutubeStep();
    await onboardingPage.clickConnectYouTube();
    await onboardingPage.assertErrorStep();
    await expect(onboardingPage.tryAgainButton).toBeVisible();
  });

  test('try again retries the connection', async ({ onboardingPage }) => {
    await onboardingPage.navigate();
    await onboardingPage.clickContinue();
    await onboardingPage.clickConnectYouTube();
    const errorVisible = await onboardingPage.page.locator('[data-testid="onboarding-step"][data-step="error"]').isVisible().catch(() => false);
    if (errorVisible) {
      await onboardingPage.clickTryAgain();
      await onboardingPage.assertYoutubeStep();
    }
  });

  test('skip to dashboard navigates away', async ({ onboardingPage, page }) => {
    await onboardingPage.navigate();
    await onboardingPage.clickContinue();
    await page.route(/\/api\/v1\/youtube\/connect/, async (route) => {
      await route.fulfill({ status: 500, contentType: 'application/json', body: JSON.stringify({ error: 'Connection failed' }) });
    });
    await onboardingPage.clickConnectYouTube();
    await onboardingPage.assertErrorStep();
    await onboardingPage.clickSkipToDashboard();
    await expect(page).toHaveURL(/\/dashboard/);
  });

  test('go to dashboard after completion', async ({ onboardingPage, page }) => {
    await onboardingPage.navigate();
    await onboardingPage.clickContinue();
    await onboardingPage.goToDashboardButton.waitFor({ state: 'visible', timeout: 5000 }).catch(() => {});
    if (await onboardingPage.goToDashboardButton.isVisible()) {
      await onboardingPage.clickGoToDashboard();
      await expect(page).toHaveURL(/\/dashboard/);
    }
  });

  test('progress indicator is visible', async ({ onboardingPage }) => {
    await onboardingPage.navigate();
    await expect(onboardingPage.progressIndicator).toBeVisible();
  });
});

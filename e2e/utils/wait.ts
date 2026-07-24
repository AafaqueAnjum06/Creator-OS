import { Page, Locator } from '@playwright/test';

export async function waitForPageLoad(page: Page): Promise<void> {
  await page.waitForLoadState('domcontentloaded');
  await page.waitForLoadState('networkidle');
}

export async function waitForDataTestId(page: Page, testId: string, timeout = 10000): Promise<Locator> {
  const locator = page.locator(`[data-testid="${testId}"]`);
  await locator.waitFor({ state: 'visible', timeout });
  return locator;
}

export async function waitForLoadingToFinish(page: Page, timeout = 15000): Promise<void> {
  const loadingLocator = page.locator('[data-testid="loading"]');
  if (await loadingLocator.isVisible({ timeout: 3000 }).catch(() => false)) {
    await loadingLocator.waitFor({ state: 'hidden', timeout });
  }
}

export async function waitForSyncToComplete(page: Page, timeout = 60000): Promise<void> {
  await page.waitForFunction(
    () => {
      const el = document.querySelector('[data-testid="sync-notification"]');
      return el !== null && el.textContent?.includes('successfully');
    },
    { timeout }
  );
}

export async function waitForNetworkIdle(page: Page, timeout = 10000): Promise<void> {
  await page.waitForLoadState('networkidle', { timeout });
}

export async function waitForResponse(page: Page, urlPattern: RegExp, timeout = 15000): Promise<void> {
  await page.waitForResponse(urlPattern, { timeout });
}

export async function waitForElementCount(page: Page, testId: string, minCount: number, timeout = 10000): Promise<void> {
  await page.waitForFunction(
    ({ testId, minCount }: { testId: string; minCount: number }) => {
      return document.querySelectorAll(`[data-testid="${testId}"]`).length >= minCount;
    },
    { testId, minCount },
    { timeout }
  );
}

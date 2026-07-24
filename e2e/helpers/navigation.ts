import { Page } from '@playwright/test';

export async function navigateAndWait(page: Page, url: string): Promise<void> {
  await page.goto(url);
  await page.waitForLoadState('domcontentloaded');
  await page.waitForLoadState('networkidle');
}

export async function navigateToApp(page: Page, path = '/'): Promise<void> {
  await navigateAndWait(page, path);
}

export async function goBack(page: Page): Promise<void> {
  await page.goBack();
  await page.waitForLoadState('networkidle');
}

export async function goForward(page: Page): Promise<void> {
  await page.goForward();
  await page.waitForLoadState('networkidle');
}

export async function reloadPage(page: Page): Promise<void> {
  await page.reload();
  await page.waitForLoadState('networkidle');
}

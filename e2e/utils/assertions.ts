import { expect, Page, Locator } from '@playwright/test';

export async function expectElementVisible(locator: Locator, message?: string): Promise<void> {
  await expect(locator, message).toBeVisible();
}

export async function expectElementHidden(locator: Locator, message?: string): Promise<void> {
  await expect(locator, message).toBeHidden();
}

export async function expectText(locator: Locator, text: string | RegExp): Promise<void> {
  await expect(locator).toContainText(text);
}

export async function expectExactText(locator: Locator, text: string): Promise<void> {
  await expect(locator).toHaveText(text);
}

export async function expectInputValue(locator: Locator, value: string): Promise<void> {
  await expect(locator).toHaveValue(value);
}

export async function expectElementCount(page: Page, testId: string, count: number): Promise<void> {
  await expect(page.locator(`[data-testid="${testId}"]`)).toHaveCount(count);
}

export async function expectAttribute(
  locator: Locator,
  attribute: string,
  value: string | RegExp
): Promise<void> {
  await expect(locator).toHaveAttribute(attribute, value);
}

export async function expectUrl(page: Page, url: string | RegExp): Promise<void> {
  await expect(page).toHaveURL(url);
}

export async function expectTitle(page: Page, title: string | RegExp): Promise<void> {
  await expect(page).toHaveTitle(title);
}

export async function expectApiSuccess(response: { status: () => number }): Promise<void> {
  expect(response.status()).toBeGreaterThanOrEqual(200);
  expect(response.status()).toBeLessThan(300);
}

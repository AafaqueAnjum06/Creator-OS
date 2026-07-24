import { Page, Locator, expect } from '@playwright/test';
import { getTestModeHeader } from '../utils/testMode';
import { waitForPageLoad, waitForLoadingToFinish } from '../utils/wait';

export class BasePage {
  protected readonly page: Page;
  readonly url: string;

  constructor(page: Page, url = '/') {
    this.page = page;
    this.url = url;
  }

  async navigate(): Promise<void> {
    await this.page.goto(this.url);
    await waitForPageLoad(this.page);
  }

  async navigateTo(path: string): Promise<void> {
    await this.page.goto(path);
    await waitForPageLoad(this.page);
  }

  async waitForPageReady(): Promise<void> {
    await waitForPageLoad(this.page);
    await waitForLoadingToFinish(this.page);
  }

  async getByTestId(testId: string): Promise<Locator> {
    return this.page.locator(`[data-testid="${testId}"]`);
  }

  async clickTestId(testId: string): Promise<void> {
    await this.page.locator(`[data-testid="${testId}"]`).click();
  }

  async fillTestId(testId: string, value: string): Promise<void> {
    await this.page.locator(`[data-testid="${testId}"]`).fill(value);
  }

  async waitForElement(testId: string, timeout = 10000): Promise<void> {
    await this.page.locator(`[data-testid="${testId}"]`).waitFor({ state: 'visible', timeout });
  }

  async waitForElementHidden(testId: string, timeout = 10000): Promise<void> {
    await this.page.locator(`[data-testid="${testId}"]`).waitFor({ state: 'hidden', timeout });
  }

  async isElementVisible(testId: string): Promise<boolean> {
    return this.page.locator(`[data-testid="${testId}"]`).isVisible().catch(() => false);
  }

  async getElementText(testId: string): Promise<string> {
    return this.page.locator(`[data-testid="${testId}"]`).textContent() ?? '';
  }

  async getElementCount(testId: string): Promise<number> {
    return this.page.locator(`[data-testid="${testId}"]`).count();
  }

  async scrollToElement(testId: string): Promise<void> {
    await this.page.locator(`[data-testid="${testId}"]`).scrollIntoViewIfNeeded();
  }

  async takeScreenshot(name: string): Promise<void> {
    await this.page.screenshot({ path: `e2e/reports/screenshots/${name}.png`, fullPage: true });
  }

  async waitForPageTitle(title: string | RegExp): Promise<void> {
    await expect(this.page).toHaveTitle(title);
  }

  async setTestModeHeaders(): Promise<void> {
    const headers = getTestModeHeader();
    await this.page.setExtraHTTPHeaders(headers);
  }

  async clearLocalStorage(): Promise<void> {
    await this.page.evaluate(() => localStorage.clear());
  }

  async setLocalStorage(key: string, value: string): Promise<void> {
    await this.page.evaluate(
      ({ k, v }) => localStorage.setItem(k, v),
      { k: key, v: value }
    );
  }

  getCurrentUrl(): string {
    return this.page.url();
  }

  async reload(): Promise<void> {
    await this.page.reload();
    await this.waitForPageReady();
  }
}

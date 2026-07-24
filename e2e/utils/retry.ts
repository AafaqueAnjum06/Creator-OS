import { APIResponse, Page } from '@playwright/test';

export async function retry<T>(
  fn: () => Promise<T>,
  options: { maxRetries?: number; delay?: number; onRetry?: (attempt: number, error: Error) => void } = {}
): Promise<T> {
  const { maxRetries = 3, delay = 1000, onRetry } = options;
  let lastError: Error | undefined;

  for (let attempt = 1; attempt <= maxRetries; attempt++) {
    try {
      return await fn();
    } catch (error) {
      lastError = error as Error;
      if (attempt < maxRetries) {
        if (onRetry) onRetry(attempt, lastError);
        await new Promise((resolve) => setTimeout(resolve, delay * attempt));
      }
    }
  }

  throw lastError;
}

export async function retryAssertion(
  assertion: () => Promise<void>,
  options: { maxRetries?: number; delay?: number } = {}
): Promise<void> {
  await retry(assertion, { maxRetries: options.maxRetries ?? 5, delay: options.delay ?? 500 });
}

export async function waitForSelectorStable(
  page: Page,
  selector: string,
  timeout = 10000
): Promise<void> {
  await page.waitForSelector(selector, { timeout });
  await page.waitForLoadState('networkidle');
  await page.waitForTimeout(300);
}

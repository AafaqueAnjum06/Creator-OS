import { test, expect } from '../fixtures/testFixtures';

test.describe('Token Refresh', () => {
  test('handles expired token gracefully', async ({ page }) => {
    await page.goto('/dashboard');
    await page.waitForLoadState('networkidle');
    await page.evaluate(() => {
      document.cookie = 'access_token=expired; path=/; max-age=0';
    });
    await page.reload();
    await page.waitForTimeout(2000);
  });
});

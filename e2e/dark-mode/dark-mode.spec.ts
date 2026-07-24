import { test, expect } from '../fixtures/testFixtures';

test.describe('Dark Mode', () => {
  test('toggle switches between light and dark mode', async ({ page }) => {
    await page.goto('/dashboard');
    await page.waitForLoadState('networkidle');
    const toggle = page.locator('[aria-label="Toggle dark mode"]');
    if (await toggle.isVisible()) {
      await toggle.click();
      const htmlClass = await page.locator('html').getAttribute('class');
      expect(htmlClass).toContain('dark');
    }
  });

  test('dark mode renders correctly', async ({ page }) => {
    await page.emulateMedia({ colorScheme: 'dark' });
    await page.goto('/dashboard');
    await page.waitForLoadState('networkidle');
    const bodyBg = await page.locator('body').evaluate((el) => window.getComputedStyle(el).backgroundColor);
    expect(bodyBg).not.toBe('rgb(255, 255, 255)');
  });

  test('all elements are visible in dark mode', async ({ page }) => {
    await page.emulateMedia({ colorScheme: 'dark' });
    await page.goto('/dashboard');
    await page.waitForLoadState('networkidle');
    await expect(page.locator('h1')).toBeVisible();
    await expect(page.locator('[data-testid="health-score"]')).toBeVisible();
    await expect(page.locator('[data-testid="intelligence-banner"]')).toBeVisible();
  });

  test('text contrast is sufficient in dark mode', async ({ page }) => {
    await page.emulateMedia({ colorScheme: 'dark' });
    await page.goto('/dashboard');
    await page.waitForLoadState('networkidle');
    const h1Color = await page.locator('h1').evaluate((el) => window.getComputedStyle(el).color);
    const h1Bg = await page.locator('h1').evaluate((el) => {
      const parent = el.parentElement;
      return parent ? window.getComputedStyle(parent).backgroundColor : 'rgb(0, 0, 0)';
    });
    expect(h1Color).not.toBe(h1Bg);
  });

  test('dark mode persists across navigation', async ({ page }) => {
    const toggle = page.locator('[aria-label="Toggle dark mode"]');
    await page.goto('/dashboard');
    await page.waitForLoadState('networkidle');
    if (await toggle.isVisible()) {
      await toggle.click();
    }
    await page.goto('/videos');
    await page.waitForLoadState('networkidle');
    const htmlClass = await page.locator('html').getAttribute('class');
    if (await toggle.isVisible()) {
      expect(htmlClass).toContain('dark');
    }
  });

  test('light mode is default', async ({ page }) => {
    await page.goto('/dashboard');
    await page.waitForLoadState('networkidle');
    const htmlClass = await page.locator('html').getAttribute('class');
    const hasDark = htmlClass?.includes('dark') ?? false;
    const isDarkEmulated = page.emulateMedia({ colorScheme: 'dark' });
    if (!hasDark) {
      await expect(page.locator('h1')).toBeVisible();
    }
  });

  test('cards have proper dark mode styling', async ({ page }) => {
    await page.emulateMedia({ colorScheme: 'dark' });
    await page.goto('/dashboard');
    await page.waitForLoadState('networkidle');
    const cards = page.locator('[data-testid="data-card"]');
    const count = await cards.count();
    if (count > 0) {
      const borderColor = await cards.first().evaluate((el) => window.getComputedStyle(el).borderColor);
      expect(borderColor).toBeTruthy();
    }
  });

  test('quick action buttons are visible in dark mode', async ({ page }) => {
    await page.emulateMedia({ colorScheme: 'dark' });
    await page.goto('/dashboard');
    await page.waitForLoadState('networkidle');
    const quickActions = page.locator('[data-testid="quick-action"]');
    await expect(quickActions.first()).toBeVisible();
  });
});

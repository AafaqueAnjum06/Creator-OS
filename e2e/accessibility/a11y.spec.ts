import { test, expect } from '../fixtures/testFixtures';

test.describe('Accessibility', () => {
  const pages = [
    { name: 'dashboard', url: '/dashboard' },
    { name: 'videos', url: '/videos' },
    { name: 'growth', url: '/growth' },
    { name: 'creator-brain', url: '/creator-brain' },
    { name: 'ideas', url: '/ideas' },
    { name: 'settings', url: '/settings' },
  ];

  for (const { name, url } of pages) {
    test(`${name} page has no critical accessibility violations`, async ({ page }) => {
      await page.goto(url);
      await page.waitForLoadState('networkidle');
      await page.waitForSelector('h1', { timeout: 10000 });

      await page.evaluate(() => {
        const script = document.createElement('script');
        script.src = 'https://cdnjs.cloudflare.com/ajax/libs/axe-core/4.7.0/axe.min.js';
        script.type = 'text/javascript';
        document.head.appendChild(script);
      });

      await page.waitForFunction(() => typeof (window as any).axe !== 'undefined');

      const violations = await page.evaluate(async () => {
        const result = await (window as any).axe.run();
        return result.violations;
      });

      const criticalViolations = violations.filter(
        (v: any) => v.impact === 'critical' || v.impact === 'serious'
      );

      expect(criticalViolations.length).toBe(0);
    });
  }

  test('landmarks are properly defined on dashboard', async ({ page }) => {
    await page.goto('/dashboard');
    await page.waitForLoadState('networkidle');
    await page.waitForSelector('main', { timeout: 5000 });
    const count = await page.locator('main, nav, header').count();
    expect(count).toBeGreaterThan(0);
  });

  test('all images have alt text', async ({ page }) => {
    await page.goto('/dashboard');
    await page.waitForLoadState('networkidle');
    const images = page.locator('img');
    const count = await images.count();
    for (let i = 0; i < count; i++) {
      const alt = await images.nth(i).getAttribute('alt');
      expect(alt).not.toBeNull();
    }
  });

  test('focus is manageable with keyboard', async ({ page }) => {
    await page.goto('/dashboard');
    await page.waitForLoadState('networkidle');
    await page.keyboard.press('Tab');
    const focused = page.locator(':focus');
    await expect(focused).toBeVisible();
  });
});

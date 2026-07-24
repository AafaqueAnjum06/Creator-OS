import { test, expect } from '../fixtures/testFixtures';

test.describe('Logout', () => {
  test('logout button is visible in sidebar', async ({ sidebar }) => {
    await expect(sidebar.logoutButton).toBeVisible();
  });

  test('clears session on logout', async ({ sidebar, page }) => {
    await page.goto('/dashboard');
    await page.waitForLoadState('networkidle');
    await sidebar.clickLogout();
    await page.waitForTimeout(500);
    const store = await page.evaluate(() => localStorage.getItem('creator-os-store'));
    expect(store).toBeNull();
  });
});

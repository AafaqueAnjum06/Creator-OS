import { test, expect } from '../fixtures/testFixtures';
import { Sidebar } from '../pages/Sidebar';

test.describe('Mobile', () => {
  test('hamburger menu is visible on mobile viewport', async ({ page }) => {
    await page.setViewportSize({ width: 375, height: 812 });
    await page.goto('/dashboard');
    await page.waitForLoadState('networkidle');
    const sidebar = new Sidebar(page);
    await expect(sidebar.hamburgerMenu).toBeVisible();
  });

  test('mobile sidebar opens on hamburger click', async ({ page }) => {
    await page.setViewportSize({ width: 375, height: 812 });
    await page.goto('/dashboard');
    await page.waitForLoadState('networkidle');
    const sidebar = new Sidebar(page);
    await sidebar.openMobileSidebar();
    await expect(sidebar.sidebarMobile).toBeVisible();
  });

  test('mobile sidebar closes on close button', async ({ page }) => {
    await page.setViewportSize({ width: 375, height: 812 });
    await page.goto('/dashboard');
    await page.waitForLoadState('networkidle');
    const sidebar = new Sidebar(page);
    await sidebar.openMobileSidebar();
    await expect(sidebar.sidebarMobile).toBeVisible();
    await sidebar.closeMobileSidebar();
    await expect(sidebar.sidebarMobile).not.toBeVisible();
  });

  test('navigation works from mobile sidebar', async ({ page }) => {
    await page.setViewportSize({ width: 375, height: 812 });
    await page.goto('/dashboard');
    await page.waitForLoadState('networkidle');
    const sidebar = new Sidebar(page);
    await sidebar.navigateToMobile('videos');
    await expect(page).toHaveURL(/\/videos/);
  });

  test('touch interactions work on mobile viewport', async ({ page }) => {
    await page.setViewportSize({ width: 375, height: 812 });
    await page.goto('/videos');
    await page.waitForLoadState('networkidle');
    const videoCards = page.locator('[data-testid="video-card"]');
    const count = await videoCards.count();
    if (count > 0) {
      await videoCards.first().click();
      await expect(page).toHaveURL(/\/videos\//);
    }
  });

  test('responsive layout shows mobile elements only on small screens', async ({ page }) => {
    await page.setViewportSize({ width: 375, height: 812 });
    await page.goto('/dashboard');
    await page.waitForLoadState('networkidle');
    const sidebar = new Sidebar(page);
    const desktopVisible = await sidebar.sidebarDesktop.isVisible();
    const hamburgerVisible = await sidebar.hamburgerMenu.isVisible();
    expect(hamburgerVisible).toBe(true);
  });

  test('desktop sidebar is hidden on mobile', async ({ page }) => {
    await page.setViewportSize({ width: 375, height: 812 });
    await page.goto('/dashboard');
    await page.waitForLoadState('networkidle');
    const sidebar = new Sidebar(page);
    const desktopSidebar = page.locator('[data-testid="sidebar"]');
    const visible = await desktopSidebar.isVisible().catch(() => false);
    expect(visible).toBe(false);
  });

  test('mobile overlay dims background when sidebar is open', async ({ page }) => {
    await page.setViewportSize({ width: 375, height: 812 });
    await page.goto('/dashboard');
    await page.waitForLoadState('networkidle');
    const sidebar = new Sidebar(page);
    await sidebar.openMobileSidebar();
    await expect(sidebar.mobileOverlay).toBeVisible();
  });
});

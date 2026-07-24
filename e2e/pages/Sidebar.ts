import { expect, type Locator } from '@playwright/test';
import { BasePage } from './BasePage';

export class Sidebar {
  readonly page: import('@playwright/test').Page;

  readonly sidebarDesktop: Locator;
  readonly sidebarMobile: Locator;
  readonly hamburgerMenu: Locator;
  readonly mobileOverlay: Locator;
  readonly toggleButton: Locator;
  readonly navLinks: Locator;
  readonly logoutButton: Locator;
  readonly userInfo: Locator;
  readonly closeMobileButton: Locator;

  constructor(page: import('@playwright/test').Page) {
    this.page = page;
    this.sidebarDesktop = page.locator('[data-testid="sidebar"]');
    this.sidebarMobile = page.locator('[data-testid="mobile-sidebar"]');
    this.hamburgerMenu = page.locator('[data-testid="hamburger-menu"]');
    this.mobileOverlay = page.locator('.fixed.inset-0.z-40.bg-black\\/50');
    this.toggleButton = page.locator('[aria-label="Toggle sidebar"]');
    this.navLinks = page.locator('[data-testid="sidebar"] a, [data-testid="mobile-sidebar"] a');
    this.logoutButton = page.locator('[data-testid="sidebar"] button').filter({ hasText: 'Logout' });
    this.userInfo = page.locator('[data-testid="sidebar"] .truncate, [data-testid="mobile-sidebar"] .truncate');
    this.closeMobileButton = page.locator('[aria-label="Close menu"]');
  }

  async navigateTo(pageName: string): Promise<void> {
    const link = this.sidebarDesktop.locator(`a[href="/${pageName}"]`);
    await link.click();
  }

  async navigateToMobile(pageName: string): Promise<void> {
    await this.hamburgerMenu.click();
    await this.page.waitForTimeout(300);
    const link = this.sidebarMobile.locator(`a[href="/${pageName}"]`);
    await link.click();
  }

  async toggleDesktopSidebar(): Promise<void> {
    if (await this.toggleButton.isVisible()) {
      await this.toggleButton.click();
    }
  }

  async openMobileSidebar(): Promise<void> {
    if (await this.hamburgerMenu.isVisible()) {
      await this.hamburgerMenu.click();
      await this.page.waitForTimeout(300);
    }
  }

  async closeMobileSidebar(): Promise<void> {
    if (await this.closeMobileButton.isVisible()) {
      await this.closeMobileButton.click();
    } else {
      await this.mobileOverlay.click();
    }
    await this.page.waitForTimeout(300);
  }

  async clickLogout(): Promise<void> {
    await this.logoutButton.click();
    await this.page.locator('button').filter({ hasText: 'Log out' }).click();
  }

  async assertNavLinksVisible(): Promise<void> {
    const count = await this.navLinks.count();
    expect(count).toBeGreaterThan(0);
  }

  async getNavLinkCount(): Promise<number> {
    return this.navLinks.count();
  }

  async assertUserInfoVisible(): Promise<void> {
    await expect(this.userInfo.first()).toBeVisible();
  }

  async isSidebarExpanded(): Promise<boolean> {
    const classAttr = await this.sidebarDesktop.getAttribute('class');
    return classAttr?.includes('w-64') ?? false;
  }
}

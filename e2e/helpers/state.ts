import { Page } from '@playwright/test';

export interface AppState {
  hasCompletedOnboarding: boolean;
  sidebarOpen: boolean;
  currentChannelId: number | null;
  theme: 'light' | 'dark';
}

export const DEFAULT_APP_STATE: AppState = {
  hasCompletedOnboarding: true,
  sidebarOpen: true,
  currentChannelId: 1,
  theme: 'light',
};

export async function setAppState(page: Page, state: Partial<AppState>): Promise<void> {
  const current = await readAppState(page);
  const merged = { ...current, ...state };
  await page.evaluate(
    (s) => {
      localStorage.setItem(
        'creator-os-store',
        JSON.stringify({ state: s, version: 0 })
      );
    },
    merged
  );
}

export async function readAppState(page: Page): Promise<AppState> {
  return page.evaluate(() => {
    try {
      const raw = localStorage.getItem('creator-os-store');
      if (!raw) return null;
      return JSON.parse(raw).state;
    } catch {
      return null;
    }
  });
}

export async function clearState(page: Page): Promise<void> {
  await page.evaluate(() => {
    localStorage.removeItem('creator-os-store');
  });
}

export async function setTheme(page: Page, theme: 'light' | 'dark'): Promise<void> {
  await page.evaluate(
    (t) => {
      if (t === 'dark') {
        document.documentElement.classList.add('dark');
      } else {
        document.documentElement.classList.remove('dark');
      }
    },
    theme
  );
}

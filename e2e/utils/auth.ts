import { Page } from '@playwright/test';
import { getMockToken, getTestModeHeader } from './testMode';

export interface AuthUser {
  id: number;
  email: string;
  name: string;
  picture: string | null;
}

export const mockUsers = {
  authenticatedCreator: {
    id: 1,
    email: 'creator@test.com',
    name: 'Test Creator',
    picture: null,
  },
  adminUser: {
    id: 2,
    email: 'admin@test.com',
    name: 'Admin User',
    picture: null,
  },
  anonymousUser: null,
};

export async function setAuthToken(page: Page, token?: string): Promise<void> {
  const authToken = token || getMockToken();
  await page.evaluate((t) => {
    document.cookie = `access_token=${t}; path=/; max-age=3600`;
  }, authToken);
}

export async function clearAuth(page: Page): Promise<void> {
  await page.context().clearCookies();
}

export async function simulateLogin(page: Page, user: AuthUser = mockUsers.authenticatedCreator): Promise<void> {
  await page.evaluate(
    ({ user }) => {
      localStorage.setItem(
        'creator-os-store',
        JSON.stringify({
          state: {
            hasCompletedOnboarding: true,
            sidebarOpen: true,
            currentChannelId: 1,
          },
          version: 0,
        })
      );
    },
    { user }
  );
}

export async function setTestAuthState(page: Page): Promise<void> {
  await page.context().addCookies([
    {
      name: 'access_token',
      value: getMockToken(),
      domain: 'localhost',
      path: '/',
      httpOnly: false,
      sameSite: 'Lax',
    },
  ]);
}

export function getAuthHeader(token?: string): Record<string, string> {
  return {
    Authorization: `Bearer ${token || getMockToken()}`,
    ...getTestModeHeader(),
  };
}

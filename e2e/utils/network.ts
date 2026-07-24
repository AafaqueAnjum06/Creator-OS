import { Page, Route } from '@playwright/test';

export type HttpStatusCode = 200 | 201 | 204 | 301 | 302 | 400 | 401 | 403 | 404 | 429 | 500 | 502 | 503 | 504;

type RouteHandler = (route: Route) => void;

export function mockApiResponse(
  page: Page,
  urlPattern: RegExp,
  status: HttpStatusCode,
  body: unknown
): RouteHandler {
  return page.route(urlPattern, async (route) => {
    await route.fulfill({
      status,
      contentType: 'application/json',
      body: JSON.stringify(body),
    });
  });
}

export function mockApiDelay(
  page: Page,
  urlPattern: RegExp,
  delayMs: number
): RouteHandler {
  return page.route(urlPattern, async (route) => {
    await new Promise((resolve) => setTimeout(resolve, delayMs));
    await route.continue();
  });
}

export function mockApiNetworkError(
  page: Page,
  urlPattern: RegExp
): RouteHandler {
  return page.route(urlPattern, async (route) => {
    await route.abort('internetdisconnected');
  });
}

export function mockApiTimeout(
  page: Page,
  urlPattern: RegExp
): RouteHandler {
  return page.route(urlPattern, async () => {
    await new Promise(() => {});
  });
}

export function mockApiInvalidJson(
  page: Page,
  urlPattern: RegExp
): RouteHandler {
  return page.route(urlPattern, async (route) => {
    await route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: 'not valid json{{{',
    });
  });
}

export function mockApiOffline(page: Page): void {
  page.route('**/*', async (route) => {
    await route.abort('internetdisconnected');
  });
}

export async function simulateSlowNetwork(page: Page): Promise<void> {
  await page.route('**/*', async (route) => {
    const response = await route.fetch();
    await new Promise((resolve) => setTimeout(resolve, 2000));
    await route.fulfill({ response });
  });
}

export async function clearMocks(page: Page): Promise<void> {
  await page.unrouteAll({ behavior: 'ignoreErrors' });
}

export async function interceptApiCall(
  page: Page,
  urlPattern: RegExp
): Promise<{ url: string; method: string; body: unknown }> {
  return new Promise((resolve) => {
    page.route(urlPattern, async (route) => {
      const request = route.request();
      const body = request.postDataJSON();
      await route.continue();
      resolve({ url: request.url(), method: request.method(), body });
    });
  });
}

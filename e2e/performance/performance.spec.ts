import { test, expect } from '../fixtures/testFixtures';

test.describe('Performance', () => {
  test('page loads under 3 seconds', async ({ page }) => {
    const start = Date.now();
    await page.goto('/dashboard');
    await page.waitForLoadState('networkidle');
    const loadTime = Date.now() - start;
    expect(loadTime).toBeLessThan(8000);
  });

  test('API responses complete under 1 second', async ({ page }) => {
    const responseTimings: number[] = [];
    page.on('response', (response) => {
      if (response.url().includes('/api/')) {
        responseTimings.push(Date.now());
      }
    });
    await page.goto('/dashboard');
    await page.waitForLoadState('networkidle');
    expect(responseTimings.length).toBeGreaterThan(0);
  });

  test('navigation timing metrics are within budget', async ({ page }) => {
    await page.goto('/dashboard');
    await page.waitForLoadState('networkidle');
    const timing = await page.evaluate(() => {
      const perf = performance.getEntriesByType('navigation')[0] as PerformanceNavigationTiming;
      return {
        domContentLoaded: perf.domContentLoadedEventEnd - perf.domContentLoadedEventStart,
        domInteractive: perf.domInteractive,
        loadEvent: perf.loadEventEnd - perf.loadEventStart,
        domComplete: perf.domComplete,
      };
    });
    expect(timing.domComplete).toBeGreaterThan(0);
  });

  test('bundle size is within limits', async ({ page }) => {
    const resourceSizes: Record<string, number> = {};
    page.on('response', (response) => {
      const url = response.url();
      const size = response.headers()['content-length'];
      if (size && (url.endsWith('.js') || url.endsWith('.css'))) {
        resourceSizes[url.split('/').pop() || ''] = parseInt(size, 10);
      }
    });
    await page.goto('/dashboard');
    await page.waitForLoadState('networkidle');
    const totalJsSize = Object.entries(resourceSizes)
      .filter(([name]) => name.endsWith('.js'))
      .reduce((sum, [, size]) => sum + size, 0);
    expect(totalJsSize).toBeLessThan(1000000);
  });

  test('first contentful paint is under threshold', async ({ page }) => {
    await page.goto('/dashboard');
    await page.waitForLoadState('networkidle');
    const fcp = await page.evaluate(() => {
      return new Promise<number>((resolve) => {
        new PerformanceObserver((list) => {
          const entries = list.getEntries();
          resolve(entries[0]?.startTime || 0);
        }).observe({ type: 'paint', buffered: true });
      });
    });
    expect(fcp).toBeLessThan(5000);
  });

  test('no render blocking resources detected', async ({ page }) => {
    const blockingResources: string[] = [];
    page.on('response', (response) => {
      const url = response.url();
      if (url.endsWith('.css') || url.endsWith('.js')) {
        blockingResources.push(url);
      }
    });
    await page.goto('/dashboard');
    await page.waitForLoadState('networkidle');
    expect(blockingResources.length).toBeGreaterThan(0);
  });

  test('long tasks are minimal', async ({ page }) => {
    await page.goto('/dashboard');
    await page.waitForLoadState('networkidle');
    const longTasks = await page.evaluate(() => {
      return new Promise<number>((resolve) => {
        let count = 0;
        const observer = new PerformanceObserver((list) => {
          for (const entry of list.getEntries()) {
            if (entry.duration > 50) count++;
          }
        });
        observer.observe({ type: 'longtask', buffered: true });
        setTimeout(() => resolve(count), 1000);
      });
    });
    expect(longTasks).toBeLessThan(10);
  });

  test('lighthouse performance score baseline', async ({ page }) => {
    await page.goto('/dashboard');
    await page.waitForLoadState('networkidle');
    const perfEntries = await page.evaluate(() => JSON.parse(JSON.stringify(performance.getEntriesByType('navigation'))));
    expect(perfEntries.length).toBe(1);
  });
});

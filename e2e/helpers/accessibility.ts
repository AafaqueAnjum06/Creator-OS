import { Page } from '@playwright/test';

export interface AxeResults {
  violations: Array<{
    id: string;
    impact: string;
    description: string;
    tags: string[];
    nodes: Array<{
      html: string;
      target: string[];
      failureSummary: string;
    }>;
  }>;
  passes: number;
  incomplete: number;
  inapplicable: number;
}

export async function injectAxe(page: Page): Promise<void> {
  await page.addScriptTag({
    content: `
      const script = document.createElement('script');
      script.src = 'https://cdnjs.cloudflare.com/ajax/libs/axe-core/4.12.1/axe.min.js';
      script.onload = () => window.__axeLoaded = true;
      document.head.appendChild(script);
    `,
  });
  await page.waitForFunction(() => (window as unknown as Record<string, unknown>).__axeLoaded === true);
}

export async function runAxe(page: Page, context?: string, options?: Record<string, unknown>): Promise<AxeResults> {
  return page.evaluate(
    ({ context, options }: { context?: string; options?: Record<string, unknown> }) => {
      return (window as unknown as { axe: { run: (context: string, options: Record<string, unknown>) => Promise<AxeResults> } }).axe.run(
        context || document,
        options || { runOnly: ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa'] }
      );
    },
    { context, options }
  );
}

export async function assertNoAccessibilityViolations(results: AxeResults, pageName: string): Promise<void> {
  const criticalSerious = results.violations.filter(
    (v) => v.impact === 'critical' || v.impact === 'serious'
  );

  if (criticalSerious.length > 0) {
    const messages = criticalSerious.map(
      (v) =>
        `  - ${v.id} (${v.impact}): ${v.description} — affected nodes: ${v.nodes.length}`
    );
    throw new Error(
      `${pageName}: Found ${criticalSerious.length} critical/serious accessibility violations:\n${messages.join('\n')}`
    );
  }
}

export async function checkAriaLabels(page: Page): Promise<string[]> {
  return page.evaluate(() => {
    const issues: string[] = [];
    const interactive = document.querySelectorAll(
      'button, a, input, select, textarea, [role="button"], [role="link"]'
    );
    interactive.forEach((el) => {
      const hasLabel =
        el.hasAttribute('aria-label') ||
        el.hasAttribute('aria-labelledby') ||
        (el.textContent && el.textContent.trim().length > 0);
      if (!hasLabel) {
        issues.push(`Missing accessible label on: <${el.tagName.toLowerCase()}>${el.className ? ` class="${el.className}"` : ''}`);
      }
    });
    return issues;
  });
}

export async function checkContrast(page: Page): Promise<string[]> {
  return page.evaluate(() => {
    const issues: string[] = [];
    const textElements = document.querySelectorAll('p, span, h1, h2, h3, h4, h5, h6, a, label, button');
    textElements.forEach((el) => {
      const style = window.getComputedStyle(el);
      const color = style.color;
      const bgColor = style.backgroundColor;
      if (color === 'rgba(0, 0, 0, 0)' || bgColor === 'rgba(0, 0, 0, 0)') {
        return;
      }
      if (color === bgColor) {
        issues.push(`Potential contrast issue: <${el.tagName.toLowerCase()}> with text "${el.textContent?.trim().substring(0, 50)}"`);
      }
    });
    return issues;
  });
}

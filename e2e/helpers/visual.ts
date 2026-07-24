import { Page } from '@playwright/test';
import * as fs from 'fs';
import * as path from 'path';

export async function captureFullPageSnapshot(
  page: Page,
  name: string
): Promise<void> {
  const dir = path.resolve(__dirname, '..', 'reports', 'screenshots');
  if (!fs.existsSync(dir)) {
    fs.mkdirSync(dir, { recursive: true });
  }
  await page.screenshot({
    path: path.join(dir, `${name}.png`),
    fullPage: true,
  });
}

export async function captureElementSnapshot(
  page: Page,
  selector: string,
  name: string
): Promise<void> {
  const dir = path.resolve(__dirname, '..', 'reports', 'screenshots');
  if (!fs.existsSync(dir)) {
    fs.mkdirSync(dir, { recursive: true });
  }
  const element = page.locator(selector);
  await element.screenshot({
    path: path.join(dir, `${name}.png`),
  });
}

export async function captureViewportSnapshot(
  page: Page,
  name: string
): Promise<void> {
  const dir = path.resolve(__dirname, '..', 'reports', 'screenshots');
  if (!fs.existsSync(dir)) {
    fs.mkdirSync(dir, { recursive: true });
  }
  await page.screenshot({
    path: path.join(dir, `${name}.png`),
    fullPage: false,
  });
}

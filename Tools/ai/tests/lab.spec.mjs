import { test, expect } from '@playwright/test';
import { pathToFileURL } from 'node:url';
import { resolve } from 'node:path';

test('the lab draws, and its JSON is valid', async ({ page }) => {
  const errors = [];
  page.on('pageerror', e => errors.push(e.message));
  await page.goto(pathToFileURL(resolve(import.meta.dirname, '../../site/lab/index.html')).href);
  await expect(page.locator('#view canvas')).toBeVisible();
  await expect(page.locator('#json')).toHaveValue(/^\s*\{/);
  JSON.parse(await page.locator('#json').inputValue());
  await page.locator('#bSwing').click();
  await page.waitForTimeout(1000);
  expect(errors).toEqual([]);
});

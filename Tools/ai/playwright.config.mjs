import { defineConfig } from '@playwright/test';
export default defineConfig({
  testDir: 'tests',
  outputDir: '../../Saved/Playwright/results',
  use: { viewport: { width: 1600, height: 900 } },
});

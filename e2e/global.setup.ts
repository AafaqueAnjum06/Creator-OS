import { test as setup } from '@playwright/test';
import * as fs from 'fs';
import * as path from 'path';

setup('global setup', async () => {
  process.env.TEST_MODE = 'true';
  process.env.LLM_CACHE_ENABLED = 'false';
  process.env.LLM_PROVIDER = 'test';
  process.env.LOG_LEVEL = 'debug';

  console.log('==================================');
  console.log('  E2E Test Global Setup');
  console.log('==================================');
  console.log(`  TEST_MODE:        ${process.env.TEST_MODE}`);
  console.log(`  LLM_CACHE_ENABLED: ${process.env.LLM_CACHE_ENABLED}`);
  console.log(`  LLM_PROVIDER:     ${process.env.LLM_PROVIDER}`);
  console.log(`  LOG_LEVEL:        ${process.env.LOG_LEVEL}`);
  console.log(`  BASE_URL:         ${process.env.BASE_URL || 'http://localhost:3000'}`);
  console.log('==================================');

  if (process.env.TEST_MODE !== 'true') {
    throw new Error('TEST_MODE env var could not be set to true');
  }

  const reportsDir = path.resolve(__dirname, 'reports');
  const subDirs = ['html', 'junit', 'json', 'screenshots', 'videos', 'traces'];

  for (const sub of subDirs) {
    const target = path.join(reportsDir, sub);
    if (!fs.existsSync(target)) {
      fs.mkdirSync(target, { recursive: true });
      console.log(`Created reports directory: ${target}`);
    }
  }
});

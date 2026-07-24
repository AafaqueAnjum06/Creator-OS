import { test as setup } from '@playwright/test';
import * as fs from 'fs';
import * as path from 'path';

setup('global teardown', async () => {
  console.log('==================================');
  console.log('  E2E Test Global Teardown');
  console.log('==================================');

  const reportsDir = path.resolve(__dirname, 'reports');
  let totalPassed = 0;
  let totalFailed = 0;
  let totalSkipped = 0;

  const junitPath = path.join(reportsDir, 'junit', 'results.xml');
  if (fs.existsSync(junitPath)) {
    const content = fs.readFileSync(junitPath, 'utf-8');
    const passMatch = content.match(/tests="(\d+)"/);
    const failMatch = content.match(/failures="(\d+)"/);
    const skipMatch = content.match(/skipped="(\d+)"/);
    if (passMatch) totalPassed = parseInt(passMatch[1], 10) - (failMatch ? parseInt(failMatch[1], 10) : 0) - (skipMatch ? parseInt(skipMatch[1], 10) : 0);
    if (failMatch) totalFailed = parseInt(failMatch[1], 10);
    if (skipMatch) totalSkipped = parseInt(skipMatch[1], 10);
  }

  console.log(`  Test Results Summary:`);
  console.log(`  Passed:  ${totalPassed}`);
  console.log(`  Failed:  ${totalFailed}`);
  console.log(`  Skipped: ${totalSkipped}`);
  console.log('==================================');

  const tempDirs = [
    path.resolve(__dirname, '..', '.temp'),
    path.resolve(__dirname, '..', 'tmp'),
  ];

  for (const dir of tempDirs) {
    if (fs.existsSync(dir)) {
      fs.rmSync(dir, { recursive: true, force: true });
      console.log(`Cleaned temp directory: ${dir}`);
    }
  }

  const testSessionState = path.resolve(__dirname, '.auth', 'test-session.json');
  if (fs.existsSync(testSessionState)) {
    fs.unlinkSync(testSessionState);
    console.log(`Cleaned test session state: ${testSessionState}`);
  }
});

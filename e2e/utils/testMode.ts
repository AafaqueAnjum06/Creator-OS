export function isTestMode(): boolean {
  return process.env.TEST_MODE === 'true';
}

export function getTestModeHeader(): Record<string, string> {
  if (!isTestMode()) return {};
  return { 'X-Test-Mode': 'true', 'X-Deterministic-Responses': 'true' };
}

export function getMockToken(): string {
  return 'test-mock-jwt-token-for-deterministic-testing';
}

export function getMockUserId(): number {
  return 999999;
}

export function getMockChannelId(): number {
  return 888888;
}

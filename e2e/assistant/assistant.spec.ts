import { test, expect } from '../fixtures/testFixtures';
import { AssistantPanel } from '../pages/AssistantPanel';
import { mockApiResponse } from '../utils/network';

test.describe('AI Assistant', () => {
  test('open button is visible on page', async ({ page }) => {
    await page.goto('/dashboard');
    await page.waitForLoadState('networkidle');
    const assistantPanel = new AssistantPanel(page);
    await expect(assistantPanel.openButton).toBeVisible();
  });

  test('panel opens and shows chat interface', async ({ assistantPanel }) => {
    await assistantPanel.open();
    await assistantPanel.assertChatVisible();
  });

  test('panel can be closed', async ({ assistantPanel }) => {
    await assistantPanel.open();
    await assistantPanel.assertChatVisible();
    await assistantPanel.close();
    await assistantPanel.assertChatHidden();
  });

  test('send message works and receives response', async ({ assistantPanel }) => {
    await assistantPanel.open();
    await assistantPanel.assertInputVisible();
    await assistantPanel.sendMessage('What should I upload today?');
    await assistantPanel.waitForResponse();
    const count = await assistantPanel.getMessageCount();
    expect(count).toBeGreaterThanOrEqual(1);
  });

  test('chat messages are visible in the panel', async ({ assistantPanel }) => {
    await assistantPanel.open();
    await assistantPanel.sendMessage('Analyze my growth');
    await assistantPanel.waitForResponse();
    await expect(assistantPanel.chatMessages.first()).toBeVisible();
  });

  test('loading state shows while AI responds', async ({ assistantPanel, page }) => {
    await assistantPanel.open();
    await assistantPanel.sendMessage('Test loading state');
    await expect(assistantPanel.chatLoading).toBeVisible();
    await assistantPanel.waitForResponse();
    await expect(assistantPanel.chatLoading).not.toBeVisible();
  });

  test('heading is visible when panel opens', async ({ assistantPanel }) => {
    await assistantPanel.open();
    await expect(assistantPanel.heading).toBeVisible();
  });

  test('send button is disabled when input is empty', async ({ assistantPanel }) => {
    await assistantPanel.open();
    const input = assistantPanel.chatInput;
    const sendButton = assistantPanel.chatSendButton;
    await expect(input).toBeVisible();
    const isEmpty = await input.evaluate(el => (el as HTMLInputElement).value === '');
    if (isEmpty) {
      await expect(sendButton).toBeDisabled();
    }
  });
});

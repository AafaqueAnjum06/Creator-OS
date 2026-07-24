import { expect, type Locator } from '@playwright/test';

export class AssistantPanel {
  readonly page: import('@playwright/test').Page;

  readonly openButton: Locator;
  readonly chatPanel: Locator;
  readonly chatMessages: Locator;
  readonly chatInput: Locator;
  readonly chatSendButton: Locator;
  readonly chatLoading: Locator;
  readonly closeButton: Locator;
  readonly heading: Locator;

  constructor(page: import('@playwright/test').Page) {
    this.page = page;
    this.openButton = page.locator('[aria-label="Open AI Assistant"]');
    this.chatPanel = page.locator('[data-testid="chat-panel"]');
    this.chatMessages = page.locator('[data-testid="chat-message"]');
    this.chatInput = page.locator('[data-testid="chat-input"]');
    this.chatSendButton = page.locator('[data-testid="chat-send"]');
    this.chatLoading = page.locator('[data-testid="chat-loading"]');
    this.closeButton = page.locator('[aria-label="Close chat"]');
    this.heading = page.getByText('Creator Assistant');
  }

  async open(): Promise<void> {
    if (await this.openButton.isVisible()) {
      await this.openButton.click();
      await this.page.waitForTimeout(300);
    }
  }

  async close(): Promise<void> {
    if (await this.closeButton.isVisible()) {
      await this.closeButton.click();
      await this.page.waitForTimeout(200);
    }
  }

  async sendMessage(message: string): Promise<void> {
    await this.chatInput.fill(message);
    await this.chatSendButton.click();
  }

  async getMessageCount(): Promise<number> {
    return this.chatMessages.count();
  }

  async getLastMessageText(): Promise<string> {
    return this.chatMessages.last().textContent() ?? '';
  }

  async assertChatVisible(): Promise<void> {
    await expect(this.chatPanel).toBeVisible();
    await expect(this.heading).toBeVisible();
  }

  async assertChatHidden(): Promise<void> {
    await expect(this.chatPanel).not.toBeVisible();
  }

  async assertInputVisible(): Promise<void> {
    await expect(this.chatInput).toBeVisible();
  }

  async waitForResponse(): Promise<void> {
    await this.page.waitForTimeout(1200);
  }

  async isOpen(): Promise<boolean> {
    return this.chatPanel.isVisible().catch(() => false);
  }
}

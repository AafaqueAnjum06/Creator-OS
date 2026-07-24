import { test as base, expect, type Page } from '@playwright/test';
import { DashboardPage } from '../pages/DashboardPage';
import { VideosPage } from '../pages/VideosPage';
import { GrowthPage } from '../pages/GrowthPage';
import { CreatorBrainPage } from '../pages/CreatorBrainPage';
import { IdeasPage } from '../pages/IdeasPage';
import { SettingsPage } from '../pages/SettingsPage';
import { Sidebar } from '../pages/Sidebar';
import { AssistantPanel } from '../pages/AssistantPanel';
import { OnboardingPage } from '../pages/OnboardingPage';
import { SyncPanel } from '../pages/SyncPanel';
import { setTestAuthState, clearAuth } from '../utils/auth';
import { getMockUserId } from '../utils/testMode';

type AppFixtures = {
  dashboardPage: DashboardPage;
  videosPage: VideosPage;
  growthPage: GrowthPage;
  creatorBrainPage: CreatorBrainPage;
  ideasPage: IdeasPage;
  settingsPage: SettingsPage;
  sidebar: Sidebar;
  assistantPanel: AssistantPanel;
  onboardingPage: OnboardingPage;
  syncPanel: SyncPanel;
};

const MOCK_AUTH_ME_RESPONSE = {
  success: true,
  data: {
    id: getMockUserId(),
    email: 'creator@test.com',
    name: 'Test Creator',
    picture: null,
  },
};

const MOCK_LOCAL_STORAGE = JSON.stringify({
  state: {
    hasCompletedOnboarding: true,
    sidebarOpen: true,
    currentChannelId: 1,
  },
  version: 0,
});

const MOCK_SCORES_RESPONSE = {
  success: true,
  data: {
    score: 78,
    consistency_score: 72,
    topic_score: 85,
    growth_score: 65,
    engagement_score: 80,
    performance_score: 75,
    content_intelligence_score: 70,
    category: 'Growing',
    created_at: new Date().toISOString(),
    improvement_suggestions: ['Increase upload frequency', 'Optimize video titles'],
  },
};

const MOCK_OVERVIEW_RESPONSE = {
  success: true,
  data: {
    channel: {
      id: 1,
      title: 'Test Channel',
      subscribers: 15000,
      videos: 120,
      views: 500000,
      last_intelligence_updated_at: new Date().toISOString(),
    },
    totals: { views: 500000, likes: 25000, comments: 5000 },
    top_video: { title: 'Best Video Ever', views: 50000 },
  },
};

const MOCK_INSIGHTS_RESPONSE = {
  success: true,
  data: {
    insights: [
      {
        id: 1,
        title: 'Increase Upload Frequency',
        description: 'Posting 3+ times per week can boost engagement by 40%',
        confidence: 0.85,
        priority: 'high',
        source: 'verified',
        created_at: new Date().toISOString(),
      },
      {
        id: 2,
        title: 'Optimize Video Thumbnails',
        description: 'Custom thumbnails increase click-through rate by 30%',
        confidence: 0.78,
        priority: 'medium',
        source: 'estimated',
        created_at: new Date().toISOString(),
      },
    ],
  },
};

const MOCK_VIDEOS_RESPONSE = {
  success: true,
  data: {
    items: [
      {
        id: 1,
        youtube_video_id: 'vid_1',
        title: 'Test Video 1',
        published_at: new Date(Date.now() - 86400000).toISOString(),
        views: 50000,
        likes: 2500,
        comments: 500,
        thumbnail_url: null,
      },
      {
        id: 2,
        youtube_video_id: 'vid_2',
        title: 'Test Video 2',
        published_at: new Date(Date.now() - 172800000).toISOString(),
        views: 35000,
        likes: 1800,
        comments: 300,
        thumbnail_url: null,
      },
    ],
    page: 1,
    page_size: 50,
    total: 2,
  },
};

const MOCK_CHANNELS_RESPONSE = {
  success: true,
  data: [
    {
      id: 1,
      title: 'Test Channel',
      youtube_channel_id: 'UC_test',
      thumbnail_url: null,
      subscribers: 15000,
      videos: 120,
      views: 500000,
      last_intelligence_updated_at: new Date().toISOString(),
    },
  ],
};

const MOCK_GROWTH_RESPONSE = {
  success: true,
  data: {
    items: [
      { title: 'Video 1', view_growth: 150, like_growth: 20, comment_growth: 5 },
      { title: 'Video 2', view_growth: -30, like_growth: 10, comment_growth: 2 },
    ],
    total: 2,
    page: 1,
    page_size: 20,
  },
};

const MOCK_GROWTH_ANALYTICS_RESPONSE = {
  success: true,
  data: {
    current_period: { views: 50000, likes: 2500, comments: 500 },
    previous_period: { views: 42000, likes: 2100, comments: 450 },
    views_growth: 19.0,
    likes_growth: 19.0,
    comments_growth: 11.1,
    trend_direction: 'up',
    has_comparison: true,
  },
};

const MOCK_RECOMMENDATIONS_RESPONSE = {
  success: true,
  data: {
    recommendations: [
      {
        id: 1,
        content: 'Try creating a video series on trending topics in your niche',
        confidence: 0.82,
        recommendation_type: 'content',
        created_at: new Date().toISOString(),
      },
      {
        id: 2,
        content: 'Engage with your audience through community posts',
        confidence: 0.75,
        recommendation_type: 'engagement',
        created_at: new Date().toISOString(),
      },
    ],
  },
};

async function setupAuthenticatedSession(page: Page) {
  await setTestAuthState(page);
  await page.addInitScript((storage: string) => {
    localStorage.setItem('creator-os-store', storage);
  }, MOCK_LOCAL_STORAGE);
  await page.route(/\/api\/v1\/auth\/me/, async (route) => {
    await route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify(MOCK_AUTH_ME_RESPONSE),
    });
  });
  await page.route(/\/api\/v1\/creator-scores\/me/, async (route) => {
    await route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify(MOCK_SCORES_RESPONSE),
    });
  });
  await page.route(/\/api\/v1\/dashboard\/overview/, async (route) => {
    await route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify(MOCK_OVERVIEW_RESPONSE),
    });
  });
  await page.route(/\/api\/v1\/creator-brain\/insights/, async (route) => {
    await route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify(MOCK_INSIGHTS_RESPONSE),
    });
  });
  await page.route(/\/api\/v1\/creator-brain\/recommendations/, async (route) => {
    await route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify(MOCK_RECOMMENDATIONS_RESPONSE),
    });
  });
  await page.route(/\/api\/v1\/creator-brain\/recommendations\/feedback/, async (route) => {
    await route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify({ success: true }),
    });
  });
  await page.route(/\/api\/v1\/dashboard\/growth(\?|$)/, async (route) => {
    await route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify(MOCK_GROWTH_RESPONSE),
    });
  });
  await page.route(/\/api\/v1\/dashboard\/growth\/analytics/, async (route) => {
    await route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify(MOCK_GROWTH_ANALYTICS_RESPONSE),
    });
  });
  await page.route(/\/api\/v1\/dashboard\/videos/, async (route) => {
    await route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify(MOCK_VIDEOS_RESPONSE),
    });
  });
  await page.route(/\/api\/v1\/channels\/me/, async (route) => {
    await route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify(MOCK_CHANNELS_RESPONSE),
    });
  });
  await page.route(/\/api\/v1\/channels\/\d+\/sync-history/, async (route) => {
    await route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify({ success: true, data: [] }),
    });
  });
}

export const test = base.extend<AppFixtures>({
  page: async ({ page }, use) => {
    await setupAuthenticatedSession(page);
    await use(page);
  },
  dashboardPage: async ({ page }, use) => {
    await use(new DashboardPage(page));
  },
  videosPage: async ({ page }, use) => {
    await use(new VideosPage(page));
  },
  growthPage: async ({ page }, use) => {
    await use(new GrowthPage(page));
  },
  creatorBrainPage: async ({ page }, use) => {
    await use(new CreatorBrainPage(page));
  },
  ideasPage: async ({ page }, use) => {
    await use(new IdeasPage(page));
  },
  settingsPage: async ({ page }, use) => {
    await use(new SettingsPage(page));
  },
  sidebar: async ({ page }, use) => {
    await page.goto('/dashboard', { waitUntil: 'commit' });
    await use(new Sidebar(page));
  },
  assistantPanel: async ({ page }, use) => {
    if (page.url() === 'about:blank') {
      await page.goto('/dashboard', { waitUntil: 'networkidle' });
    }
    await use(new AssistantPanel(page));
  },
  onboardingPage: async ({ page }, use) => {
    await use(new OnboardingPage(page));
  },
  syncPanel: async ({ page }, use) => {
    await use(new SyncPanel(page));
  },
});

export const unauthenticatedTest = base.extend<AppFixtures>({
  page: async ({ page }, use) => {
    await clearAuth(page);
    await use(page);
  },
  dashboardPage: async ({ page }, use) => {
    await use(new DashboardPage(page));
  },
  videosPage: async ({ page }, use) => {
    await use(new VideosPage(page));
  },
  growthPage: async ({ page }, use) => {
    await use(new GrowthPage(page));
  },
  creatorBrainPage: async ({ page }, use) => {
    await use(new CreatorBrainPage(page));
  },
  ideasPage: async ({ page }, use) => {
    await use(new IdeasPage(page));
  },
  settingsPage: async ({ page }, use) => {
    await use(new SettingsPage(page));
  },
  sidebar: async ({ page }, use) => {
    await page.goto('/dashboard', { waitUntil: 'commit' });
    await use(new Sidebar(page));
  },
  assistantPanel: async ({ page }, use) => {
    if (page.url() === 'about:blank') {
      await page.goto('/dashboard', { waitUntil: 'networkidle' });
    }
    await use(new AssistantPanel(page));
  },
  onboardingPage: async ({ page }, use) => {
    await use(new OnboardingPage(page));
  },
  syncPanel: async ({ page }, use) => {
    await use(new SyncPanel(page));
  },
});

export { expect } from '@playwright/test';

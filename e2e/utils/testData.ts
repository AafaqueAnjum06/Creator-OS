export interface TestVideo {
  id: number;
  youtube_video_id: string;
  title: string;
  published_at: string;
  views: number;
  likes: number;
  comments: number;
  thumbnail_url: string | null;
}

export interface TestInsight {
  id: number;
  type: string;
  title: string;
  description: string;
  priority: string;
  confidence: number;
  source: string;
  metadata_json: Record<string, unknown>;
  created_at: string;
}

export interface TestRecommendation {
  id: number;
  recommendation_type: string;
  content: string;
  confidence: number;
  created_at: string;
}

export interface TestScore {
  score: number;
  consistency_score: number;
  topic_score: number;
  growth_score: number;
  engagement_score: number;
  performance_score: number;
  content_intelligence_score: number;
  category: string;
  created_at: string | null;
  improvement_suggestions: string[];
}

export interface TestChannel {
  id: number;
  title: string;
  youtube_channel_id: string;
  thumbnail_url: string | null;
  subscribers: number;
  videos: number;
  views: number;
  last_intelligence_updated_at: string | null;
}

export interface TestGrowthData {
  views_growth: number;
  likes_growth: number;
  comments_growth: number;
  trend_direction: string;
  has_comparison: boolean;
}

export const mockOverview = {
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

export const mockEmptyOverview = {
  success: true,
  data: { message: 'No YouTube channel connected' },
};

export const mockScores: TestScore = {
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
};

export function createMockVideos(count: number): TestVideo[] {
  return Array.from({ length: count }, (_, i) => ({
    id: i + 1,
    youtube_video_id: `video_${i + 1}`,
    title: `Test Video ${i + 1}`,
    published_at: new Date(Date.now() - i * 86400000).toISOString(),
    views: Math.floor(Math.random() * 100000),
    likes: Math.floor(Math.random() * 5000),
    comments: Math.floor(Math.random() * 500),
    thumbnail_url: null,
  }));
}

export function createMockInsights(count: number): TestInsight[] {
  return Array.from({ length: count }, (_, i) => ({
    id: i + 1,
    type: 'growth',
    title: `Insight ${i + 1}: Content Performance Analysis`,
    description: `This is a detailed insight about your content performance. Suggestion ${i + 1} for improvement.`,
    priority: i === 0 ? 'high' : 'medium',
    confidence: 0.75 + Math.random() * 0.2,
    source: i % 2 === 0 ? 'youtube_analytics' : 'content_pattern',
    metadata_json: {},
    created_at: new Date().toISOString(),
  }));
}

export function createMockRecommendations(count: number): TestRecommendation[] {
  const types = ['content_idea', 'upload_strategy', 'engagement_tip', 'seo_optimization', 'trending_topic'];
  return Array.from({ length: count }, (_, i) => ({
    id: i + 1,
    recommendation_type: types[i % types.length],
    content: `Recommendation ${i + 1}: This is a strategic recommendation for your channel growth and content optimization.`,
    confidence: 0.7 + Math.random() * 0.25,
    created_at: new Date().toISOString(),
  }));
}

export function createMockGrowthAnalytics(): TestGrowthData {
  return {
    views_growth: 15.5,
    likes_growth: 10.2,
    comments_growth: 8.7,
    trend_direction: 'up',
    has_comparison: true,
  };
}

export const mockJobStatusRunning = {
  success: true,
  data: {
    id: 1,
    job_type: 'sync',
    status: 'running',
    progress: 45,
    error: null,
    created_at: new Date().toISOString(),
    completed_at: null,
    stages: [
      { stage: 'fetch_videos', status: 'completed', progress_pct: 100, items_processed: 10, items_total: 10, error: null, started_at: null, completed_at: null },
      { stage: 'fetch_analytics', status: 'running', progress_pct: 60, items_processed: 6, items_total: 10, error: null, started_at: null, completed_at: null },
      { stage: 'generate_insights', status: 'pending', progress_pct: 0, items_processed: 0, items_total: 0, error: null, started_at: null, completed_at: null },
    ],
    stage_summary: { total: 3, completed: 1, running: 1, failed: 0, pending: 1 },
  },
};

export const mockJobStatusCompleted = {
  success: true,
  data: {
    id: 1,
    job_type: 'sync',
    status: 'completed',
    progress: 100,
    error: null,
    created_at: new Date().toISOString(),
    completed_at: new Date().toISOString(),
    stages: [
      { stage: 'fetch_videos', status: 'completed', progress_pct: 100, items_processed: 10, items_total: 10, error: null, started_at: null, completed_at: null },
      { stage: 'fetch_analytics', status: 'completed', progress_pct: 100, items_processed: 10, items_total: 10, error: null, started_at: null, completed_at: null },
      { stage: 'generate_insights', status: 'completed', progress_pct: 100, items_processed: 5, items_total: 5, error: null, started_at: null, completed_at: null },
    ],
    stage_summary: { total: 3, completed: 3, running: 0, failed: 0, pending: 0 },
  },
};

export const mockSyncHistory = [
  {
    id: 1,
    sync_type: 'full',
    status: 'completed',
    started_at: new Date(Date.now() - 86400000).toISOString(),
    completed_at: new Date(Date.now() - 86400000 + 300000).toISOString(),
    duration_seconds: 300,
    videos_created: 5,
    videos_updated: 10,
    analytics_updated: true,
    snapshots_created: 1,
    recommendations_generated: 3,
    insights_generated: 5,
    error_message: null,
    smart_sync_report: null,
  },
  {
    id: 2,
    sync_type: 'full',
    status: 'completed',
    started_at: new Date(Date.now() - 172800000).toISOString(),
    completed_at: new Date(Date.now() - 172800000 + 240000).toISOString(),
    duration_seconds: 240,
    videos_created: 2,
    videos_updated: 8,
    analytics_updated: true,
    snapshots_created: 1,
    recommendations_generated: 2,
    insights_generated: 4,
    error_message: null,
    smart_sync_report: null,
  },
];

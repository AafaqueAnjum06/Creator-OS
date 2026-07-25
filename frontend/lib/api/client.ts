import { API_BASE_URL } from './config';
import { getAccessToken } from './token';
import type {
  SuccessResponse,
  PaginatedData,
  OverviewData,
  CreatorProfileData,
  CreatorScoreData,
  AIInsightData,
  RecommendationData,
  GrowthItem,
  GrowthAnalyticsData,
  VideoItem,
  TopVideoItem,
  AnalyticsTimeSeriesData,
  AuditLogListData,
  JobStatusData,
  ConnectChannelData,
  SyncHistoryData,
  ChannelListItem,
  AnalysisRunItem,
  DataHealthData,
  FeatureFlagData,
  RecommendationFeedbackData,
  UserData,
  ExecutiveOverviewData,
  IntelligenceV2Event,
  IntelligenceV2Risk,
  IntelligenceV2Executive,
} from './endpoints';

export class APIError extends Error {
  constructor(
    message: string,
    public status: number,
    public data?: unknown
  ) {
    super(message);
    this.name = 'APIError';
  }
}

interface RequestOptions extends RequestInit {
  params?: Record<string, string | number | boolean>;
}

async function request<T>(
  endpoint: string,
  options: RequestOptions = {}
): Promise<T> {
  const { params, ...fetchOptions } = options;

  let url = `${API_BASE_URL}${endpoint}`;
  if (params) {
    const searchParams = new URLSearchParams();
    Object.entries(params).forEach(([key, value]) => {
      searchParams.append(key, String(value));
    });
    url += `?${searchParams.toString()}`;
  }

  const headers = new Headers(fetchOptions.headers || {});
  if (!(fetchOptions.body instanceof FormData)) {
    headers.set('Content-Type', 'application/json');
  }
  const token = getAccessToken();
  if (token) {
    headers.set('Authorization', `Bearer ${token}`);
  }

  try {
    const response = await fetch(url, {
      ...fetchOptions,
      headers,
      credentials: 'include',
    });

    const data = await response.json();

    if (!response.ok) {
      throw new APIError(
        data?.error?.message || data?.detail || `HTTP ${response.status}`,
        response.status,
        data
      );
    }

    return data;
  } catch (error) {
    if (error instanceof APIError) {
      throw error;
    }
    throw new APIError(
      error instanceof Error ? error.message : 'Unknown error',
      0
    );
  }
}

export const apiClient = {
  auth: {
    me: () =>
      request<SuccessResponse<UserData>>('/auth/me'),
    logout: () =>
      request('/auth/logout'),
  },

  dashboard: {
    getExecutiveOverview: (params?: { channel_id?: number }) =>
      request<SuccessResponse<ExecutiveOverviewData>>('/dashboard/executive-overview', { params }),
    getForecast: (params?: { days?: number; channel_id?: number }) =>
      request<SuccessResponse<Record<string, unknown>>>('/dashboard/forecast', { params }),
    getForecastVelocity: (params?: { days?: number; channel_id?: number }) =>
      request<SuccessResponse<Record<string, unknown>>>('/dashboard/forecast/velocity', { params }),
    getForecastScenarios: (params?: { scenario_type?: string }) =>
      request<SuccessResponse<Record<string, unknown>>>('/dashboard/forecast/scenarios', { params }),
    getForecastTimeline: (params?: { days?: number; channel_id?: number }) =>
      request<SuccessResponse<Record<string, unknown>[]>>('/dashboard/forecast/timeline', { params }),
    getForecastDecisionScores: (params?: { channel_id?: number }) =>
      request<SuccessResponse<Record<string, unknown>[]>>('/dashboard/forecast/decision-scores', { params }),
    getForecastTopicTrends: (params?: { channel_id?: number }) =>
      request<SuccessResponse<Record<string, unknown>[]>>('/dashboard/forecast/topic-trends', { params }),
    getOverview: (params?: { channel_id?: number }) =>
      request<SuccessResponse<OverviewData>>('/dashboard/overview', { params }),
    getVideos: (params?: { page?: number; page_size?: number; search?: string; channel_id?: number }) =>
      request<SuccessResponse<PaginatedData<VideoItem>>>('/dashboard/videos', { params }),
    getGrowth: (params?: { page?: number; page_size?: number; channel_id?: number }) =>
      request<SuccessResponse<PaginatedData<GrowthItem>>>('/dashboard/growth', { params }),
    getGrowthAnalytics: (params?: { days?: number; channel_id?: number }) =>
      request<SuccessResponse<GrowthAnalyticsData>>('/dashboard/growth/analytics', { params }),
    getTopVideos: (params?: { channel_id?: number }) =>
      request<SuccessResponse<TopVideoItem[]>>('/dashboard/top-videos', { params }),
    getDailyAnalytics: (params?: { days?: number; channel_id?: number }) =>
      request<SuccessResponse<AnalyticsTimeSeriesData>>('/dashboard/analytics/daily', { params }),
    getWeeklyAnalytics: (params?: { weeks?: number; channel_id?: number }) =>
      request<SuccessResponse<AnalyticsTimeSeriesData>>('/dashboard/analytics/weekly', { params }),
  },

  creatorBrain: {
    getProfile: (params?: { channel_id?: number }) =>
      request<SuccessResponse<CreatorProfileData>>('/creator-brain/profile', { params }),
    getInsights: (params?: { channel_id?: number }) =>
      request<SuccessResponse<{ insights: AIInsightData[] }>>('/creator-brain/insights', { params }),
    getRecommendations: (params?: { channel_id?: number }) =>
      request<SuccessResponse<{ recommendations: RecommendationData[] }>>('/creator-brain/recommendations', { params }),
    getHistory: (params?: { channel_id?: number }) =>
      request<SuccessResponse<AnalysisRunItem[]>>('/creator-brain/history', { params }),
    analyze: () =>
      request<SuccessResponse<{ job_id: number; status: string; message: string }>>('/creator-brain/analyze', { method: 'POST' }),
  },

  creatorScores: {
    getMe: () =>
      request<SuccessResponse<CreatorScoreData>>('/creator-scores/me'),
    recalculate: () =>
      request<SuccessResponse<CreatorScoreData>>('/creator-scores/recalculate', { method: 'POST' }),
  },

  youtube: {
    connect: () =>
      request<SuccessResponse<ConnectChannelData>>('/youtube/connect'),
    disconnect: () =>
      request<SuccessResponse<{ disconnected: boolean; channels_disconnected: number }>>('/youtube/disconnect', { method: 'POST' }),
    syncVideos: () =>
      request<SuccessResponse<{ videos_created: number }>>('/youtube/sync-videos'),
    syncAnalytics: () =>
      request<SuccessResponse<{ videos_synced: number }>>('/youtube/sync-analytics'),
    syncFull: () =>
      request<SuccessResponse<{ job_id: number; status: string }>>('/youtube/sync-full', { method: 'POST' }),
  },

  channels: {
    getMyChannels: () =>
      request<SuccessResponse<ChannelListItem[]>>('/channels/me'),
    fullSync: (channelId: number) =>
      request<SuccessResponse<{ job_id: number; status: string }>>(`/channels/${channelId}/full-sync`, { method: 'POST' }),
    getSyncHistory: (channelId: number, params?: { limit?: number }) =>
      request<SuccessResponse<SyncHistoryData[]>>(`/channels/${channelId}/sync-history`, { params }),
  },

  jobs: {
    getStatus: (jobId: number) =>
      request<SuccessResponse<JobStatusData>>(`/jobs/${jobId}`),
  },

  auditLogs: {
    get: (params?: { limit?: number; offset?: number }) =>
      request<SuccessResponse<AuditLogListData>>('/audit-logs', { params }),
  },

  admin: {
    getDataHealth: () =>
      request<SuccessResponse<DataHealthData>>('/admin/data-health'),
  },

  featureFlags: {
    getAll: () =>
      request<SuccessResponse<FeatureFlagData[]>>('/feature-flags'),
    getUserFlags: () =>
      request<SuccessResponse<FeatureFlagData[]>>('/feature-flags/user'),
    check: (flagName: string) =>
      request<SuccessResponse<{ flag: string; enabled: boolean }>>(`/feature-flags/check/${flagName}`),
  },

  intelligenceV2: {
    getExecutive: (params?: { channel_id?: number }) =>
      request<IntelligenceV2Executive>('/api/v1/intelligence-v2/executive/' + (params?.channel_id ?? ''), {}),
    runPipeline: (params?: { channel_id?: number }) =>
      request<Record<string, unknown>>('/api/v1/intelligence-v2/pipeline/run/' + (params?.channel_id ?? ''), { method: 'POST' }),
    validate: (params?: { channel_id?: number }) =>
      request<Record<string, unknown>>('/api/v1/intelligence-v2/validate/' + (params?.channel_id ?? ''), {}),
    getOpportunities: (params?: { channel_id?: number }) =>
      request<IntelligenceV2Event[]>('/api/v1/intelligence-v2/opportunities/' + (params?.channel_id ?? ''), {}),
    getRisks: (params?: { channel_id?: number }) =>
      request<IntelligenceV2Risk[]>('/api/v1/intelligence-v2/risks/' + (params?.channel_id ?? ''), {}),
    getBriefing: (params?: { channel_id?: number }) =>
      request<Record<string, unknown>>('/api/v1/intelligence-v2/briefing/' + (params?.channel_id ?? ''), {}),
  },

  recommendations: {
    submitFeedback: (recommendationId: number, data: { feedback_type: string; related_video_id?: string; result_metrics?: Record<string, unknown> }) =>
      request<SuccessResponse<RecommendationFeedbackData>>(`/recommendations/${recommendationId}/feedback`, { method: 'POST', body: JSON.stringify(data) }),
    getFeedbackMap: () =>
      request<SuccessResponse<{ feedback_map: Record<string, string> }>>('/recommendations/feedback'),
  },
};
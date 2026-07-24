import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { useCallback, useEffect, useRef, useState } from 'react';

import { apiClient } from '../api/client';
import type {
  SuccessResponse,
  PaginatedData,
  OverviewData,
  CreatorScoreData,
  CreatorProfileData,
  AIInsightData,
  RecommendationData,
  GrowthItem,
  GrowthAnalyticsData,
  VideoItem,
  TopVideoItem,
  AnalyticsTimeSeriesData,
  AuditLogListData,
  JobStatusData,
  SyncHistoryData,
  ChannelListItem,
  AnalysisRunItem,
  DataHealthData,
  ExecutiveOverviewData,
  IntelligenceV2Event,
  IntelligenceV2Risk,
  IntelligenceV2Executive,
} from '../api/endpoints';
import { useAppStore } from '../store/useAppStore';

export const queryKeys = {
  channels: {
    my: ['channels', 'my'] as const,
  },
  dashboard: {
    executiveOverview: (channelId?: number | null) => ['dashboard', 'executive', channelId] as const,
    forecast: (channelId?: number | null, params?: Record<string, unknown>) => ['dashboard', 'forecast', channelId, params] as const,
    forecastVelocity: (channelId?: number | null, params?: Record<string, unknown>) => ['dashboard', 'forecast', 'velocity', channelId, params] as const,
    forecastScenarios: (params?: Record<string, unknown>) => ['dashboard', 'forecast', 'scenarios', params] as const,
    forecastTimeline: (channelId?: number | null, params?: Record<string, unknown>) => ['dashboard', 'forecast', 'timeline', channelId, params] as const,
    forecastDecisionScores: (channelId?: number | null) => ['dashboard', 'forecast', 'decision-scores', channelId] as const,
    forecastTopicTrends: (channelId?: number | null) => ['dashboard', 'forecast', 'topic-trends', channelId] as const,
    overview: (channelId?: number | null) => ['dashboard', 'overview', channelId] as const,
    videos: (channelId?: number | null, params?: Record<string, unknown>) => ['dashboard', 'videos', channelId, params] as const,
    growth: (channelId?: number | null, params?: Record<string, unknown>) => ['dashboard', 'growth', channelId, params] as const,
    growthAnalytics: (channelId?: number | null, params?: Record<string, unknown>) => ['dashboard', 'growth-analytics', channelId, params] as const,
    topVideos: (channelId?: number | null) => ['dashboard', 'top-videos', channelId] as const,
    dailyAnalytics: (channelId?: number | null, params?: Record<string, unknown>) => ['dashboard', 'daily-analytics', channelId, params] as const,
    weeklyAnalytics: (channelId?: number | null, params?: Record<string, unknown>) => ['dashboard', 'weekly-analytics', channelId, params] as const,
  },
  creatorBrain: {
    profile: (channelId?: number | null) => ['creator-brain', 'profile', channelId] as const,
    insights: (channelId?: number | null) => ['creator-brain', 'insights', channelId] as const,
    recommendations: (channelId?: number | null) => ['creator-brain', 'recommendations', channelId] as const,
    history: (channelId?: number | null) => ['creator-brain', 'history', channelId] as const,
  },
  creatorScores: {
    me: ['creator-scores', 'me'] as const,
  },
  auditLogs: {
    list: (params?: Record<string, unknown>) => ['audit-logs', params] as const,
  },
  admin: {
    dataHealth: ['admin', 'data-health'] as const,
  },
  jobs: {
    status: (jobId: number) => ['jobs', jobId] as const,
  },
  syncHistory: {
    list: (channelId: number) => ['sync-history', channelId] as const,
  },
  intelligenceV2: {
    executive: (channelId?: number | null) => ['intelligence-v2', 'executive', channelId] as const,
    pipelineRun: (channelId?: number | null) => ['intelligence-v2', 'pipeline', 'run', channelId] as const,
    validate: (channelId?: number | null) => ['intelligence-v2', 'validate', channelId] as const,
    opportunities: (channelId?: number | null) => ['intelligence-v2', 'opportunities', channelId] as const,
    risks: (channelId?: number | null) => ['intelligence-v2', 'risks', channelId] as const,
    briefing: (channelId?: number | null) => ['intelligence-v2', 'briefing', channelId] as const,
  },
};

export function useMyChannels() {
  return useQuery({
    queryKey: queryKeys.channels.my,
    queryFn: () => apiClient.channels.getMyChannels(),
    staleTime: 5 * 60 * 1000,
    retry: 2,
    select: (res: SuccessResponse<ChannelListItem[]>) => res.data,
  });
}

function useChannelId() {
  return useAppStore((s) => s.currentChannelId);
}

export function useDashboardOverview(channelId?: number | null) {
  const storeChannelId = useChannelId();
  const cid = channelId ?? storeChannelId;
  return useQuery({
    queryKey: queryKeys.dashboard.overview(cid),
    queryFn: () => apiClient.dashboard.getOverview(cid ? { channel_id: cid } : undefined),
    staleTime: 5 * 60 * 1000,
    retry: 2,
    select: (res: SuccessResponse<OverviewData>) => res.data,
  });
}

export function useExecutiveOverview(channelId?: number | null) {
  const storeChannelId = useChannelId();
  const cid = channelId ?? storeChannelId;
  return useQuery({
    queryKey: queryKeys.dashboard.executiveOverview(cid),
    queryFn: () => apiClient.dashboard.getExecutiveOverview(cid ? { channel_id: cid } : undefined),
    staleTime: 5 * 60 * 1000,
    retry: 2,
    select: (res: SuccessResponse<ExecutiveOverviewData>) => res.data,
  });
}

export function useForecast(params?: { days?: number }) {
  const storeChannelId = useChannelId();
  return useQuery({
    queryKey: queryKeys.dashboard.forecast(storeChannelId, params as Record<string, unknown>),
    queryFn: () => apiClient.dashboard.getForecast({ ...params, channel_id: storeChannelId ?? undefined }),
    staleTime: 5 * 60 * 1000,
    retry: 2,
    select: (res: SuccessResponse<Record<string, unknown>>) => res.data,
  });
}

export function useForecastVelocity(params?: { days?: number }) {
  const storeChannelId = useChannelId();
  return useQuery({
    queryKey: queryKeys.dashboard.forecastVelocity(storeChannelId, params as Record<string, unknown>),
    queryFn: () => apiClient.dashboard.getForecastVelocity({ ...params, channel_id: storeChannelId ?? undefined }),
    staleTime: 5 * 60 * 1000,
    retry: 2,
    select: (res: SuccessResponse<Record<string, unknown>>) => res.data,
  });
}

export function useForecastScenarios(scenarioType?: string) {
  return useQuery({
    queryKey: queryKeys.dashboard.forecastScenarios({ scenario_type: scenarioType }),
    queryFn: () => apiClient.dashboard.getForecastScenarios({ scenario_type: scenarioType ?? 'increase_frequency' }),
    staleTime: 10 * 60 * 1000,
    retry: 2,
    enabled: !!scenarioType,
    select: (res: SuccessResponse<Record<string, unknown>>) => res.data,
  });
}

export function useForecastTimeline(params?: { days?: number }) {
  const storeChannelId = useChannelId();
  return useQuery({
    queryKey: queryKeys.dashboard.forecastTimeline(storeChannelId, params as Record<string, unknown>),
    queryFn: () => apiClient.dashboard.getForecastTimeline({ ...params, channel_id: storeChannelId ?? undefined }),
    staleTime: 5 * 60 * 1000,
    retry: 2,
    select: (res: SuccessResponse<Record<string, unknown>[]>) => res.data,
  });
}

export function useForecastDecisionScores() {
  const storeChannelId = useChannelId();
  return useQuery({
    queryKey: queryKeys.dashboard.forecastDecisionScores(storeChannelId),
    queryFn: () => apiClient.dashboard.getForecastDecisionScores({ channel_id: storeChannelId ?? undefined }),
    staleTime: 10 * 60 * 1000,
    retry: 2,
    select: (res: SuccessResponse<Record<string, unknown>[]>) => res.data,
  });
}

export function useForecastTopicTrends() {
  const storeChannelId = useChannelId();
  return useQuery({
    queryKey: queryKeys.dashboard.forecastTopicTrends(storeChannelId),
    queryFn: () => apiClient.dashboard.getForecastTopicTrends({ channel_id: storeChannelId ?? undefined }),
    staleTime: 10 * 60 * 1000,
    retry: 2,
    select: (res: SuccessResponse<Record<string, unknown>[]>) => res.data,
  });
}

export function useDashboardWeeklyAnalytics(params?: { weeks?: number }) {
  const storeChannelId = useChannelId();
  return useQuery({
    queryKey: queryKeys.dashboard.weeklyAnalytics(storeChannelId, params as Record<string, unknown>),
    queryFn: () => apiClient.dashboard.getWeeklyAnalytics({ ...params, channel_id: storeChannelId ?? undefined }),
    staleTime: 5 * 60 * 1000,
    retry: 2,
    select: (res: SuccessResponse<AnalyticsTimeSeriesData>) => res.data,
  });
}

export function useDashboardVideos(params?: { page?: number; page_size?: number; search?: string }) {
  const storeChannelId = useChannelId();
  return useQuery({
    queryKey: queryKeys.dashboard.videos(storeChannelId, params as Record<string, unknown>),
    queryFn: () => apiClient.dashboard.getVideos({ ...params, channel_id: storeChannelId ?? undefined }),
    staleTime: 10 * 60 * 1000,
    retry: 2,
    select: (res: SuccessResponse<PaginatedData<VideoItem>>) => res.data,
  });
}

export function useDashboardGrowth(params?: { page?: number; page_size?: number }) {
  const storeChannelId = useChannelId();
  return useQuery({
    queryKey: queryKeys.dashboard.growth(storeChannelId, params as Record<string, unknown>),
    queryFn: () => apiClient.dashboard.getGrowth({ ...params, channel_id: storeChannelId ?? undefined }),
    staleTime: 5 * 60 * 1000,
    retry: 2,
    select: (res: SuccessResponse<PaginatedData<GrowthItem>>) => res.data,
  });
}

export function useDashboardGrowthAnalytics(params?: { days?: number }) {
  const storeChannelId = useChannelId();
  return useQuery({
    queryKey: queryKeys.dashboard.growthAnalytics(storeChannelId, params as Record<string, unknown>),
    queryFn: () => apiClient.dashboard.getGrowthAnalytics({ ...params, channel_id: storeChannelId ?? undefined }),
    staleTime: 5 * 60 * 1000,
    retry: 2,
    select: (res: SuccessResponse<GrowthAnalyticsData>) => res.data,
  });
}

export function useDashboardTopVideos() {
  const storeChannelId = useChannelId();
  return useQuery({
    queryKey: queryKeys.dashboard.topVideos(storeChannelId),
    queryFn: () => apiClient.dashboard.getTopVideos(storeChannelId ? { channel_id: storeChannelId } : undefined),
    staleTime: 10 * 60 * 1000,
    retry: 2,
    select: (res: SuccessResponse<TopVideoItem[]>) => res.data,
  });
}

export function useDashboardDailyAnalytics(params?: { days?: number }) {
  const storeChannelId = useChannelId();
  return useQuery({
    queryKey: queryKeys.dashboard.dailyAnalytics(storeChannelId, params as Record<string, unknown>),
    queryFn: () => apiClient.dashboard.getDailyAnalytics({ ...params, channel_id: storeChannelId ?? undefined }),
    staleTime: 5 * 60 * 1000,
    retry: 2,
    select: (res: SuccessResponse<AnalyticsTimeSeriesData>) => res.data,
  });
}

export function useCreatorBrainProfile(channelId?: number | null) {
  const storeChannelId = useChannelId();
  const cid = channelId ?? storeChannelId;
  return useQuery({
    queryKey: queryKeys.creatorBrain.profile(cid),
    queryFn: () => apiClient.creatorBrain.getProfile(cid ? { channel_id: cid } : undefined),
    staleTime: 10 * 60 * 1000,
    retry: 2,
    select: (res: SuccessResponse<CreatorProfileData>) => res.data,
  });
}

export function useCreatorBrainInsights(channelId?: number | null) {
  const storeChannelId = useChannelId();
  const cid = channelId ?? storeChannelId;
  return useQuery({
    queryKey: queryKeys.creatorBrain.insights(cid),
    queryFn: () => apiClient.creatorBrain.getInsights(cid ? { channel_id: cid } : undefined),
    staleTime: 5 * 60 * 1000,
    retry: 2,
    select: (res: SuccessResponse<{ insights: AIInsightData[] }>) => res.data.insights,
  });
}

export function useCreatorBrainRecommendations(channelId?: number | null) {
  const storeChannelId = useChannelId();
  const cid = channelId ?? storeChannelId;
  return useQuery({
    queryKey: queryKeys.creatorBrain.recommendations(cid),
    queryFn: () => apiClient.creatorBrain.getRecommendations(cid ? { channel_id: cid } : undefined),
    staleTime: 5 * 60 * 1000,
    retry: 2,
    select: (res: SuccessResponse<{ recommendations: RecommendationData[] }>) => res.data.recommendations,
  });
}

export function useCreatorBrainHistory(channelId?: number | null) {
  const storeChannelId = useChannelId();
  const cid = channelId ?? storeChannelId;
  return useQuery({
    queryKey: queryKeys.creatorBrain.history(cid),
    queryFn: () => apiClient.creatorBrain.getHistory(cid ? { channel_id: cid } : undefined),
    staleTime: 15 * 60 * 1000,
    retry: 2,
    select: (res: SuccessResponse<AnalysisRunItem[]>) => res.data,
  });
}

export function useCreatorScore() {
  return useQuery({
    queryKey: queryKeys.creatorScores.me,
    queryFn: () => apiClient.creatorScores.getMe(),
    staleTime: 10 * 60 * 1000,
    retry: 2,
    select: (res: SuccessResponse<CreatorScoreData>) => res.data,
  });
}

export function useRecalculateCreatorScore() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: () => apiClient.creatorScores.recalculate(),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.creatorScores.me });
    },
  });
}

export function useAuditLogs(params?: { limit?: number; offset?: number }) {
  return useQuery({
    queryKey: queryKeys.auditLogs.list(params as Record<string, unknown>),
    queryFn: () => apiClient.auditLogs.get(params),
    staleTime: 2 * 60 * 1000,
    retry: 1,
    select: (res: SuccessResponse<AuditLogListData>) => res.data,
  });
}

export function useDataHealth() {
  return useQuery({
    queryKey: queryKeys.admin.dataHealth,
    queryFn: () => apiClient.admin.getDataHealth(),
    staleTime: 30 * 60 * 1000,
    retry: 1,
    select: (res: SuccessResponse<DataHealthData>) => res.data,
  });
}

export function useJobStatus(jobId: number, enabled = true) {
  return useQuery({
    queryKey: queryKeys.jobs.status(jobId),
    queryFn: () => apiClient.jobs.getStatus(jobId),
    staleTime: 10 * 1000,
    retry: 3,
    enabled,
    refetchInterval: (query) => {
      const data = query.state.data;
      if (!data) {return 5000;}
      const status = (data as SuccessResponse<JobStatusData>)?.data?.status;
      if (status === 'completed' || status === 'failed') {return false;}
      return 5000;
    },
    select: (res: SuccessResponse<JobStatusData>) => res.data,
  });
}

export function useConnectYouTube() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: () => apiClient.youtube.connect(),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['dashboard', 'overview'] });
    },
  });
}

export function useDisconnectYouTube() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: () => apiClient.youtube.disconnect(),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['dashboard'] });
      queryClient.invalidateQueries({ queryKey: ['creator-brain'] });
      queryClient.invalidateQueries({ queryKey: ['creator-scores'] });
      queryClient.invalidateQueries({ queryKey: ['channels'] });
      queryClient.invalidateQueries({ queryKey: ['sync-history'] });
    },
  });
}

export function useSyncYouTubeVideos() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: () => apiClient.youtube.syncVideos(),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['dashboard', 'videos'] });
    },
  });
}

export function useSyncYouTubeAnalytics() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: () => apiClient.youtube.syncAnalytics(),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['dashboard', 'overview'] });
    },
  });
}

export function useSyncEverything() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async () => {
      const response = await apiClient.youtube.syncFull();
      return response;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['dashboard'] });
      queryClient.invalidateQueries({ queryKey: ['creator-scores'] });
      queryClient.invalidateQueries({ queryKey: ['creator-brain'] });
    },
  });
}

export function useRecommendationFeedbackMap() {
  const storeChannelId = useChannelId();
  return useQuery({
    queryKey: [...queryKeys.creatorBrain.recommendations(storeChannelId), 'feedback-map'],
    queryFn: () => apiClient.recommendations.getFeedbackMap(),
    staleTime: 30 * 1000,
    retry: 2,
    select: (res: SuccessResponse<{ feedback_map: Record<string, string> }>) => res.data.feedback_map,
  });
}

export function useSubmitRecommendationFeedback() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ recommendationId, feedbackType, relatedVideoId, resultMetrics }: {
      recommendationId: number;
      feedbackType: string;
      relatedVideoId?: string;
      resultMetrics?: Record<string, unknown>;
    }) => apiClient.recommendations.submitFeedback(recommendationId, {
      feedback_type: feedbackType,
      related_video_id: relatedVideoId,
      result_metrics: resultMetrics,
    }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['creator-brain', 'recommendations'] });
    },
  });
}

export function useFullCreatorSync() {
  const queryClient = useQueryClient();
  const [pollingJobId, setPollingJobId] = useState<number | null>(null);

  const jobStatus = useJobStatus(pollingJobId ?? 0, pollingJobId !== null);
  const invalidate = useCallback(() => {
    queryClient.invalidateQueries({ queryKey: ['dashboard'] });
    queryClient.invalidateQueries({ queryKey: ['creator-scores'] });
    queryClient.invalidateQueries({ queryKey: ['creator-brain'] });
  }, [queryClient]);

  const prevStatusRef = useRef<string | undefined>(undefined);
  useEffect(() => {
    const status = jobStatus.data?.status;
    if (status === 'completed' && prevStatusRef.current !== 'completed') {
      invalidate();
    }
    prevStatusRef.current = status;
  }, [jobStatus.data?.status, invalidate]);

  return useMutation({
    mutationFn: (channelId: number) => apiClient.channels.fullSync(channelId),
    onSuccess: (data) => {
      const jobId = data?.data?.job_id;
      if (jobId) {
        setPollingJobId(jobId);
      }
    },
  });
}

export function useCreatorBrainAnalyze() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: () => apiClient.creatorBrain.analyze(),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['creator-brain', 'history'] });
    },
  });
}

export function useIntelligenceV2Executive(channelId?: number | null) {
  const storeChannelId = useChannelId();
  const cid = channelId ?? storeChannelId;
  return useQuery({
    queryKey: queryKeys.intelligenceV2.executive(cid),
    queryFn: () => apiClient.intelligenceV2.getExecutive({ channel_id: cid ?? undefined }),
    staleTime: 5 * 60 * 1000,
    retry: 2,
    enabled: !!cid,
  });
}

export function useIntelligenceV2Opportunities(channelId?: number | null) {
  const storeChannelId = useChannelId();
  const cid = channelId ?? storeChannelId;
  return useQuery({
    queryKey: queryKeys.intelligenceV2.opportunities(cid),
    queryFn: () => apiClient.intelligenceV2.getOpportunities({ channel_id: cid ?? undefined }),
    staleTime: 5 * 60 * 1000,
    retry: 2,
    enabled: !!cid,
  });
}

export function useIntelligenceV2Risks(channelId?: number | null) {
  const storeChannelId = useChannelId();
  const cid = channelId ?? storeChannelId;
  return useQuery({
    queryKey: queryKeys.intelligenceV2.risks(cid),
    queryFn: () => apiClient.intelligenceV2.getRisks({ channel_id: cid ?? undefined }),
    staleTime: 5 * 60 * 1000,
    retry: 2,
    enabled: !!cid,
  });
}

export function useIntelligenceV2Briefing(channelId?: number | null) {
  const storeChannelId = useChannelId();
  const cid = channelId ?? storeChannelId;
  return useQuery({
    queryKey: queryKeys.intelligenceV2.briefing(cid),
    queryFn: () => apiClient.intelligenceV2.getBriefing({ channel_id: cid ?? undefined }),
    staleTime: 5 * 60 * 1000,
    retry: 2,
    enabled: !!cid,
  });
}

export function useRunIntelligencePipeline() {
  const queryClient = useQueryClient();
  const storeChannelId = useChannelId();
  return useMutation({
    mutationFn: () => apiClient.intelligenceV2.runPipeline({ channel_id: storeChannelId ?? undefined }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['intelligence-v2'] });
    },
  });
}

export function useValidateIntelligence(channelId?: number | null) {
  const storeChannelId = useChannelId();
  const cid = channelId ?? storeChannelId;
  return useQuery({
    queryKey: queryKeys.intelligenceV2.validate(cid),
    queryFn: () => apiClient.intelligenceV2.validate({ channel_id: cid ?? undefined }),
    staleTime: 60 * 1000,
    retry: 1,
    enabled: !!cid,
  });
}

export function useSyncHistory(channelId: number | null, params?: { limit?: number }) {
  return useQuery({
    queryKey: queryKeys.syncHistory.list(channelId ?? 0),
    queryFn: () => apiClient.channels.getSyncHistory(channelId!, params),
    enabled: channelId !== null,
    staleTime: 30 * 1000,
    retry: 1,
    select: (res: SuccessResponse<SyncHistoryData[]>) => res.data,
  });
}
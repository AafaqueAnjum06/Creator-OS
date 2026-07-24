export interface SuccessResponse<T> {
  success: boolean;
  data: T;
}

export interface PaginatedData<T> {
  items: T[];
  page: number;
  page_size: number;
  total: number;
}

export interface UserData {
  id: number;
  email: string;
  name: string;
  picture: string | null;
}

export interface ChannelData {
  id: number;
  title: string;
  subscribers: number;
  videos: number;
  views: number;
  last_intelligence_updated_at?: string | null;
}

export interface ChannelListItem {
  id: number;
  title: string;
  youtube_channel_id: string;
  thumbnail_url: string | null;
  subscribers: number;
  videos: number;
  views: number;
  last_intelligence_updated_at: string | null;
}

export interface TotalsData {
  views: number;
  likes: number;
  comments: number;
}

export interface TopVideoData {
  title: string;
  views: number;
}

export interface OverviewData {
  channel?: ChannelData;
  totals?: TotalsData;
  top_video?: TopVideoData | null;
  message?: string;
}

export interface CreatorFeaturesData {
  niche: string | null;
  avg_views: number;
  median_views: number;
  avg_ctr: number;
  avg_retention: number;
  avg_video_duration: number;
  best_topics: string[];
  worst_topics: string[];
  best_upload_days: string[];
  best_upload_time: string | null;
  content_style: string | null;
  growth_pattern: string | null;
  audience_behavior: Record<string, unknown>;
  updated_at: string | null;
}

export interface CreatorProfileData {
  niche: string | null;
  creator_type: string | null;
  best_content: string[];
  worst_content: string[];
  best_duration: string;
  best_upload_day: string | null;
  growth_pattern: string | null;
  audience_behavior: Record<string, unknown>;
  avg_views: number;
  median_views: number;
  avg_ctr: number;
}

export interface InsightEvidence {
  metrics_used: string[];
  values: Record<string, number | string>;
  supporting_videos: Array<{
    video_id?: number;
    title?: string;
    views?: number;
    likes?: number;
    comments?: number;
  }>;
  baseline_comparison: Record<string, unknown>;
  data_freshness: string;
  last_computation: string;
  algorithm: string;
}

export interface AIInsightData {
  id: number;
  type: string;
  title: string;
  description: string;
  why?: string;
  priority: string;
  confidence: number;
  source: string;
  metadata_json: {
    evidence?: InsightEvidence;
    why?: string;
    insight_type?: string;
    priority_score?: number;
    sample_size?: number;
    algorithm?: string;
    computed_at?: string;
    [key: string]: unknown;
  };
  created_at: string;
}

export interface RecommendationData {
  id: number;
  recommendation_type: string;
  content: string;
  confidence: number;
  created_at: string;
  reasoning?: string;
  expected_outcome?: string;
  evidence?: InsightEvidence;
}

export interface CreatorScoreData {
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

export interface GrowthItem {
  title: string;
  view_growth: number;
  like_growth: number;
  comment_growth: number;
}

export interface GrowthPeriodData {
  days: number;
  views: number;
  likes: number;
  comments: number;
  uploads: number;
}

export interface GrowthAnalyticsData {
  views_growth: number;
  likes_growth: number;
  comments_growth: number;
  uploads_growth: number;
  trend_direction: string;
  has_comparison: boolean;
  current_period: GrowthPeriodData;
  previous_period: GrowthPeriodData;
  growth_status: string;
  growth_explanation: string;
  confidence: number;
}

export interface TopVideoItem {
  title: string;
  views: number;
  likes: number;
  comments: number;
}

export interface VideoItem {
  id: number;
  youtube_video_id: string;
  title: string;
  published_at: string;
  views: number;
  likes: number;
  comments: number;
  thumbnail_url: string | null;
}

export interface TimeSeriesPoint {
  date: string;
  views: number;
  likes: number;
  comments: number;
}

export interface AnalyticsTimeSeriesData {
  points: TimeSeriesPoint[];
  has_data: boolean;
}

export interface AuditLog {
  id: number;
  user_id: number;
  action: string;
  resource_type: string;
  resource_id: string | null;
  metadata_json: Record<string, unknown>;
  ip_address: string;
  created_at: string;
}

export interface AuditLogListData {
  logs: AuditLog[];
  total: number;
}

export interface AnalysisRunItem {
  id: number;
  provider: string;
  model: string;
  analysis_type: string;
  videos_analyzed: number;
  insights_count: number;
  recommendations_count: number;
  summary: string | null;
  created_at: string;
}

export interface StageStatusData {
  stage: string;
  status: string;
  progress_pct: number;
  items_processed: number;
  items_total: number;
  error: string | null;
  started_at: string | null;
  completed_at: string | null;
}

export interface StageSummaryData {
  total: number;
  completed: number;
  running: number;
  failed: number;
  pending: number;
}

export interface JobStatusData {
  id: number;
  job_type: string;
  status: string;
  progress: number;
  error: string | null;
  created_at: string;
  completed_at: string | null;
  stages: StageStatusData[];
  stage_summary: StageSummaryData;
}

export interface ConnectChannelData {
  id: number;
  title: string;
  youtube_channel_id: string;
}

export interface SyncHistoryData {
  id: number;
  sync_type: string;
  status: string;
  started_at: string;
  completed_at: string | null;
  duration_seconds: number | null;
  videos_created: number;
  videos_updated: number;
  analytics_updated: boolean;
  snapshots_created: number;
  recommendations_generated: number;
  insights_generated: number;
  error_message: string | null;
  smart_sync_report: string | null;
}

export interface RecommendationFeedbackData {
  id: number;
  recommendation_id: number;
  feedback_type: string;
  related_video_id: string | null;
  created_at: string | null;
}

export interface DataHealthData {
  status: string;
  issues: string[];
  checks: Record<string, unknown>;
}

export interface FeatureFlagData {
  id: number;
  name: string;
  enabled: boolean;
  description: string | null;
}

export interface ExecutiveOpportunity {
  type: string;
  title: string;
  description: string;
  expected_impact: string;
  priority_score: number;
  confidence: number;
  evidence: Record<string, unknown>;
  difficulty: string;
  time_required: string;
}

export interface ExecutiveRisk {
  type: string;
  title: string;
  severity: string;
  description: string;
  probability: number;
  impact: string;
  evidence: Record<string, unknown>;
  mitigation: string;
}

export interface ExecutiveGrowthBlocker {
  type: string;
  title: string;
  impact: string;
  details: string;
  severity: string;
}

export interface ExecutiveUploadRecommendation {
  recommendation: string;
  current_frequency: string;
  reasoning: string[];
  best_upload_day: string | null;
  confidence: number;
}

export interface ExecutiveContentDecay {
  active: boolean;
  decay_rate: number;
  severity: string;
  description: string;
  young_vpd: number | null;
  old_vpd: number | null;
  advice: string;
}

export interface ExecutiveBestExperiment {
  type: string;
  title: string;
  all_ideas: string[];
  expected_impact: string;
  difficulty: string;
  priority_score: number;
  evidence: Record<string, unknown>;
}

export interface ExecutiveMomentum {
  score: number;
  direction: string;
  momentum_pct: number | null;
  short_term_trend: number | null;
  explanation: string;
  assessment: string;
}

export interface ExecutivePrediction {
  available: boolean;
  reason?: string;
  data?: Record<string, unknown>;
}

export interface ExecutiveEvidence {
  baseline: Record<string, unknown>;
  trend: Record<string, unknown>;
  top_videos: Record<string, unknown>[];
  knowledge_nodes: Record<string, unknown>[];
}

export interface ExecutiveScoresSummary {
  [key: string]: number;
}

export interface ExecutiveNextAction {
  action: string;
  reason: string;
  expected_outcome: string;
  confidence: number;
  priority: string;
}

export interface ExecutiveOverviewData {
  channel: ChannelData;
  what_to_do_next: ExecutiveNextAction;
  top_opportunity: ExecutiveOpportunity | null;
  top_risk: ExecutiveRisk | null;
  growth_blocker: ExecutiveGrowthBlocker | null;
  upload_recommendation: ExecutiveUploadRecommendation | null;
  content_decay: ExecutiveContentDecay | null;
  best_experiment: ExecutiveBestExperiment | null;
  momentum: ExecutiveMomentum | null;
  predictions: {
    next_upload: ExecutivePrediction;
    next_month: ExecutivePrediction;
    growth_trajectory: ExecutivePrediction;
  };
  evidence: ExecutiveEvidence;
  scores_summary: ExecutiveScoresSummary;
  confidence: number;
  computed_at: string;
  error?: string;
  message?: string;
}

export interface IntelligenceV2Event {
  type: string;
  title?: string;
  description?: string;
  expected_impact?: string;
  urgency?: string;
  confidence?: number;
  evidence?: Record<string, unknown>;
}

export interface IntelligenceV2Risk {
  type: string;
  title: string;
  severity: string;
  description: string;
  probability: number;
  impact: string;
  evidence?: Record<string, unknown>;
  mitigation?: string;
}

export interface IntelligenceV2Briefing {
  current_situation: string;
  what_changed: string;
  why: string;
  biggest_opportunity: IntelligenceV2Event | null;
  biggest_risk: IntelligenceV2Risk | null;
  next_action: string;
  supporting_evidence: Record<string, unknown>;
  expected_outcome: string;
  confidence: number;
  tradeoffs: string;
  predictions: Record<string, unknown>;
  alternative_strategies: string[];
  channel: { subscribers: number };
}

export interface IntelligenceV2Executive {
  current_situation: string;
  what_changed: string;
  why: string;
  biggest_opportunity: IntelligenceV2Event | null;
  biggest_risk: IntelligenceV2Risk | null;
  next_action: string;
  supporting_evidence: Record<string, unknown>;
  expected_outcome: string;
  confidence: number;
  tradeoffs: string;
  predictions: Record<string, unknown>;
  alternative_strategies: string[];
  channel: { id: number; title: string; subscribers: number; videos: number; views: number };
  intelligence_version: string;
  computed_at: string;
}

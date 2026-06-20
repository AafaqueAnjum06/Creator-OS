export interface User {
  id: number;
  email: string;
  name: string;
  picture: string | null;
}

export interface ChannelData {
  title: string;
  subscribers: number;
  videos: number;
  views: number;
}

export interface TotalsData {
  views: number;
  likes: number;
  comments: number;
}

export interface TopVideoSummary {
  title: string;
  views: number;
  likes: number;
  comments: number;
}

export interface OverviewData {
  channel: ChannelData;
  totals: TotalsData;
  top_video: TopVideoSummary | null;
}

export interface NoChannelData {
  message: string;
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

export interface GrowthItem {
  title: string;
  view_growth: number;
  like_growth: number;
  comment_growth: number;
}

export interface TopVideoItem {
  title: string;
  views: number;
  likes: number;
  comments: number;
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

export interface PaginatedData<T> {
  items: T[];
  page: number;
  page_size: number;
  total: number;
}

export interface SuccessResponse<T> {
  success: true;
  data: T;
}

export interface ErrorDetail {
  message: string;
  details?: Record<string, unknown>;
}

export interface ErrorResponse {
  success: false;
  error: ErrorDetail;
}

export interface ConnectChannelData {
  id: number;
  title: string;
  youtube_channel_id: string;
}

export interface SyncVideosData {
  videos_created: number;
}

export interface SyncAnalyticsData {
  videos_synced: number;
}

export interface HealthData {
  status: string;
  database: string;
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

export interface AIInsightData {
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

export interface RecommendationData {
  id: number;
  recommendation_type: string;
  content: string;
  confidence: number;
  created_at: string;
}

export interface BrainProfileResponse {
  profile: CreatorProfileData | null;
  features: CreatorFeaturesData | null;
}

export interface BrainInsightsResponse {
  insights: AIInsightData[];
}

export interface BrainRecommendationsResponse {
  recommendations: RecommendationData[];
}

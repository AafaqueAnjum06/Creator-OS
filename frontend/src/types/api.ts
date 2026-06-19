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

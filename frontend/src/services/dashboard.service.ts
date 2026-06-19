import { api } from "@/lib/api";
import type {
  SuccessResponse,
  OverviewData,
  NoChannelData,
  PaginatedData,
  VideoItem,
  GrowthItem,
  TopVideoItem,
  AnalyticsTimeSeriesData,
  HealthData,
} from "@/types/api";

export async function getOverview(): Promise<
  OverviewData | NoChannelData
> {
  const { data } = await api.get<
    SuccessResponse<OverviewData | NoChannelData>
  >("/dashboard/overview");
  return data.data;
}

export function isOverviewData(
  data: OverviewData | NoChannelData
): data is OverviewData {
  return "channel" in data;
}

export async function getVideos(
  page = 1,
  pageSize = 20,
  search?: string
): Promise<PaginatedData<VideoItem>> {
  const { data } = await api.get<
    SuccessResponse<PaginatedData<VideoItem>>
  >("/dashboard/videos", {
    params: { page, page_size: pageSize, ...(search ? { search } : {}) },
  });
  return data.data;
}

export async function getGrowth(
  page = 1,
  pageSize = 20
): Promise<PaginatedData<GrowthItem>> {
  const { data } = await api.get<
    SuccessResponse<PaginatedData<GrowthItem>>
  >("/dashboard/growth", {
    params: { page, page_size: pageSize },
  });
  return data.data;
}

export async function getTopVideos(): Promise<
  TopVideoItem[]
> {
  const { data } = await api.get<
    SuccessResponse<TopVideoItem[]>
  >("/dashboard/top-videos");
  return data.data;
}

export async function getDailyAnalytics(
  days = 30
): Promise<AnalyticsTimeSeriesData> {
  const { data } = await api.get<
    SuccessResponse<AnalyticsTimeSeriesData>
  >("/dashboard/analytics/daily", {
    params: { days },
  });
  return data.data;
}

export async function getWeeklyAnalytics(
  weeks = 12
): Promise<AnalyticsTimeSeriesData> {
  const { data } = await api.get<
    SuccessResponse<AnalyticsTimeSeriesData>
  >("/dashboard/analytics/weekly", {
    params: { weeks },
  });
  return data.data;
}

export async function getHealth(): Promise<HealthData> {
  const { data } = await api.get<
    SuccessResponse<HealthData>
  >("/health");
  return data.data;
}

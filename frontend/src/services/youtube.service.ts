import { api } from "@/lib/api";
import type {
  SuccessResponse,
  ConnectChannelData,
  SyncVideosData,
  SyncAnalyticsData,
} from "@/types/api";

export async function connectChannel(): Promise<ConnectChannelData> {
  const { data } = await api.get<
    SuccessResponse<ConnectChannelData>
  >("/youtube/connect");
  return data.data;
}

export async function syncVideos(): Promise<SyncVideosData> {
  const { data } = await api.get<
    SuccessResponse<SyncVideosData>
  >("/youtube/sync-videos");
  return data.data;
}

export async function syncAnalytics(): Promise<SyncAnalyticsData> {
  const { data } = await api.get<
    SuccessResponse<SyncAnalyticsData>
  >("/youtube/sync-analytics");
  return data.data;
}

import { api } from "@/lib/api";
import type {
  SuccessResponse,
  BrainProfileResponse,
  BrainInsightsResponse,
  BrainRecommendationsResponse,
} from "@/types/api";

export async function getBrainProfile(): Promise<BrainProfileResponse> {
  const { data } = await api.get<
    SuccessResponse<BrainProfileResponse>
  >("/creator-brain/profile");
  return data.data;
}

export async function getBrainInsights(): Promise<BrainInsightsResponse> {
  const { data } = await api.get<
    SuccessResponse<BrainInsightsResponse>
  >("/creator-brain/insights");
  return data.data;
}

export async function getBrainRecommendations(): Promise<BrainRecommendationsResponse> {
  const { data } = await api.get<
    SuccessResponse<BrainRecommendationsResponse>
  >("/creator-brain/recommendations");
  return data.data;
}

export async function runBrainAnalysis(): Promise<{
  status: string;
  profile_generated: boolean;
  insights_count: number;
  recommendations_count: number;
}> {
  const { data } = await api.post<
    SuccessResponse<{
      status: string;
      profile_generated: boolean;
      insights_count: number;
      recommendations_count: number;
    }>
  >("/creator-brain/analyze");
  return data.data;
}

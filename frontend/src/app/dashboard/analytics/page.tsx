"use client";

import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import {
  getDailyAnalytics,
  getWeeklyAnalytics,
} from "@/services/dashboard.service";
import { getApiError } from "@/lib/api";
import { PageHeader } from "@/components/page-header";
import { TimeSeriesChart, type MetricKey } from "@/features/analytics/time-series-chart";
import {
  AnalyticsFilters,
  type Granularity,
} from "@/features/analytics/analytics-filters";
import { SkeletonCard } from "@/components/skeleton-card";
import { EmptyState } from "@/components/empty-state";
import { ErrorBoundary } from "@/components/error-boundary";
import { BarChart3, AlertCircle } from "lucide-react";

function AnalyticsContent() {
  const [granularity, setGranularity] = useState<Granularity>("daily");
  const [days, setDays] = useState(30);
  const [weeks, setWeeks] = useState(12);
  const [selectedMetrics, setSelectedMetrics] = useState<MetricKey[]>([
    "views",
    "likes",
    "comments",
  ]);

  const {
    data: dailyData,
    isLoading: dailyLoading,
    isError: dailyError,
    error: dailyErr,
    refetch: refetchDaily,
  } = useQuery({
    queryKey: ["analytics", "daily", days],
    queryFn: () => getDailyAnalytics(days),
    staleTime: 60 * 1000,
    enabled: granularity === "daily",
  });

  const {
    data: weeklyData,
    isLoading: weeklyLoading,
    isError: weeklyError,
    error: weeklyErr,
    refetch: refetchWeekly,
  } = useQuery({
    queryKey: ["analytics", "weekly", weeks],
    queryFn: () => getWeeklyAnalytics(weeks),
    staleTime: 60 * 1000,
    enabled: granularity === "weekly",
  });

  const isLoading = granularity === "daily" ? dailyLoading : weeklyLoading;
  const isError = granularity === "daily" ? dailyError : weeklyError;
  const error = granularity === "daily" ? dailyErr : weeklyErr;
  const currentData = granularity === "daily" ? dailyData : weeklyData;
  const refetch = granularity === "daily" ? refetchDaily : refetchWeekly;

  return (
    <div className="space-y-8">
      <PageHeader
        title="Analytics"
        description="Track your channel performance over time"
      />

      <AnalyticsFilters
        granularity={granularity}
        onGranularityChange={setGranularity}
        days={days}
        onDaysChange={setDays}
        weeks={weeks}
        onWeeksChange={setWeeks}
      />

      {isLoading && (
        <SkeletonCard lines={6} className="min-h-[450px]" />
      )}

      {isError && (
        <EmptyState
          icon={AlertCircle}
          title="Failed to load analytics"
          description={getApiError(error)}
          action={{ label: "Retry", onClick: () => refetch() }}
        />
      )}

      {!isLoading && !isError && currentData && (
        <>
          {currentData.has_data ? (
            <TimeSeriesChart
              data={currentData.points}
              title={
                granularity === "daily"
                  ? `Daily Performance (Last ${days} days)`
                  : `Weekly Performance (Last ${weeks} weeks)`
              }
              selectedMetrics={selectedMetrics}
              onMetricsChange={setSelectedMetrics}
            />
          ) : (
            <EmptyState
              icon={BarChart3}
              title="Not enough data yet"
              description="Run a few sync cycles to see analytics trends. Sync your analytics at least twice to generate historical data points for charts."
              action={{
                label: "Sync Analytics",
                onClick: async () => {
                  const { syncAnalytics } = await import(
                    "@/services/youtube.service"
                  );
                  try {
                    await syncAnalytics();
                    refetch();
                  } catch {
                    // Error handled by toast in sync service
                  }
                },
              }}
            />
          )}
        </>
      )}
    </div>
  );
}

export default function AnalyticsPage() {
  return (
    <ErrorBoundary>
      <AnalyticsContent />
    </ErrorBoundary>
  );
}

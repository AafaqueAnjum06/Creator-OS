"use client";

import { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import {
  getDailyAnalytics,
  getWeeklyAnalytics,
} from "@/services/dashboard.service";
import { syncAnalytics } from "@/services/youtube.service";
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
import { Card, CardContent } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { toast } from "sonner";
import {
  BarChart3,
  AlertCircle,
  RefreshCw,
  Clock,
  Database,
  Activity,
  Eye,
  ThumbsUp,
  MessageSquare,
} from "lucide-react";
import type { AnalyticsTimeSeriesData } from "@/types/api";

function AnalyticsContent() {
  const queryClient = useQueryClient();
  const [granularity, setGranularity] = useState<Granularity>("daily");
  const [days, setDays] = useState(30);
  const [weeks, setWeeks] = useState(12);
  const [selectedMetrics, setSelectedMetrics] = useState<MetricKey[]>([
    "views",
    "likes",
    "comments",
  ]);
  const [syncing, setSyncing] = useState(false);

  const {
    data: dailyData,
    isLoading: dailyLoading,
    isError: dailyError,
    error: dailyErr,
    refetch: refetchDaily,
    dataUpdatedAt: dailyUpdatedAt,
  } = useQuery({
    queryKey: ["analytics", "daily", days],
    queryFn: () => getDailyAnalytics(days),
    staleTime: 30 * 1000,
    enabled: granularity === "daily",
  });

  const {
    data: weeklyData,
    isLoading: weeklyLoading,
    isError: weeklyError,
    error: weeklyErr,
    refetch: refetchWeekly,
    dataUpdatedAt: weeklyUpdatedAt,
  } = useQuery({
    queryKey: ["analytics", "weekly", weeks],
    queryFn: () => getWeeklyAnalytics(weeks),
    staleTime: 30 * 1000,
    enabled: granularity === "weekly",
  });

  const isLoading = granularity === "daily" ? dailyLoading : weeklyLoading;
  const isError = granularity === "daily" ? dailyError : weeklyError;
  const error = granularity === "daily" ? dailyErr : weeklyErr;
  const currentData = granularity === "daily" ? dailyData : weeklyData;
  const refetch = granularity === "daily" ? refetchDaily : refetchWeekly;
  const lastUpdated = granularity === "daily" ? dailyUpdatedAt : weeklyUpdatedAt;

  async function handleSync() {
    setSyncing(true);
    try {
      await syncAnalytics();
      queryClient.invalidateQueries({ queryKey: ["analytics"] });
      queryClient.invalidateQueries({ queryKey: ["growth"] });
      queryClient.invalidateQueries({ queryKey: ["dashboard"] });
      toast.success("Analytics synced", {
        description: "Latest data imported from YouTube",
      });
    } catch (err) {
      toast.error("Sync failed", {
        description: getApiError(err),
      });
    } finally {
      setSyncing(false);
    }
  }

  function computeTotals(data: AnalyticsTimeSeriesData | undefined) {
    if (!data || !data.points.length) return null;
    const latest = data.points[data.points.length - 1];
    return latest;
  }

  const totals = computeTotals(currentData);

  return (
    <div className="space-y-8">
      <PageHeader
        title="Analytics"
        description="Track your channel performance over time"
      >
        <div className="flex items-center gap-2">
          {lastUpdated && (
            <div className="hidden items-center gap-1.5 text-xs text-muted-foreground sm:flex">
              <Clock className="h-3.5 w-3.5" />
              <span>
                Updated{" "}
                {new Date(lastUpdated).toLocaleTimeString("en-US", {
                  hour: "numeric",
                  minute: "2-digit",
                })}
              </span>
            </div>
          )}
          <Button
            size="sm"
            variant="outline"
            onClick={() => refetch()}
            disabled={isLoading}
          >
            <RefreshCw className={`mr-1.5 h-4 w-4 ${isLoading ? "animate-spin" : ""}`} />
            Refresh
          </Button>
          <Button
            size="sm"
            variant="outline"
            onClick={handleSync}
            disabled={syncing}
          >
            <Database className={`mr-1.5 h-4 w-4 ${syncing ? "animate-spin" : ""}`} />
            {syncing ? "Syncing..." : "Sync Analytics"}
          </Button>
        </div>
      </PageHeader>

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
          {currentData.has_data && currentData.points.length > 0 ? (
            <>
              {/* Summary cards */}
              {totals && (
                <div className="grid gap-4 sm:grid-cols-3">
                  <Card size="sm">
                    <CardContent className="flex items-center gap-3 p-4">
                      <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-primary/10">
                        <Eye className="h-4 w-4 text-primary" />
                      </div>
                      <div>
                        <p className="text-xs font-medium uppercase tracking-wider text-muted-foreground">
                          Total Views
                        </p>
                        <p className="text-lg font-bold text-foreground">
                          {totals.views.toLocaleString()}
                        </p>
                      </div>
                    </CardContent>
                  </Card>
                  <Card size="sm">
                    <CardContent className="flex items-center gap-3 p-4">
                      <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-primary/10">
                        <ThumbsUp className="h-4 w-4 text-primary" />
                      </div>
                      <div>
                        <p className="text-xs font-medium uppercase tracking-wider text-muted-foreground">
                          Total Likes
                        </p>
                        <p className="text-lg font-bold text-foreground">
                          {totals.likes.toLocaleString()}
                        </p>
                      </div>
                    </CardContent>
                  </Card>
                  <Card size="sm">
                    <CardContent className="flex items-center gap-3 p-4">
                      <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-primary/10">
                        <MessageSquare className="h-4 w-4 text-primary" />
                      </div>
                      <div>
                        <p className="text-xs font-medium uppercase tracking-wider text-muted-foreground">
                          Total Comments
                        </p>
                        <p className="text-lg font-bold text-foreground">
                          {totals.comments.toLocaleString()}
                        </p>
                      </div>
                    </CardContent>
                  </Card>
                </div>
              )}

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
            </>
          ) : (
            <EmptyState
              icon={BarChart3}
              title="No analytics data yet"
              description="Sync your YouTube analytics to start tracking your performance. Charts will appear once data is available."
              action={{
                label: "Sync Analytics",
                onClick: handleSync,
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

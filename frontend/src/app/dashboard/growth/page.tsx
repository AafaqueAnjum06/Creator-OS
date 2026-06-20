"use client";

import { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { getGrowth, getOverview, isOverviewData } from "@/services/dashboard.service";
import { getApiError } from "@/lib/api";
import { PageHeader } from "@/components/page-header";
import { EmptyState } from "@/components/empty-state";
import { ErrorBoundary } from "@/components/error-boundary";
import { SkeletonTable } from "@/components/skeleton-card";
import { Card, CardContent } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import {
  TrendingUp,
  TrendingDown,
  ChevronLeft,
  ChevronRight,
  AlertCircle,
  Activity,
  Zap,
  BarChart3,
  RefreshCw,
  Eye,
  ThumbsUp,
  MessageSquare,
} from "lucide-react";
import type { GrowthItem } from "@/types/api";

function GrowthIndicator({ value, label }: { value: number; label: string }) {
  const isPositive = value >= 0;
  const absValue = Math.abs(value);
  const barWidth = Math.min(absValue / 100, 1) * 100;

  return (
    <div className="flex items-center gap-2">
      <div className="flex items-center gap-1 w-16">
        {isPositive ? (
          <TrendingUp className="h-3 w-3 text-green-400" />
        ) : (
          <TrendingDown className="h-3 w-3 text-red-400" />
        )}
        <span
          className={`text-xs font-medium ${isPositive ? "text-green-400" : "text-red-400"}`}
        >
          {isPositive ? "+" : "-"}
          {absValue.toLocaleString()}
        </span>
      </div>
      <div className="h-1.5 w-16 rounded-full bg-muted">
        <div
          className={`h-1.5 rounded-full ${isPositive ? "bg-green-400" : "bg-red-400"}`}
          style={{ width: `${barWidth}%` }}
        />
      </div>
    </div>
  );
}

function GrowthContent() {
  const queryClient = useQueryClient();
  const [page, setPage] = useState(1);
  const pageSize = 20;

  const {
    data,
    isLoading,
    isError,
    error,
    refetch,
    dataUpdatedAt,
  } = useQuery({
    queryKey: ["growth", page],
    queryFn: () => getGrowth(page, pageSize),
    staleTime: 30 * 1000,
  });

  const { data: overview } = useQuery({
    queryKey: ["dashboard", "overview"],
    queryFn: getOverview,
    staleTime: 30 * 1000,
  });

  const totalPages = data ? Math.ceil(data.total / pageSize) : 0;

  const totalViewGrowth = data?.items.reduce((sum: number, item: GrowthItem) => sum + Math.abs(item.view_growth), 0) ?? 0;
  const totalLikeGrowth = data?.items.reduce((sum: number, item: GrowthItem) => sum + Math.abs(item.like_growth), 0) ?? 0;
  const growthCount = data?.items.filter((item: GrowthItem) => item.view_growth > 0).length ?? 0;
  const totalCount = data?.items.length ?? 0;
  const momentum = totalCount > 0 ? Math.round((growthCount / totalCount) * 100) : 0;
  const channelData = overview && isOverviewData(overview) ? overview.channel : null;

  async function handleRefresh() {
    queryClient.invalidateQueries({ queryKey: ["growth"] });
    queryClient.invalidateQueries({ queryKey: ["dashboard"] });
    refetch();
  }

  return (
    <div className="space-y-8">
      <PageHeader
        title="Growth"
        description="Track changes between sync cycles"
      >
        <div className="flex items-center gap-2">
          {dataUpdatedAt && (
            <span className="hidden text-xs text-muted-foreground sm:block">
              Updated {new Date(dataUpdatedAt).toLocaleTimeString("en-US", { hour: "numeric", minute: "2-digit" })}
            </span>
          )}
          <Button
            size="sm"
            variant="outline"
            onClick={handleRefresh}
            disabled={isLoading}
          >
            <RefreshCw className={`mr-1.5 h-4 w-4 ${isLoading ? "animate-spin" : ""}`} />
            Refresh
          </Button>
        </div>
      </PageHeader>

      {/* Growth Overview Cards */}
      {data && data.items.length > 0 && (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <Card size="sm">
            <CardContent className="flex items-center gap-3 p-4">
              <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-green-500/10">
                <Eye className="h-4 w-4 text-green-400" />
              </div>
              <div>
                <p className="text-xs font-medium uppercase tracking-wider text-muted-foreground">
                  Views Growth
                </p>
                <p className="text-lg font-bold text-foreground">
                  +{totalViewGrowth.toLocaleString()}
                </p>
              </div>
            </CardContent>
          </Card>
          <Card size="sm">
            <CardContent className="flex items-center gap-3 p-4">
              <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-blue-500/10">
                <ThumbsUp className="h-4 w-4 text-blue-400" />
              </div>
              <div>
                <p className="text-xs font-medium uppercase tracking-wider text-muted-foreground">
                  Like Growth
                </p>
                <p className="text-lg font-bold text-foreground">
                  +{totalLikeGrowth.toLocaleString()}
                </p>
              </div>
            </CardContent>
          </Card>
          <Card size="sm">
            <CardContent className="flex items-center gap-3 p-4">
              <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-amber-500/10">
                <Activity className="h-4 w-4 text-amber-400" />
              </div>
              <div>
                <p className="text-xs font-medium uppercase tracking-wider text-muted-foreground">
                  Momentum
                </p>
                <p className="text-lg font-bold text-foreground">
                  {momentum}%
                </p>
                <p className="text-[10px] text-muted-foreground">
                  {growthCount}/{totalCount} videos growing
                </p>
              </div>
            </CardContent>
          </Card>
          <Card size="sm">
            <CardContent className="flex items-center gap-3 p-4">
              <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-purple-500/10">
                <BarChart3 className="h-4 w-4 text-purple-400" />
              </div>
              <div>
                <p className="text-xs font-medium uppercase tracking-wider text-muted-foreground">
                  Videos Tracked
                </p>
                <p className="text-lg font-bold text-foreground">
                  {data.total}
                </p>
                <p className="text-[10px] text-muted-foreground">
                  {channelData ? `${channelData.videos} total` : ""}
                </p>
              </div>
            </CardContent>
          </Card>
        </div>
      )}

      {isLoading && <SkeletonTable rows={8} />}

      {isError && (
        <EmptyState
          icon={AlertCircle}
          title="Failed to load growth data"
          description={getApiError(error)}
          action={{ label: "Retry", onClick: () => refetch() }}
        />
      )}

      {!isLoading && !isError && data && data.items.length === 0 && (
        <EmptyState
          icon={TrendingUp}
          title="No growth data yet"
          description="Growth data requires at least 2 analytics syncs per video. Sync your analytics to start tracking growth between cycles."
          action={{
            label: "Refresh",
            onClick: handleRefresh,
          }}
        />
      )}

      {!isLoading && !isError && data && data.items.length > 0 && (
        <>
          <div className="rounded-xl border border-border bg-card overflow-x-auto">
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Video</TableHead>
                  <TableHead className="w-[180px]">View Growth</TableHead>
                  <TableHead className="w-[180px]">Like Growth</TableHead>
                  <TableHead className="w-[180px] hidden sm:table-cell">
                    Comment Growth
                  </TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {data.items.map((item: GrowthItem, index: number) => (
                  <TableRow key={index}>
                    <TableCell>
                      <p className="max-w-[250px] truncate text-sm font-medium text-foreground">
                        {item.title}
                      </p>
                    </TableCell>
                    <TableCell>
                      <GrowthIndicator
                        value={item.view_growth}
                        label="views"
                      />
                    </TableCell>
                    <TableCell>
                      <GrowthIndicator
                        value={item.like_growth}
                        label="likes"
                      />
                    </TableCell>
                    <TableCell className="hidden sm:table-cell">
                      <GrowthIndicator
                        value={item.comment_growth}
                        label="comments"
                      />
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </div>

          {/* Pagination */}
          {totalPages > 1 && (
            <div className="flex items-center justify-between">
              <p className="text-sm text-muted-foreground">
                Page {page} of {totalPages}
              </p>
              <div className="flex gap-2">
                <Button
                  variant="outline"
                  size="sm"
                  disabled={page <= 1}
                  onClick={() => setPage((p) => p - 1)}
                >
                  <ChevronLeft className="h-4 w-4" />
                  Previous
                </Button>
                <Button
                  variant="outline"
                  size="sm"
                  disabled={page >= totalPages}
                  onClick={() => setPage((p) => p + 1)}
                >
                  Next
                  <ChevronRight className="h-4 w-4" />
                </Button>
              </div>
            </div>
          )}
        </>
      )}
    </div>
  );
}

export default function GrowthPage() {
  return (
    <ErrorBoundary>
      <GrowthContent />
    </ErrorBoundary>
  );
}

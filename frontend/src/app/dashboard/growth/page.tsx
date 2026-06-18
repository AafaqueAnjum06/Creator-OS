"use client";

import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { getGrowth } from "@/services/dashboard.service";
import { getApiError } from "@/lib/api";
import { PageHeader } from "@/components/page-header";
import { EmptyState } from "@/components/empty-state";
import { ErrorBoundary } from "@/components/error-boundary";
import { SkeletonTable } from "@/components/skeleton-card";
import { Button } from "@/components/ui/button";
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
} from "lucide-react";
import type { GrowthItem } from "@/types/api";

function GrowthIndicator({ value, label }: { value: number; label: string }) {
  const isPositive = value >= 0;
  const absValue = Math.abs(value);
  const barWidth = Math.min(absValue / 100, 1) * 100; // Normalize to 100 max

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
  const [page, setPage] = useState(1);
  const pageSize = 20;

  const {
    data,
    isLoading,
    isError,
    error,
    refetch,
  } = useQuery({
    queryKey: ["growth", page],
    queryFn: () => getGrowth(page, pageSize),
    staleTime: 30 * 1000,
  });

  const totalPages = data ? Math.ceil(data.total / pageSize) : 0;

  return (
    <div className="space-y-6">
      <PageHeader
        title="Growth"
        description="Track changes between sync cycles"
      />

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
          description="Growth data requires at least 2 analytics syncs. Sync your analytics to start tracking growth between cycles."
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

"use client";

import { useQuery } from "@tanstack/react-query";
import { getOverview, isOverviewData } from "@/services/dashboard.service";
import { connectChannel } from "@/services/youtube.service";
import { getApiError } from "@/lib/api";
import { PageHeader } from "@/components/page-header";
import { OverviewCards } from "@/features/dashboard/overview-cards";
import { ChannelHeader } from "@/features/dashboard/channel-header";
import { TopVideoCard } from "@/features/dashboard/top-video-card";
import { EngagementSummary } from "@/features/dashboard/engagement-summary";
import { SkeletonCard } from "@/components/skeleton-card";
import { EmptyState } from "@/components/empty-state";
import { ErrorBoundary } from "@/components/error-boundary";
import { toast } from "sonner";
import { Video, AlertCircle } from "lucide-react";

function DashboardContent() {
  const {
    data,
    isLoading,
    isError,
    error,
    refetch,
  } = useQuery({
    queryKey: ["dashboard", "overview"],
    queryFn: getOverview,
    staleTime: 30 * 1000,
  });

  if (isLoading) {
    return (
      <div className="space-y-8">
        <SkeletonCard lines={2} />
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {Array.from({ length: 4 }).map((_, i) => (
            <SkeletonCard key={i} lines={0} />
          ))}
        </div>
        <SkeletonCard lines={4} />
      </div>
    );
  }

  if (isError) {
    return (
      <EmptyState
        icon={AlertCircle}
        title="Failed to load dashboard"
        description={getApiError(error)}
        action={{ label: "Retry", onClick: () => refetch() }}
      />
    );
  }

  if (!data) return null;

  // No channel connected
  if (!isOverviewData(data)) {
    return (
      <EmptyState
        icon={Video}
        title="No channel connected"
        description="Connect your YouTube channel to start tracking your analytics. Click the button below to authorize access."
        action={{
          label: "Connect Channel",
          onClick: async () => {
            try {
              const result = await connectChannel();
              toast.success("Channel connected", {
                description: `Connected to ${result.title}`,
              });
              refetch();
            } catch (err) {
              toast.error("Failed to connect channel", {
                description: getApiError(err),
              });
            }
          },
        }}
      />
    );
  }

  return (
    <div className="space-y-8">
      <PageHeader
        title="Dashboard"
        description={`Welcome back! Here's your channel overview.`}
      />

      <ChannelHeader data={data} />

      <OverviewCards data={data} />

      <div className="grid gap-6 lg:grid-cols-2">
        <EngagementSummary totals={data.totals} />
        {data.top_video ? (
          <TopVideoCard video={data.top_video} />
        ) : (
          <div className="flex min-h-[200px] items-center justify-center rounded-xl border border-border bg-card p-6">
            <p className="text-sm text-muted-foreground">
              No top video data yet. Sync your videos to get started.
            </p>
          </div>
        )}
      </div>
    </div>
  );
}

export default function DashboardPage() {
  return (
    <ErrorBoundary>
      <DashboardContent />
    </ErrorBoundary>
  );
}

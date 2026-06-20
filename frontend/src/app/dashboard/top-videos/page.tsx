"use client";

import { useQuery } from "@tanstack/react-query";
import { getTopVideos } from "@/services/dashboard.service";
import { getApiError } from "@/lib/api";
import { PageHeader } from "@/components/page-header";
import { EmptyState } from "@/components/empty-state";
import { ErrorBoundary } from "@/components/error-boundary";
import { SkeletonCard } from "@/components/skeleton-card";
import { Card, CardContent } from "@/components/ui/card";
import {
  Trophy,
  Eye,
  ThumbsUp,
  MessageSquare,
  Medal,
  AlertCircle,
} from "lucide-react";
import type { TopVideoItem } from "@/types/api";

function RankBadge({ rank }: { rank: number }) {
  if (rank === 1) {
    return (
      <div className="flex h-8 w-8 items-center justify-center rounded-full bg-amber-500/20">
        <Medal className="h-4 w-4 text-amber-400" />
      </div>
    );
  }
  if (rank === 2) {
    return (
      <div className="flex h-8 w-8 items-center justify-center rounded-full bg-zinc-400/20">
        <span className="text-sm font-bold text-zinc-300">2</span>
      </div>
    );
  }
  if (rank === 3) {
    return (
      <div className="flex h-8 w-8 items-center justify-center rounded-full bg-orange-600/20">
        <span className="text-sm font-bold text-orange-400">3</span>
      </div>
    );
  }
  return (
    <div className="flex h-8 w-8 items-center justify-center rounded-full bg-muted">
      <span className="text-sm font-bold text-muted-foreground">{rank}</span>
    </div>
  );
}

function TopVideoCard({
  video,
  rank,
}: {
  video: TopVideoItem;
  rank: number;
}) {
  return (
    <Card className="transition-all hover:shadow-lg hover:shadow-primary/5">
      <CardContent className="p-6">
        <div className="mb-4 flex items-start justify-between">
          <RankBadge rank={rank} />
          <span className="text-xs font-medium text-muted-foreground">
            #{rank}
          </span>
        </div>
        <h3 className="mb-4 line-clamp-2 text-sm font-semibold text-foreground">
          {video.title}
        </h3>
        <div className="flex flex-wrap gap-3">
          <div className="flex items-center gap-1.5 text-xs text-muted-foreground">
            <Eye className="h-3 w-3" />
            <span>{video.views.toLocaleString()}</span>
          </div>
          <div className="flex items-center gap-1.5 text-xs text-muted-foreground">
            <ThumbsUp className="h-3 w-3" />
            <span>{video.likes.toLocaleString()}</span>
          </div>
          <div className="flex items-center gap-1.5 text-xs text-muted-foreground">
            <MessageSquare className="h-3 w-3" />
            <span>{video.comments.toLocaleString()}</span>
          </div>
        </div>
      </CardContent>
    </Card>
  );
}

function TopVideosContent() {
  const {
    data,
    isLoading,
    isError,
    error,
    refetch,
  } = useQuery({
    queryKey: ["top-videos"],
    queryFn: getTopVideos,
    staleTime: 30 * 1000,
  });

  return (
    <div className="space-y-6">
      <PageHeader
        title="Top Videos"
        description="Your best performing content ranked by views"
      />

      {isLoading && (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {Array.from({ length: 6 }).map((_, i) => (
            <SkeletonCard key={i} lines={2} />
          ))}
        </div>
      )}

      {isError && (
        <EmptyState
          icon={AlertCircle}
          title="Failed to load top videos"
          description={getApiError(error)}
          action={{ label: "Retry", onClick: () => refetch() }}
        />
      )}

      {!isLoading && !isError && data && data.length === 0 && (
        <EmptyState
          icon={Trophy}
          title="No top videos yet"
          description="Sync your videos and analytics to see your top performing content ranked here."
        />
      )}

      {!isLoading && !isError && data && data.length > 0 && (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {data.map((video: TopVideoItem, index: number) => (
            <TopVideoCard
              key={video.title}
              video={video}
              rank={index + 1}
            />
          ))}
        </div>
      )}
    </div>
  );
}

export default function TopVideosPage() {
  return (
    <ErrorBoundary>
      <TopVideosContent />
    </ErrorBoundary>
  );
}

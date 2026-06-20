"use client";

import { useState, useEffect } from "react";
import { useQuery } from "@tanstack/react-query";
import { getVideos } from "@/services/dashboard.service";
import { getApiError } from "@/lib/api";
import { PageHeader } from "@/components/page-header";
import { EmptyState } from "@/components/empty-state";
import { ErrorBoundary } from "@/components/error-boundary";
import { SkeletonTable } from "@/components/skeleton-card";
import { Input } from "@/components/ui/input";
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
  Video,
  Search,
  ChevronLeft,
  ChevronRight,
  Eye,
  ThumbsUp,
  MessageSquare,
  AlertCircle,
} from "lucide-react";
import type { VideoItem } from "@/types/api";

function VideoThumbnail({ videoId }: { videoId: string }) {
  const [imgError, setImgError] = useState(false);
  const url = `https://img.youtube.com/vi/${videoId}/mqdefault.jpg`;

  if (imgError) {
    return (
      <div className="flex h-[68px] w-[120px] shrink-0 items-center justify-center rounded-lg bg-muted">
        <Video className="h-5 w-5 text-muted-foreground" />
      </div>
    );
  }

  return (
    <img
      src={url}
      alt="Video thumbnail"
      className="h-[68px] w-[120px] shrink-0 rounded-lg object-cover"
      loading="lazy"
      onError={() => setImgError(true)}
    />
  );
}

function VideosContent() {
  const [page, setPage] = useState(1);
  const [search, setSearch] = useState("");
  const [debouncedSearch, setDebouncedSearch] = useState("");
  const pageSize = 20;

  useEffect(() => {
    const timer = setTimeout(() => {
      setDebouncedSearch(search);
      setPage(1);
    }, 300);
    return () => clearTimeout(timer);
  }, [search]);

  const {
    data,
    isLoading,
    isError,
    error,
    refetch,
  } = useQuery({
    queryKey: ["videos", page, debouncedSearch],
    queryFn: () => getVideos(page, pageSize, debouncedSearch || undefined),
    staleTime: 30 * 1000,
  });

  const totalPages = data ? Math.ceil(data.total / pageSize) : 0;

  return (
    <div className="space-y-6">
      <PageHeader
        title="Videos"
        description={data ? `${data.total} videos total` : undefined}
      />

      {/* Search */}
      <div className="relative max-w-md">
        <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
        <Input
          placeholder="Search videos..."
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          className="pl-10"
        />
      </div>

      {isLoading && <SkeletonTable rows={8} />}

      {isError && (
        <EmptyState
          icon={AlertCircle}
          title="Failed to load videos"
          description={getApiError(error)}
          action={{ label: "Retry", onClick: () => refetch() }}
        />
      )}

      {!isLoading && !isError && data && data.items.length === 0 && !search && (
        <EmptyState
          icon={Video}
          title="No videos found"
          description="Sync your channel to import your video library."
        />
      )}

      {!isLoading && !isError && data && data.items.length === 0 && search && (
        <div className="flex min-h-[200px] items-center justify-center rounded-xl border border-border bg-card">
          <p className="text-sm text-muted-foreground">
            No videos match &quot;{search}&quot;
          </p>
        </div>
      )}

      {!isLoading && !isError && data && data.items.length > 0 && (
        <>
          <div className="rounded-xl border border-border bg-card">
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead className="w-[140px]">Thumbnail</TableHead>
                  <TableHead>Title</TableHead>
                  <TableHead className="w-[100px] text-right">Views</TableHead>
                  <TableHead className="w-[100px] text-right">Likes</TableHead>
                  <TableHead className="w-[100px] text-right hidden sm:table-cell">
                    Comments
                  </TableHead>
                  <TableHead className="w-[110px] hidden md:table-cell">
                    Published
                  </TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {data.items.map((video: VideoItem) => (
                  <TableRow key={video.id}>
                    <TableCell>
                      <VideoThumbnail
                        videoId={video.youtube_video_id}
                      />
                    </TableCell>
                    <TableCell>
                      <p className="max-w-[300px] truncate text-sm font-medium text-foreground">
                        {video.title}
                      </p>
                    </TableCell>
                    <TableCell className="text-right text-sm text-muted-foreground">
                      {video.views.toLocaleString()}
                    </TableCell>
                    <TableCell className="text-right text-sm text-muted-foreground">
                      {video.likes.toLocaleString()}
                    </TableCell>
                    <TableCell className="text-right text-sm text-muted-foreground hidden sm:table-cell">
                      {video.comments.toLocaleString()}
                    </TableCell>
                    <TableCell className="text-sm text-muted-foreground hidden md:table-cell">
                      {new Date(video.published_at).toLocaleDateString(
                        "en-US",
                        { month: "short", day: "numeric", year: "numeric" }
                      )}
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

export default function VideosPage() {
  return (
    <ErrorBoundary>
      <VideosContent />
    </ErrorBoundary>
  );
}

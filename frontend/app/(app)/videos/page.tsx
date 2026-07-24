'use client';

import { Loader2, Video, Search, Eye, ThumbsUp, MessageSquare, RefreshCw, ExternalLink } from 'lucide-react';
import Link from 'next/link';
import { useState, useMemo } from 'react';

import ThumbnailWithFallback from '@/components/ui/ThumbnailWithFallback';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { useDashboardVideos, useSyncYouTubeVideos } from '@/lib/hooks/useCreatorData';
import { usePageView } from '@/lib/hooks/usePageView';
import { useAppStore } from '@/lib/store/useAppStore';


export default function VideosPage() {
  usePageView('videos_viewed');
  const [searchQuery, setSearchQuery] = useState('');
  const [sortBy, setSortBy] = useState<'views' | 'likes' | 'date'>('views');
  const { videosPage, setVideosPage } = useAppStore();
  const pageSize = 20;
  const { data: videoData, isLoading: loading, error } = useDashboardVideos({ page: videosPage, page_size: pageSize });
  const syncMutation = useSyncYouTubeVideos();

  const videos = useMemo(() => videoData?.items || [], [videoData]);

  const avgMetrics = useMemo(() => {
    if (videos.length === 0) {return { views: 0, likes: 0, comments: 0, engagementRate: 0 };}
    const totalViews = videos.reduce((s, v) => s + (v.views || 0), 0);
    const totalLikes = videos.reduce((s, v) => s + (v.likes || 0), 0);
    const totalComments = videos.reduce((s, v) => s + (v.comments || 0), 0);
    return {
      views: totalViews / videos.length,
      likes: totalLikes / videos.length,
      comments: totalComments / videos.length,
      engagementRate: totalViews > 0 ? ((totalLikes + totalComments) / totalViews) * 100 : 0,
    };
  }, [videos]);

  function getPerformanceBadge(video: { views?: number; likes?: number; comments?: number }): { label: string; variant: 'default' | 'secondary' | 'outline' | 'destructive' } | null {
    if (!video.views || avgMetrics.views === 0) {return null;}
    const viewRatio = video.views / avgMetrics.views;
    const videoEngagement = video.views > 0 ? ((video.likes || 0) + (video.comments || 0)) / video.views * 100 : 0;
    if (viewRatio > 1.5 && videoEngagement > avgMetrics.engagementRate) {return { label: 'Top Performer', variant: 'default' };}
    if (viewRatio > 1.2) {return { label: 'Above Average', variant: 'secondary' };}
    if (viewRatio < 0.5) {return { label: 'Underperforming', variant: 'destructive' };}
    return null;
  }

  const filteredVideos = useMemo(() => {
    const result = searchQuery
      ? videos.filter((v) => v.title.toLowerCase().includes(searchQuery.toLowerCase()))
      : [...videos];

    result.sort((a, b) => {
      switch (sortBy) {
        case 'views': return (b.views || 0) - (a.views || 0);
        case 'likes': return (b.likes || 0) - (a.likes || 0);
        case 'date': return new Date(b.published_at || 0).getTime() - new Date(a.published_at || 0).getTime();
        default: return 0;
      }
    });

    return result;
  }, [videos, searchQuery, sortBy]);

  if (error) {
    return (
      <div data-testid="error-card" className="space-y-6">
        <div className="flex items-center gap-3">
          <Video className="w-8 h-8 text-primary" />
          <h1 className="text-3xl font-bold">Videos</h1>
        </div>
        <div className="bg-destructive/10 border border-destructive/20 rounded-lg p-6">
          <p className="text-sm text-destructive">Failed to load videos. Please try again.</p>
        </div>
      </div>
    );
  }

  const isEmpty = !loading && videos.length === 0;
  const noSearchResults = !loading && videos.length > 0 && filteredVideos.length === 0;

  return (
    <div className="space-y-6">
      <div className="flex items-center gap-3">
        <Video className="w-8 h-8 text-primary" />
        <h1 className="text-3xl font-bold">Videos</h1>
      </div>
      <p className="text-muted-foreground">Browse and analyze your published videos.</p>

      {!isEmpty && (
        <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
          <div className="relative flex-1 sm:max-w-xs">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-muted-foreground" />
            <Input
              data-testid="video-search"
              placeholder="Search videos..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="pl-10"
            />
          </div>
          <div className="flex gap-2">
            {(['views', 'likes', 'date'] as const).map((sort) => (
              <Button key={sort} data-testid="video-sort" variant={sortBy === sort ? 'default' : 'outline'} size="sm" onClick={() => setSortBy(sort)} className="capitalize">
                {sort}
              </Button>
            ))}
          </div>
        </div>
      )}

      {noSearchResults ? (
        <div className="bg-muted/30 border border-dashed border-muted-foreground/20 rounded-lg p-12 text-center">
          <Search className="w-12 h-12 text-muted-foreground/40 mx-auto mb-4" />
          <h3 className="font-semibold text-lg mb-2">No videos match &ldquo;{searchQuery}&rdquo;</h3>
          <p className="text-sm text-muted-foreground">Try a different search term or clear the search.</p>
        </div>
      ) : isEmpty ? (
        <div data-testid="empty-state" className="bg-muted/30 border border-dashed border-muted-foreground/20 rounded-lg p-12 text-center">
          <Video className="w-12 h-12 text-muted-foreground/40 mx-auto mb-4" />
          <h3 className="font-semibold text-lg mb-2">No videos yet</h3>
          <p className="text-sm text-muted-foreground mb-4">Sync your YouTube channel to see videos here.</p>
          <Button
            size="sm"
            className="gap-2"
            onClick={() => syncMutation.mutate()}
            disabled={syncMutation.isPending}
          >
            <RefreshCw className={`w-4 h-4 ${syncMutation.isPending ? 'animate-spin' : ''}`} />
            {syncMutation.isPending ? 'Syncing...' : 'Sync Now'}
          </Button>
        </div>
      ) : (
        <div className="grid gap-4">
          {loading && (
            <div data-testid="loading" className="flex items-center justify-center py-12 gap-3">
              <Loader2 className="w-5 h-5 animate-spin text-muted-foreground" />
              <span className="text-muted-foreground">Loading videos...</span>
            </div>
          )}

          {!loading && filteredVideos.map((video) => {
            const badge = getPerformanceBadge(video);
            return (
              <Link key={video.id} href={`/videos/${video.id}`} className="block">
                <div data-testid="video-card" className="bg-card border border-border rounded-lg p-4 hover:border-primary/50 transition-colors cursor-pointer">
                  <div className="flex gap-4">
                    <ThumbnailWithFallback src={video.thumbnail_url} alt={video.title} />
                    <div className="flex-1 min-w-0">
                      <div className="flex items-center gap-2 mb-2">
                        <h3 className="font-semibold line-clamp-2 flex-1">{video.title}</h3>
                        {badge && <Badge variant={badge.variant} className="shrink-0">{badge.label}</Badge>}
                        <button
                          onClick={(e) => {
                            e.preventDefault();
                            e.stopPropagation();
                            window.open(`https://youtube.com/watch?v=${video.youtube_video_id}`, '_blank', 'noopener,noreferrer');
                          }}
                          className="p-1.5 rounded-md text-muted-foreground hover:text-foreground hover:bg-muted transition-colors shrink-0"
                          aria-label="Open on YouTube"
                          title="Open on YouTube"
                        >
                          <ExternalLink className="w-4 h-4" />
                        </button>
                      </div>
                      <div className="flex flex-wrap gap-4 text-sm text-muted-foreground">
                        <span className="flex items-center gap-1"><Eye className="w-4 h-4" />{video.views?.toLocaleString() || '—'}</span>
                        <span className="flex items-center gap-1"><ThumbsUp className="w-4 h-4" />{video.likes?.toLocaleString() || '—'}</span>
                        <span className="flex items-center gap-1"><MessageSquare className="w-4 h-4" />{video.comments?.toLocaleString() || '—'}</span>
                        {video.published_at && <span>{new Date(video.published_at).toLocaleDateString()}</span>}
                      </div>
                    </div>
                  </div>
                </div>
              </Link>
            );
          })}

          {videoData && videoData.total > pageSize && (
            <div className="flex items-center justify-between pt-2">
              <p className="text-xs text-muted-foreground">
                Showing {Math.min((videosPage - 1) * pageSize + 1, videoData.total)}–{Math.min(videosPage * pageSize, videoData.total)} of {videoData.total}
              </p>
              <div className="flex gap-1">
                <button
                  onClick={() => setVideosPage(Math.max(1, videosPage - 1))}
                  disabled={videosPage <= 1}
                  className="px-3 py-1.5 text-xs font-medium rounded-md border border-border bg-card text-foreground hover:bg-muted transition-colors disabled:opacity-40 disabled:pointer-events-none"
                >
                  Previous
                </button>
                <button
                  onClick={() => setVideosPage(videosPage + 1)}
                  disabled={videosPage * pageSize >= videoData.total}
                  className="px-3 py-1.5 text-xs font-medium rounded-md border border-border bg-card text-foreground hover:bg-muted transition-colors disabled:opacity-40 disabled:pointer-events-none"
                >
                  Next
                </button>
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}



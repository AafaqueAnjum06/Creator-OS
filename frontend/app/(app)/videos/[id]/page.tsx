'use client';

import {
  ArrowLeft, Eye, ThumbsUp, MessageSquare, CalendarDays, Clock,
  TrendingUp, TrendingDown, Minus, BarChart3, Target, Lightbulb, ExternalLink,
} from 'lucide-react';
import Link from 'next/link';
import { useParams } from 'next/navigation';
import { useMemo } from 'react';

import { DataCard } from '@/components/ui/DataCard';
import ThumbnailWithFallback from '@/components/ui/ThumbnailWithFallback';
import { Badge } from '@/components/ui/badge';
import { useDashboardVideos } from '@/lib/hooks/useCreatorData';
import { usePageView } from '@/lib/hooks/usePageView';

function formatNumber(n: number): string {
  if (n >= 1_000_000) {return `${(n / 1_000_000).toFixed(1)}M`;}
  if (n >= 1_000) {return `${(n / 1_000).toFixed(1)}K`;}
  return n.toLocaleString();
}

function getPerformanceLabel(ratio: number): { label: string; color: string; icon: typeof TrendingUp } {
  if (ratio > 1.5) {return { label: 'Top Performer', color: 'text-emerald-600 bg-emerald-500/10 border-emerald-500/20', icon: TrendingUp };}
  if (ratio > 1.2) {return { label: 'Above Average', color: 'text-blue-600 bg-blue-500/10 border-blue-500/20', icon: TrendingUp };}
  if (ratio > 0.8) {return { label: 'Average', color: 'text-amber-600 bg-amber-500/10 border-amber-500/20', icon: Minus };}
  if (ratio > 0.5) {return { label: 'Below Average', color: 'text-orange-600 bg-orange-500/10 border-orange-500/20', icon: TrendingDown };}
  return { label: 'Underperforming', color: 'text-red-600 bg-red-500/10 border-red-500/20', icon: TrendingDown };
}

export default function VideoDetailPage() {
  usePageView('video_detail_viewed');
  const params = useParams();
  const videoId = Number(params.id);

  const { data: videoData, isLoading, error } = useDashboardVideos({ page: 1, page_size: 50 });

  const video = useMemo(() => {
    if (!videoData?.items) {return null;}
    return videoData.items.find((v) => v.id === videoId);
  }, [videoData, videoId]);

  const avgViews = useMemo(() => {
    if (!videoData?.items || videoData.items.length === 0) {return 0;}
    return videoData.items.reduce((s, v) => s + (v.views || 0), 0) / videoData.items.length;
  }, [videoData]);

  const avgEngagementRate = useMemo(() => {
    if (!videoData?.items || videoData.items.length === 0) {return 0;}
    const totalViews = videoData.items.reduce((s, v) => s + (v.views || 0), 0);
    const totalEngagement = videoData.items.reduce((s, v) => s + (v.likes || 0) + (v.comments || 0), 0);
    return totalViews > 0 ? (totalEngagement / totalViews) * 100 : 0;
  }, [videoData]);

  if (isLoading) {
    return (
      <div className="space-y-6 animate-pulse">
        <div className="h-8 w-48 bg-muted rounded" />
        <div className="aspect-video bg-muted rounded-xl max-w-2xl" />
        <div className="h-6 w-96 bg-muted rounded" />
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
          {[1, 2, 3, 4].map((i) => <div key={i} className="h-24 bg-muted rounded-xl" />)}
        </div>
      </div>
    );
  }

  if (error || !video) {
    return (
      <div className="space-y-6">
        <Link href="/videos" className="inline-flex items-center gap-2 text-sm text-muted-foreground hover:text-foreground transition-colors">
          <ArrowLeft className="w-4 h-4" /> Back to Videos
        </Link>
        <div className="bg-destructive/10 border border-destructive/20 rounded-lg p-6">
          <h3 className="font-semibold text-destructive">Video not found</h3>
          <p className="text-sm text-muted-foreground mt-1">This video could not be loaded or does not exist.</p>
        </div>
      </div>
    );
  }

  const viewRatio = avgViews > 0 ? video.views / avgViews : 1;
  const engagementRate = video.views > 0 ? ((video.likes + video.comments) / video.views) * 100 : 0;
  const perf = getPerformanceLabel(viewRatio);
  const daysSincePublished = video.published_at
    ? Math.floor((Date.now() - new Date(video.published_at).getTime()) / 86400000)
    : null;
  const viewsPerDay = daysSincePublished && daysSincePublished > 0
    ? Math.round(video.views / daysSincePublished)
    : null;

  const insights: string[] = [];
  if (viewRatio > 1.3) {insights.push('This video significantly outperforms your channel average.');}
  if (viewRatio < 0.7) {insights.push('This video is underperforming compared to your channel average.');}
  if (engagementRate > avgEngagementRate * 1.2) {insights.push('High engagement rate — viewers are actively interacting with this content.');}
  if (engagementRate < avgEngagementRate * 0.7) {insights.push('Low engagement rate — consider a stronger call to action.');}
  if (daysSincePublished && daysSincePublished < 7) {insights.push('Recently published — performance may still be stabilizing.');}
  if (video.likes > 0 && video.comments > 0 && (video.comments / video.likes) > 0.3) {insights.push('Strong comment-to-like ratio — this video is driving discussion.');}

  return (
    <div className="space-y-6 animate-in fade-in duration-300">
      <Link href="/videos" className="inline-flex items-center gap-2 text-sm text-muted-foreground hover:text-foreground transition-colors">
        <ArrowLeft className="w-4 h-4" /> Back to Videos
      </Link>

      <div className="flex flex-col lg:flex-row gap-6">
        <div className="w-full lg:w-96 flex-shrink-0">
          <ThumbnailWithFallback
            src={video.thumbnail_url}
            alt={video.title}
            width={384}
            height={216}
            className="w-full aspect-video rounded-xl object-cover"
            containerClassName="w-full aspect-video rounded-xl bg-muted flex items-center justify-center"
            icon="film"
          />
        </div>

        <div className="flex-1 min-w-0 space-y-4">
          <div className="flex items-start gap-3">
            <h1 className="text-2xl font-bold text-foreground">{video.title}</h1>
            <Badge className={`shrink-0 ${perf.color}`}>
              <perf.icon className="w-3 h-3 mr-1" />
              {perf.label}
            </Badge>
            <button
              onClick={() => window.open(`https://youtube.com/watch?v=${video.youtube_video_id}`, '_blank', 'noopener,noreferrer')}
              className="p-1.5 rounded-md text-muted-foreground hover:text-foreground hover:bg-muted transition-colors shrink-0 mt-0.5"
              aria-label="Open on YouTube"
              title="Open on YouTube"
            >
              <ExternalLink className="w-4 h-4" />
            </button>
          </div>

          <div className="flex flex-wrap gap-3">
            <div className="flex items-center gap-1.5 text-sm text-muted-foreground">
              <Eye className="w-4 h-4" />
              <span className="font-semibold text-foreground">{formatNumber(video.views)}</span>
              <span>views</span>
            </div>
            <div className="flex items-center gap-1.5 text-sm text-muted-foreground">
              <ThumbsUp className="w-4 h-4" />
              <span className="font-semibold text-foreground">{formatNumber(video.likes)}</span>
              <span>likes</span>
            </div>
            <div className="flex items-center gap-1.5 text-sm text-muted-foreground">
              <MessageSquare className="w-4 h-4" />
              <span className="font-semibold text-foreground">{formatNumber(video.comments)}</span>
              <span>comments</span>
            </div>
            {video.published_at && (
              <div className="flex items-center gap-1.5 text-sm text-muted-foreground">
                <CalendarDays className="w-4 h-4" />
                <span>{new Date(video.published_at).toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' })}</span>
              </div>
            )}
          </div>

          {insights.length > 0 && (
            <div className="bg-sidebar-primary/5 border border-sidebar-primary/10 rounded-lg p-4 space-y-2">
              <div className="flex items-center gap-2 text-sm font-semibold text-foreground">
                <Lightbulb className="w-4 h-4 text-sidebar-primary" />
                AI Insights
              </div>
              <ul className="space-y-1">
                {insights.map((insight, i) => (
                  <li key={i} className="text-sm text-muted-foreground flex items-start gap-2">
                    <span className="text-sidebar-primary mt-1">•</span>
                    <span>{insight}</span>
                  </li>
                ))}
              </ul>
            </div>
          )}
        </div>
      </div>

      <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
        <DataCard
          title="vs Channel Average"
          value={`${viewRatio > 1 ? '+' : ''}${((viewRatio - 1) * 100).toFixed(0)}%`}
          icon={<BarChart3 className="w-5 h-5" />}
          description={viewRatio >= 1 ? 'Above average' : 'Below average'}
        />
        <DataCard
          title="Engagement Rate"
          value={`${engagementRate.toFixed(1)}%`}
          icon={<Target className="w-5 h-5" />}
          description={engagementRate > avgEngagementRate ? 'Above channel avg' : 'Below channel avg'}
        />
        <DataCard
          title="Views per Day"
          value={viewsPerDay?.toLocaleString() || '—'}
          icon={<TrendingUp className="w-5 h-5" />}
          description={daysSincePublished ? `Over ${daysSincePublished} days` : 'N/A'}
        />
        <DataCard
          title="Published"
          value={daysSincePublished !== null ? `${daysSincePublished}d ago` : '—'}
          icon={<Clock className="w-5 h-5" />}
          description={video.published_at ? new Date(video.published_at).toLocaleDateString() : 'Unknown'}
        />
      </div>

      <div className="bg-card border border-border rounded-lg p-5 space-y-3">
        <h3 className="text-sm font-semibold text-foreground flex items-center gap-2">
          <Target className="w-4 h-4 text-sidebar-primary" />
          Performance Breakdown
        </h3>
        <div className="space-y-3">
          <div>
            <div className="flex items-center justify-between text-sm mb-1">
              <span className="text-muted-foreground">Views vs Average</span>
              <span className={viewRatio >= 1 ? 'text-emerald-600 font-semibold' : 'text-red-500 font-semibold'}>
                {viewRatio > 1 ? '+' : ''}{((viewRatio - 1) * 100).toFixed(0)}%
              </span>
            </div>
            <div className="h-2 bg-secondary rounded-full overflow-hidden">
              <div
                className={`h-full rounded-full transition-all ${viewRatio >= 1 ? 'bg-emerald-500' : 'bg-red-500'}`}
                style={{ width: `${Math.min(viewRatio * 50, 100)}%` }}
              />
            </div>
          </div>
          <div>
            <div className="flex items-center justify-between text-sm mb-1">
              <span className="text-muted-foreground">Engagement vs Average</span>
              <span className={engagementRate >= avgEngagementRate ? 'text-emerald-600 font-semibold' : 'text-amber-600 font-semibold'}>
                {engagementRate >= avgEngagementRate ? '+' : ''}{avgEngagementRate > 0 ? (((engagementRate - avgEngagementRate) / avgEngagementRate) * 100).toFixed(0) : '0'}%
              </span>
            </div>
            <div className="h-2 bg-secondary rounded-full overflow-hidden">
              <div
                className={`h-full rounded-full transition-all ${engagementRate >= avgEngagementRate ? 'bg-emerald-500' : 'bg-amber-500'}`}
                style={{ width: `${Math.min((engagementRate / (avgEngagementRate || 1)) * 50, 100)}%` }}
              />
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

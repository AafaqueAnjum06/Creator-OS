'use client';

import {
  Loader2, TrendingUp, AlertCircle, ArrowUp, ArrowDown, RefreshCw,
  Activity, Target, BrainCircuit,
} from 'lucide-react';

import DecisionScoreChart from '@/components/charts/DecisionScoreChart';
import ForecastChart from '@/components/charts/ForecastChart';
import ScenarioSimulator from '@/components/charts/ScenarioSimulator';
import TimelineIntelligence from '@/components/charts/TimelineIntelligence';
import TopicPerformanceTrends from '@/components/charts/TopicPerformanceTrends';
import { DataCard } from '@/components/ui/DataCard';
import {
  useDashboardGrowth, useDashboardGrowthAnalytics, useDashboardDailyAnalytics,
  useForecast, useForecastVelocity, useForecastDecisionScores, useForecastTimeline,
  useForecastTopicTrends,
} from '@/lib/hooks/useCreatorData';
import { usePageView } from '@/lib/hooks/usePageView';
import { useAppStore } from '@/lib/store/useAppStore';

const PERIODS = [
  { label: '7 days', value: 7 },
  { label: '14 days', value: 14 },
  { label: '30 days', value: 30 },
  { label: '90 days', value: 90 },
];

function formatVelocity(value: number | null | undefined): string {
  if (value === null || value === undefined) {
    return '—';
  }
  return `${value >= 0 ? '+' : ''}${value.toFixed(1)}%`;
}

function MetricCardSkeleton() {
  return (
    <div className="bg-card border border-border rounded-xl p-4 animate-pulse">
      <div className="flex items-center gap-2 mb-3">
        <div className="w-5 h-5 rounded bg-muted" />
        <div className="h-3 bg-muted rounded w-20" />
      </div>
      <div className="h-7 bg-muted rounded w-16 mb-1" />
      <div className="h-3 bg-muted rounded w-28" />
    </div>
  );
}

const MemoForecastChart = ForecastChart;
const MemoDecisionScoreChart = DecisionScoreChart;
const MemoScenarioSimulator = ScenarioSimulator;
const MemoTimelineIntelligence = TimelineIntelligence;
const MemoTopicPerformanceTrends = TopicPerformanceTrends;

export default function GrowthPage() {
  usePageView('growth_viewed');
  const { growthPeriod: period, setGrowthPeriod: setPeriod } = useAppStore();

  const { data: growthData, isLoading: loading, error } = useDashboardGrowth({ page: 1, page_size: 20 });
  const { data: analytics, isLoading: analyticsLoading } = useDashboardGrowthAnalytics({ days: period });
  const { data: dailyData, isLoading: dailyLoading } = useDashboardDailyAnalytics({ days: period });
  const { data: forecastData, isLoading: forecastLoading } = useForecast({ days: period });
  const { data: velocityData, isLoading: velocityLoading } = useForecastVelocity({ days: period });
  const { data: decisionScores, isLoading: scoresLoading } = useForecastDecisionScores();
  const { data: timelineData, isLoading: timelineLoading } = useForecastTimeline({ days: period });
  const { data: topicTrends, isLoading: topicLoading } = useForecastTopicTrends();

  const growthItems = growthData?.items ?? [];
  const growthItemCount = growthItems.length;
  const currentPeriod = analytics?.current_period;
  const hasCurrentData = currentPeriod && (currentPeriod.views > 0 || currentPeriod.likes > 0 || currentPeriod.comments > 0);
  const hasValidComparison = analytics?.has_comparison !== false;
  const showAnalyticsCards = hasCurrentData && hasValidComparison;
  const showNoComparison = hasCurrentData && !hasValidComparison;
  const showEmpty = !loading && !analyticsLoading && growthItemCount === 0 && hasCurrentData === false;

  const histogramData = dailyData?.points?.map(p => ({
    date: p.date.slice(5),
    views: p.views,
    likes: p.likes,
    comments: p.comments,
    type: 'historical',
    period: 'daily',
    views_low: undefined,
    views_high: undefined,
  })) ?? [];

  const forecastPoints = (forecastData?.forecast as Array<{
    date: string; views: number; likes: number; comments: number; type: string; period: string;
    views_low?: number; views_high?: number; label?: string; confidence?: number;
  }>) ?? [];

  const velocity = velocityData as Record<string, unknown> | null;

  if (error) {
    return (
      <div data-testid="error-card" className="space-y-6">
        <div className="flex items-center gap-3">
          <TrendingUp aria-hidden="true" className="w-8 h-8 text-primary" />
          <h1 className="text-3xl font-bold">Growth</h1>
        </div>
        <div className="bg-destructive/10 border border-destructive/20 rounded-lg p-6 flex items-start gap-4">
          <AlertCircle aria-hidden="true" className="w-5 h-5 text-destructive flex-shrink-0 mt-1" />
          <div>
            <h3 className="font-semibold text-destructive">Failed to load growth data</h3>
            <p className="text-sm text-muted-foreground mt-1">{error instanceof Error ? error.message : 'Please try again'}</p>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-3">
          <TrendingUp aria-hidden="true" className="w-8 h-8 text-primary" />
          <h1 className="text-3xl font-bold">Growth</h1>
        </div>
        <div className="flex items-center gap-1 bg-muted rounded-lg p-0.5">
          {PERIODS.map(p => (
            <button
              key={p.value}
              onClick={() => setPeriod(p.value)}
              className={`px-3 py-1.5 text-xs font-medium rounded-md transition-colors ${
                period === p.value
                  ? 'bg-card text-foreground shadow-sm'
                  : 'text-muted-foreground hover:text-foreground'
              }`}
            >
              {p.label}
            </button>
          ))}
        </div>
      </div>
      <p className="text-muted-foreground -mt-4">Track channel growth and performance trends over time.</p>

      {/* AI-powered narrative summary */}
      {!loading && !analyticsLoading && !showEmpty && analytics && (
        <div className="bg-card border border-border rounded-xl p-5 animate-in fade-in slide-in-from-top-1 duration-500">
          <div className="flex items-center gap-2 mb-3">
            <BrainCircuit className="w-4 h-4 text-sidebar-primary" />
            <span className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">AI Growth Summary</span>
          </div>
          <p className="text-sm text-foreground leading-relaxed">
            {analytics.views_growth !== undefined && analytics.views_growth > 5
              ? `Views are up ${analytics.views_growth.toFixed(0)}% — strong momentum. `
              : analytics.views_growth !== undefined && analytics.views_growth < -5
                ? `Views declined ${Math.abs(analytics.views_growth).toFixed(0)}% — may need attention. `
                : `Views are stable. `}
            {analytics.likes_growth !== undefined && analytics.likes_growth > 5
              ? `Likes grew ${analytics.likes_growth.toFixed(0)}%, resonating well with your audience. `
              : analytics.likes_growth !== undefined && analytics.likes_growth < -5
                ? `Likes dropped ${Math.abs(analytics.likes_growth).toFixed(0)}%. `
                : `Engagement is consistent. `}
            {analytics.trend_direction === 'growing'
              ? 'Your channel is on an upward trajectory overall.'
              : analytics.trend_direction === 'declining'
                ? 'The trend is downward — consider revisiting your content strategy.'
                : 'Your channel is holding steady.'}
          </p>
          <div className="flex items-center gap-4 mt-2 pt-2 border-t border-border text-xs text-muted-foreground">
            <span className="flex items-center gap-1">
              <TrendingUp className="w-3.5 h-3.5" />
              Trend: <span className={analytics.trend_direction === 'growing' ? 'text-green-500 font-medium' : analytics.trend_direction === 'declining' ? 'text-red-500 font-medium' : 'font-medium'}>{analytics.trend_direction}</span>
            </span>
            {velocity && (velocity.assessment as string) && (
              <span className="flex items-center gap-1">
                <Activity className="w-3.5 h-3.5" />
                Velocity: <span className="font-medium capitalize">{velocity.assessment as string}</span>
              </span>
            )}
            <span className="flex items-center gap-1">
              Period: last {period}d
            </span>
          </div>
        </div>
      )}

      {showEmpty ? (
        <div data-testid="empty-state" className="bg-muted/30 border border-dashed border-muted-foreground/20 rounded-lg p-12 text-center">
          <RefreshCw aria-hidden="true" className="w-12 h-12 text-muted-foreground/40 mx-auto mb-4" />
          <h3 className="font-semibold text-lg mb-2">No growth data yet</h3>
          <p className="text-sm text-muted-foreground max-w-md mx-auto">
            Growth metrics are calculated from analytics snapshots taken over time.
            Connect your YouTube channel and sync your analytics data to see growth trends.
          </p>
        </div>
      ) : (
        <>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3">
            {analyticsLoading || velocityLoading ? (
              Array.from({ length: 5 }).map((_, i) => <MetricCardSkeleton key={i} />)
            ) : showNoComparison ? (
              <>
                <DataCard title="Views Growth" isEmpty description="Needs 2 snapshots" />
                <DataCard title="Likes Growth" isEmpty description="Needs 2 snapshots" />
                <DataCard title="Comments Growth" isEmpty description="Needs 2 snapshots" />
                <DataCard title="Trend" value={analytics?.trend_direction ?? '—'} icon={<TrendingUp className="w-5 h-5" />} description="Direction" />
                <DataCard title="Velocity" isEmpty description="Needs more data" />
              </>
            ) : showAnalyticsCards ? (
              <>
                <DataCard
                  title="Views Growth"
                  value={`${analytics!.views_growth >= 0 ? '+' : ''}${analytics!.views_growth.toFixed(1)}%`}
                  icon={analytics!.views_growth >= 0 ? <ArrowUp className="w-5 h-5 text-green-500" /> : <ArrowDown className="w-5 h-5 text-red-500" />}
                  description={`vs previous ${period}d`}
                />
                <DataCard
                  title="Likes Growth"
                  value={`${analytics!.likes_growth >= 0 ? '+' : ''}${analytics!.likes_growth.toFixed(1)}%`}
                  icon={analytics!.likes_growth >= 0 ? <ArrowUp className="w-5 h-5 text-green-500" /> : <ArrowDown className="w-5 h-5 text-red-500" />}
                  description={`vs previous ${period}d`}
                />
                <DataCard
                  title="Comments Growth"
                  value={`${analytics!.comments_growth >= 0 ? '+' : ''}${analytics!.comments_growth.toFixed(1)}%`}
                  icon={analytics!.comments_growth >= 0 ? <ArrowUp className="w-5 h-5 text-green-500" /> : <ArrowDown className="w-5 h-5 text-red-500" />}
                  description={`vs previous ${period}d`}
                />
                <DataCard
                  title="Trend"
                  value={analytics!.trend_direction}
                  icon={<TrendingUp className="w-5 h-5" />}
                  description={`${((analytics?.confidence ?? 0) * 100).toFixed(0)}% confidence`}
                />
                <DataCard
                  title="Velocity"
                  value={formatVelocity(velocity?.momentum_pct as number | null)}
                  icon={<Activity className="w-5 h-5" />}
                  description={(velocity?.assessment as string) ?? 'Growth rate'}
                />
              </>
            ) : null}
          </div>

          <div className="grid grid-cols-1 gap-6">
            {forecastLoading || dailyLoading ? (
              <div className="rounded-xl border border-border bg-card p-4">
                <div className="animate-pulse space-y-4">
                  <div className="flex items-center gap-2">
                    <div className="h-4 w-4 bg-muted rounded" />
                    <div className="h-4 bg-muted rounded w-40" />
                  </div>
                  <div className="h-64 bg-muted/30 rounded flex items-end gap-1 p-4">
                    {[40, 65, 45, 80, 55, 70, 30, 85, 50, 60, 75, 42].map((h, i) => (
                      <div key={i} className="flex-1 bg-muted/40 rounded-t" style={{ height: `${h}%` }} />
                    ))}
                  </div>
                </div>
              </div>
            ) : (
              <MemoForecastChart historical={histogramData} forecast={forecastPoints} height={300} />
            )}
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            <div className="lg:col-span-2">
              {scoresLoading ? (
                <div className="rounded-xl border border-border bg-card p-4">
                  <div className="animate-pulse space-y-4">
                    <div className="flex items-center gap-2">
                      <div className="h-4 w-4 bg-muted rounded" />
                      <div className="h-4 bg-muted rounded w-40" />
                    </div>
                    <div className="h-64 bg-muted/30 rounded flex items-end gap-3 p-4">
                      {[55, 70, 45, 85, 60].map((h, i) => (
                        <div key={i} className="flex-1 bg-muted/40 rounded-t" style={{ height: `${h}%` }} />
                      ))}
                    </div>
                  </div>
                </div>
              ) : (
                <MemoDecisionScoreChart scores={(decisionScores as { name: string; key: string; score: number; explanation: string }[]) ?? []} />
              )}
            </div>
            <div>
              <MemoScenarioSimulator />
            </div>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <div>
              {timelineLoading ? (
                <div className="rounded-xl border border-border bg-card p-4">
                  <div className="animate-pulse space-y-4">
                    <div className="flex items-center gap-2">
                      <div className="h-4 w-4 bg-muted rounded" />
                      <div className="h-4 bg-muted rounded w-36" />
                    </div>
                    <div className="space-y-3">
                      {[1, 2, 3].map((i) => (
                        <div key={i} className="flex items-start gap-3">
                          <div className="w-2 h-2 rounded-full bg-muted mt-1.5" />
                          <div className="flex-1 space-y-1.5">
                            <div className="h-3 bg-muted rounded w-3/4" />
                            <div className="h-2 bg-muted rounded w-1/2" />
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                </div>
              ) : (
                <MemoTimelineIntelligence events={(timelineData as Array<{
                  date: string; type: string; title: string; description: string;
                  metrics?: Record<string, number | string>; impact?: string;
                }>) ?? []} />
              )}
            </div>
            <div className="space-y-4">
              {velocity && (
                <div className="rounded-xl border border-border bg-card p-5">
                  <div className="flex items-center gap-2 mb-3">
                    <Activity className="w-4 h-4 text-sidebar-primary" />
                    <h3 className="text-sm font-semibold text-foreground">Growth Velocity</h3>
                  </div>
                  <div className="grid grid-cols-2 gap-3">
                    <div className="p-3 rounded-lg bg-muted/30">
                      <p className="text-xs text-muted-foreground">Momentum Score</p>
                      <p className="text-lg font-bold text-foreground">
                        {velocity.momentum_pct !== null && velocity.momentum_pct !== undefined
                          ? `${(velocity.momentum_pct as number) >= 0 ? '+' : ''}${(velocity.momentum_pct as number).toFixed(1)}%`
                          : '—'}
                      </p>
                    </div>
                    <div className="p-3 rounded-lg bg-muted/30">
                      <p className="text-xs text-muted-foreground">Direction</p>
                      <p className="text-lg font-bold text-foreground capitalize">
                        {(velocity.direction as string) ?? '—'}
                      </p>
                    </div>
                    <div className="p-3 rounded-lg bg-muted/30">
                      <p className="text-xs text-muted-foreground">Short-term Trend</p>
                      <p className="text-lg font-bold text-foreground">
                        {velocity.short_term_trend !== null && velocity.short_term_trend !== undefined
                          ? `${(velocity.short_term_trend as number) >= 0 ? '+' : ''}${(velocity.short_term_trend as number).toFixed(1)}%`
                          : '—'}
                      </p>
                    </div>
                    <div className="p-3 rounded-lg bg-muted/30">
                      <p className="text-xs text-muted-foreground">Assessment</p>
                      <p className="text-lg font-bold text-foreground capitalize">
                        {(velocity.assessment as string) ?? '—'}
                      </p>
                    </div>
                  </div>
                  <p className="text-xs text-muted-foreground mt-3">
                    {(velocity.explanation as string) ?? ''}
                  </p>
                </div>
              )}

              {analytics && (
                <div className="rounded-xl border border-border bg-card p-5">
                  <div className="flex items-center gap-2 mb-3">
                    <Target className="w-4 h-4 text-sidebar-primary" />
                    <h3 className="text-sm font-semibold text-foreground">Period Comparison</h3>
                  </div>
                  <div className="grid grid-cols-2 gap-3 text-xs">
                    <div className="p-3 rounded-lg bg-muted/30">
                      <p className="text-muted-foreground mb-1">Current views</p>
                      <p className="font-semibold text-foreground">{analytics.current_period.views.toLocaleString()}</p>
                    </div>
                    <div className="p-3 rounded-lg bg-muted/30">
                      <p className="text-muted-foreground mb-1">Previous views</p>
                      <p className="font-semibold text-foreground">{analytics.previous_period?.views?.toLocaleString() ?? '—'}</p>
                    </div>
                    <div className="p-3 rounded-lg bg-muted/30">
                      <p className="text-muted-foreground mb-1">Current uploads</p>
                      <p className="font-semibold text-foreground">{analytics.current_period.uploads}</p>
                    </div>
                    <div className="p-3 rounded-lg bg-muted/30">
                      <p className="text-muted-foreground mb-1">Status</p>
                      <p className="font-semibold text-foreground capitalize">{analytics.growth_status?.replace(/_/g, ' ')}</p>
                    </div>
                  </div>
                  {analytics.growth_explanation && (
                    <p className="text-xs text-muted-foreground mt-3 leading-relaxed">{analytics.growth_explanation}</p>
                  )}
                </div>
              )}
            </div>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <div>
              {topicLoading ? (
                <div className="rounded-xl border border-border bg-card p-4">
                  <div className="animate-pulse space-y-4">
                    <div className="flex items-center gap-2">
                      <div className="h-4 w-4 bg-muted rounded" />
                      <div className="h-4 bg-muted rounded w-40" />
                    </div>
                    <div className="space-y-2">
                      {['Topic A', 'Topic B', 'Topic C', 'Topic D'].map((t, i) => (
                        <div key={i} className="flex items-center gap-3">
                          <div className="h-3 bg-muted rounded w-20" />
                          <div className="flex-1 h-3 bg-muted/30 rounded-full overflow-hidden">
                            <div className="h-full bg-muted/50 rounded-full" style={{ width: `${[80, 60, 45, 30][i]}%` }} />
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                </div>
              ) : (
                <MemoTopicPerformanceTrends topics={(topicTrends as Array<{
                  topic: string; score: number; avg_views: number; vs_average: number; video_count: number;
                }>) ?? []} />
              )}
            </div>
          </div>

          {loading ? (
            <div data-testid="loading" className="flex items-center justify-center py-12 gap-3">
              <Loader2 aria-hidden="true" className="w-5 h-5 animate-spin text-muted-foreground" />
              <span className="text-muted-foreground">Loading growth data...</span>
            </div>
          ) : growthItemCount > 0 && (
            <div>
              <h2 className="text-xl font-semibold text-foreground mb-4">Video Growth</h2>
              <div className="grid gap-3">
                {growthItems.map((item, idx) => (
                  <div key={idx} data-testid="growth-video-card" className="bg-card border border-border rounded-lg p-4">
                    <h3 className="font-semibold text-sm mb-3 truncate">{item.title}</h3>
                    <div className="grid grid-cols-3 gap-3">
                      <div className="bg-muted/30 rounded p-2.5 text-center">
                        <div className="text-[10px] text-muted-foreground mb-0.5">Views Growth</div>
                        <div className="text-base font-bold text-primary">{item.view_growth >= 0 ? '+' : ''}{item.view_growth}</div>
                      </div>
                      <div className="bg-muted/30 rounded p-2.5 text-center">
                        <div className="text-[10px] text-muted-foreground mb-0.5">Likes Growth</div>
                        <div className="text-base font-bold text-primary">{item.like_growth >= 0 ? '+' : ''}{item.like_growth}</div>
                      </div>
                      <div className="bg-muted/30 rounded p-2.5 text-center">
                        <div className="text-[10px] text-muted-foreground mb-0.5">Comments Growth</div>
                        <div className="text-base font-bold text-primary">{item.comment_growth >= 0 ? '+' : ''}{item.comment_growth}</div>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </>
      )}
    </div>
  );
}

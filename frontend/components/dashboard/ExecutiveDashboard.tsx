'use client';

import {
  BrainCircuit, Clock, AlertCircle, RefreshCw,
  Activity, TrendingUp, Eye, ArrowUp, ChevronDown,
} from 'lucide-react';
import { useCallback, useEffect, useState } from 'react';

import { useExecutiveOverview, useCreatorScore } from '@/lib/hooks/useCreatorData';
import { useAppStore } from '@/lib/store/useAppStore';

import { EmptyStateCard, ErrorCard } from '../ui/DataCard';

import HealthScoreCard from './HealthScoreCard';
import MomentumIndicator from './MomentumIndicator';
import NextActionCard from './NextActionCard';
import OpportunityCard from './OpportunityCard';
import PredictionCard from './PredictionCard';
import RiskCard from './RiskCard';

function formatTimeAgo(dateStr: string | null): string {
  if (!dateStr) return '—';
  const diffMs = Date.now() - new Date(dateStr).getTime();
  const diffMins = Math.floor(diffMs / 60000);
  if (diffMins < 1) return 'Just now';
  if (diffMins < 60) return `${diffMins}m ago`;
  const diffHours = Math.floor(diffMins / 60);
  if (diffHours < 24) return `${diffHours}h ago`;
  return `${Math.floor(diffHours / 24)}d ago`;
}

export default function ExecutiveDashboard() {
  const { data: executive, isLoading, error } = useExecutiveOverview();
  const { data: scoreData, isLoading: scoreLoading, error: scoreError } = useCreatorScore();
  const { lastDashboardVisit, setLastDashboardVisit } = useAppStore();
  const [showDeepDive, setShowDeepDive] = useState(false);
  const [diveFilters, setDiveFilters] = useState<Record<string, boolean>>({
    predictions: true,
    opportunities: true,
    experiments: true,
    upload: true,
  });

  const toggleFilter = useCallback((key: string) => {
    setDiveFilters((prev) => ({ ...prev, [key]: !prev[key] }));
  }, []);

  useEffect(() => {
    setLastDashboardVisit();
  }, [setLastDashboardVisit]);

  function formatTimeSince(timestamp: number): string {
    const diffMs = Date.now() - timestamp;
    const diffMins = Math.floor(diffMs / 60000);
    if (diffMins < 1) return 'just now';
    if (diffMins < 60) return `${diffMins}m ago`;
    const diffHours = Math.floor(diffMins / 60);
    if (diffHours < 24) return `${diffHours}h ago`;
    return `${Math.floor(diffHours / 24)}d ago`;
  }

  if (isLoading) {
    return (
      <div className="space-y-6 animate-pulse">
        <div className="h-8 w-64 bg-muted rounded" />
        <div className="h-24 bg-muted rounded-lg" />
        <div className="h-32 bg-muted rounded-xl" />
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
          <div className="h-48 bg-muted rounded-xl" />
          <div className="h-48 bg-muted rounded-xl" />
          <div className="h-48 bg-muted rounded-xl" />
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <ErrorCard
        title="Failed to load executive overview"
        message={error instanceof Error ? error.message : 'An error occurred'}
      />
    );
  }

  if (!executive || executive.error === 'no_channel') {
    return (
      <EmptyStateCard
        title="No YouTube channel connected"
        description="Connect your YouTube channel to get AI-powered executive insights"
        action={
          <a
            href="/settings"
            className="inline-block px-4 py-2 bg-sidebar-primary text-sidebar-primary-foreground rounded-md hover:opacity-90 transition-opacity text-sm font-medium"
          >
            Go to Settings
          </a>
        }
      />
    );
  }

  const showPredictions = executive.predictions.next_upload.available ||
    executive.predictions.next_month.available ||
    executive.predictions.growth_trajectory.available;

  const deepDiveCount = [
    showPredictions,
    !!executive.top_opportunity,
    !!executive.top_risk,
    !!executive.best_experiment,
    !!executive.upload_recommendation,
  ].filter(Boolean).length;

  return (
    <div className="space-y-6 animate-in fade-in duration-500">
      {/* Channel Pulse strip */}
      <div className="bg-card border border-border rounded-xl p-4 animate-in fade-in slide-in-from-top-1 duration-500">
        <div className="flex items-center justify-between mb-3">
          <div className="flex items-center gap-3">
            <Activity className="w-5 h-5 text-sidebar-primary" />
            <span className="text-sm font-semibold text-foreground">Channel Pulse</span>
          </div>
          <div className="flex items-center gap-3 text-xs text-muted-foreground">
            <span className="flex items-center gap-1">
              <BrainCircuit className="w-3.5 h-3.5" />
              {Math.round(executive.confidence * 100)}% confidence
            </span>
            <span className="text-muted-foreground/30">|</span>
            <span className="flex items-center gap-1">
              <Clock className="w-3.5 h-3.5" />
              {formatTimeAgo(executive.channel?.last_intelligence_updated_at ?? null)}
            </span>
          </div>
        </div>
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
          <div>
            <p className="text-xs text-muted-foreground">Health Score</p>
            <p className="text-lg font-bold text-foreground">{scoreData ? `${Math.round(scoreData.score)}` : '—'}</p>
          </div>
          <div>
            <p className="text-xs text-muted-foreground">Momentum</p>
            <p className="text-lg font-bold text-foreground">
              {executive.momentum ? `${(executive.momentum.score * 100).toFixed(0)}` : '—'}
              <span className="text-xs font-normal text-muted-foreground">/100</span>
            </p>
          </div>
          <div>
            <p className="text-xs text-muted-foreground">Subscribers</p>
            <p className="text-lg font-bold text-foreground">{executive.channel?.subscribers?.toLocaleString() || '—'}</p>
          </div>
          <div>
            <p className="text-xs text-muted-foreground">Status</p>
            <p className="text-lg font-bold text-foreground capitalize">
              {executive.momentum?.direction === 'accelerating' ? 'Growing' :
               executive.momentum?.direction === 'declining' ? 'Declining' : 'Stable'}
            </p>
          </div>
        </div>
        {lastDashboardVisit && (
          <div className="mt-3 pt-3 border-t border-border flex items-center gap-2 text-xs text-muted-foreground">
            <span>Welcome back</span>
            <span className="text-muted-foreground/50">·</span>
            <span>Last visit: {formatTimeSince(lastDashboardVisit)}</span>
            {executive?.channel?.last_intelligence_updated_at && (
              <>
                <span className="text-muted-foreground/50">·</span>
                <span>Data: {formatTimeAgo(executive.channel.last_intelligence_updated_at)}</span>
              </>
            )}
            <span className="text-muted-foreground/50">·</span>
            <a href="/creator-brain" className="text-sidebar-primary hover:underline font-medium">View insights</a>
          </div>
        )}
      </div>

      {/* Section 1: What To Do Next (Hero) */}
      <div className="animate-in fade-in slide-in-from-bottom-1 duration-500">
        {executive.what_to_do_next && (
          <NextActionCard action={executive.what_to_do_next} confidence={executive.confidence} />
        )}
      </div>

      {/* Urgency items (growth blocker + content decay) */}
      {(executive.growth_blocker || executive.content_decay?.active) && (
        <div className="space-y-3 animate-in fade-in slide-in-from-bottom-1 duration-500 delay-75">
          {executive.growth_blocker && (
            <div className="rounded-lg border border-amber-500/20 bg-amber-500/5 p-4">
              <div className="flex items-start gap-3">
                <AlertCircle className="w-5 h-5 text-amber-500 flex-shrink-0 mt-0.5" />
                <div className="flex-1">
                  <p className="text-sm font-semibold text-foreground">Growth blocker</p>
                  <p className="text-sm text-muted-foreground">{executive.growth_blocker.title}</p>
                  <p className="text-xs text-amber-600 font-medium mt-0.5">Impact: {executive.growth_blocker.impact}</p>
                </div>
              </div>
            </div>
          )}
          {executive.content_decay?.active && (
            <div className={`rounded-lg border p-4 ${executive.content_decay.severity === 'high' ? 'border-red-500/20 bg-red-500/5' : 'border-amber-500/20 bg-amber-500/5'}`}>
              <div className="flex items-start gap-3">
                <AlertCircle className={`w-5 h-5 flex-shrink-0 mt-0.5 ${executive.content_decay.severity === 'high' ? 'text-red-500' : 'text-amber-500'}`} />
                <div className="flex-1">
                  <p className="text-sm font-semibold text-foreground">Content decay</p>
                  <p className="text-xs text-muted-foreground">{executive.content_decay.advice}</p>
                </div>
              </div>
            </div>
          )}
        </div>
      )}

      {/* Section 2: Channel Health */}
      <div className="grid grid-cols-1 lg:grid-cols-4 gap-4 animate-in fade-in slide-in-from-bottom-1 duration-500 delay-100">
        <div className="lg:col-span-1">
          <HealthScoreCard score={scoreData} isLoading={scoreLoading} error={scoreError} compact />
        </div>
        <div className="lg:col-span-1">
          {executive.momentum && <MomentumIndicator momentum={executive.momentum} />}
        </div>
        <div className="lg:col-span-2">
          <div className="rounded-lg border border-border bg-card p-5 h-full">
            <h3 className="text-xs font-semibold text-muted-foreground uppercase tracking-wider mb-3">Quick Metrics</h3>
            <div className="grid grid-cols-2 gap-4">
              <div>
                <p className="text-xs text-muted-foreground">Total Views</p>
                <p className="text-lg font-bold text-foreground">{executive.channel?.views?.toLocaleString() || '—'}</p>
              </div>
              <div>
                <p className="text-xs text-muted-foreground">Total Videos</p>
                <p className="text-lg font-bold text-foreground">{executive.channel?.videos?.toLocaleString() || '—'}</p>
              </div>
              <div>
                <p className="text-xs text-muted-foreground">Avg Views/Video</p>
                <p className="text-lg font-bold text-foreground">
                  {executive.channel?.views && executive.channel?.videos
                    ? Math.round(executive.channel.views / executive.channel.videos).toLocaleString()
                    : '—'}
                </p>
              </div>
              <div>
                <p className="text-xs text-muted-foreground">Next Update</p>
                <p className="text-lg font-bold text-foreground">24h</p>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Section 3: Deep Dive (collapsible) */}
      {deepDiveCount > 0 && (
        <div className="animate-in fade-in slide-in-from-bottom-1 duration-500 delay-150">
          <button
            onClick={() => setShowDeepDive(!showDeepDive)}
            className="flex items-center justify-between w-full px-4 py-3 rounded-lg border border-border bg-card hover:bg-muted/50 transition-colors text-left"
          >
            <span className="text-sm font-semibold text-foreground">Deep Dive ({deepDiveCount} areas)</span>
            <ChevronDown className={`w-4 h-4 text-muted-foreground transition-transform duration-200 ${showDeepDive ? 'rotate-180' : ''}`} />
          </button>

          {showDeepDive && (
            <div className="mt-4 space-y-6">
              {/* Filter chips */}
              <div className="flex items-center gap-2 flex-wrap">
                {[
                  { key: 'predictions', label: 'Predictions' },
                  { key: 'opportunities', label: 'Opportunity & Risk' },
                  { key: 'experiments', label: 'Experiments' },
                  { key: 'upload', label: 'Upload' },
                ].map(({ key, label }) => (
                  <button
                    key={key}
                    onClick={() => toggleFilter(key)}
                    className={`text-xs px-3 py-1.5 rounded-full border transition-colors ${
                      diveFilters[key]
                        ? 'bg-sidebar-primary text-sidebar-primary-foreground border-sidebar-primary'
                        : 'bg-card text-muted-foreground border-border hover:border-sidebar-primary/50'
                    }`}
                  >
                    {label}
                  </button>
                ))}
              </div>

              {diveFilters.opportunities && (executive.top_opportunity || executive.top_risk) && (
                <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
                  {executive.top_opportunity && <OpportunityCard opportunity={executive.top_opportunity} />}
                  {executive.top_risk && <RiskCard risk={executive.top_risk} />}
                </div>
              )}

              {diveFilters.predictions && showPredictions && (
                <div>
                  <div className="flex items-center justify-between mb-3">
                    <h2 className="text-lg font-semibold text-foreground">Predictions</h2>
                    <a href="/growth" className="text-xs text-sidebar-primary hover:underline font-medium">Full charts &rarr;</a>
                  </div>
                  <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
                    <PredictionCard label="Next Upload" icon="eye" prediction={executive.predictions.next_upload} />
                    <PredictionCard label="Next 30 Days" icon="trending" prediction={executive.predictions.next_month} />
                    <PredictionCard label="Growth Trajectory" icon="users" prediction={executive.predictions.growth_trajectory} />
                  </div>
                </div>
              )}

              {diveFilters.experiments && executive.best_experiment && (
                <div className="rounded-lg border border-purple-500/20 bg-purple-500/5 p-4">
                  <span className="text-xs font-semibold uppercase tracking-wider text-purple-600">Recommended Experiment</span>
                  <p className="text-sm font-semibold text-foreground mt-1">{executive.best_experiment.title}</p>
                  <p className="text-xs text-muted-foreground mt-1">{executive.best_experiment.expected_impact}</p>
                  <div className="flex items-center gap-3 mt-2 text-xs text-muted-foreground">
                    <span>Difficulty: {executive.best_experiment.difficulty}</span>
                    <span>Priority: {(executive.best_experiment.priority_score * 100).toFixed(0)}/100</span>
                  </div>
                </div>
              )}

              {diveFilters.upload && executive.upload_recommendation && (
                <div className="rounded-lg border border-border/50 bg-card p-4">
                  <h3 className="text-sm font-semibold text-foreground mb-2">Upload Recommendation</h3>
                  <div className="flex items-center gap-2 mb-2 flex-wrap">
                    <span className="text-xs font-medium capitalize bg-sidebar-primary/10 text-sidebar-primary px-2 py-0.5 rounded">
                      {executive.upload_recommendation.recommendation.replace(/_/g, ' ')}
                    </span>
                    <span className="text-xs text-muted-foreground">{executive.upload_recommendation.current_frequency}</span>
                    {executive.upload_recommendation.best_upload_day && (
                      <span className="text-xs text-muted-foreground">Best day: {executive.upload_recommendation.best_upload_day}</span>
                    )}
                  </div>
                  <ul className="space-y-1">
                    {executive.upload_recommendation.reasoning.map((r, i) => (
                      <li key={i} className="text-xs text-muted-foreground flex items-start gap-1">
                        <span className="text-sidebar-primary mt-0.5">•</span>
                        <span>{r}</span>
                      </li>
                    ))}
                  </ul>
                </div>
              )}
            </div>
          )}
        </div>
      )}
    </div>
  );
}

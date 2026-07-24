'use client';

import { Loader2, Brain, AlertCircle, Lightbulb, Check, X, Clock, ChevronDown, ChevronUp, ExternalLink, BarChart3, Zap, RefreshCw } from 'lucide-react';
import { useState, useMemo, useEffect } from 'react';

import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { captureEvent } from '@/lib/analytics';
import { useCreatorBrainInsights, useCreatorBrainRecommendations, useCreatorBrainAnalyze, useCreatorBrainHistory, useRecommendationFeedbackMap, useSubmitRecommendationFeedback } from '@/lib/hooks/useCreatorData';
import { useAppStore } from '@/lib/store/useAppStore';

function InsightEvidencePanel({ insight }: { insight: { metadata_json: Record<string, unknown>; confidence: number } }) {
  const [expanded, setExpanded] = useState(false);
  const meta: Record<string, unknown> = insight.metadata_json || {};
  const evidence = meta.evidence as Record<string, unknown> | undefined;
  const why = typeof meta.why === 'string' ? meta.why : undefined;

  if (!why && !evidence) {
    return null;
  }

  return (
    <div className="mt-3 pt-3 border-t border-border">
      <button
        onClick={() => setExpanded(!expanded)}
        className="flex items-center gap-1 text-xs font-medium text-muted-foreground hover:text-foreground transition-colors"
      >
        <Zap className="w-3 h-3" />
        {expanded ? 'Hide' : 'Show'} evidence & reasoning
        {expanded ? <ChevronUp className="w-3 h-3" /> : <ChevronDown className="w-3 h-3" />}
      </button>

      {expanded && (
        <div className="mt-2 space-y-2 text-xs">
          {why && (
            <div className="p-2.5 rounded-lg bg-sidebar-primary/5 border border-sidebar-primary/10">
              <p className="font-medium text-foreground mb-1">Why</p>
              <p className="text-muted-foreground">{why}</p>
            </div>
          )}

          {evidence && (
            <div className="p-2.5 rounded-lg bg-muted/30 border border-border">
              <p className="font-medium text-foreground mb-1">Evidence</p>
              {Array.isArray(evidence.supporting_videos) && (evidence.supporting_videos as Array<Record<string, unknown>>).length > 0 && (
                <div className="mb-2">
                  <p className="text-muted-foreground mb-1">Supporting videos:</p>
                  {(evidence.supporting_videos as Array<Record<string, unknown>>).map((v, i) => {
                    const title = typeof v.title === 'string' ? v.title : 'Untitled';
                    const views = typeof v.views === 'number' ? v.views : null;
                    return (
                      <div key={i} className="flex items-center gap-2 text-muted-foreground py-0.5">
                        <ExternalLink className="w-3 h-3" />
                        <span className="truncate flex-1">{title}</span>
                        {views !== null && <span>{views.toLocaleString()} views</span>}
                      </div>
                    );
                  })}
                </div>
              )}
              {Array.isArray(evidence.metrics_used) && (
                <div className="flex flex-wrap gap-1 mt-1">
                  {(evidence.metrics_used as string[]).map((m, i) => (
                    <span key={i} className="px-1.5 py-0.5 bg-sidebar-primary/5 rounded text-muted-foreground">{m}</span>
                  ))}
                </div>
              )}
              {typeof evidence.algorithm === 'string' && (
                <p className="text-muted-foreground mt-1">Algorithm: {evidence.algorithm}</p>
              )}
            </div>
          )}

          <div className="flex items-center gap-3 text-muted-foreground">
            <span>Confidence: {Math.round(insight.confidence * 100)}%</span>
            {typeof meta.sample_size === 'number' && (
              <span>Sample: {meta.sample_size} data points</span>
            )}
            {typeof meta.computed_at === 'string' && (
              <span>Computed: {new Date(meta.computed_at).toLocaleDateString()}</span>
            )}
          </div>
        </div>
      )}
    </div>
  );
}

const INSIGHT_CATEGORIES = [
  { key: 'all', label: 'All' },
  { key: 'audience', label: 'Audience' },
  { key: 'content', label: 'Content' },
  { key: 'growth', label: 'Growth' },
  { key: 'risk', label: 'Risk' },
] as const;

export default function CreatorBrainPage() {
  const { data: insights, isLoading: loading, error } = useCreatorBrainInsights();
  const { data: recommendations, isLoading: recsLoading } = useCreatorBrainRecommendations();
  const { data: history } = useCreatorBrainHistory();
  const analyzeMutation = useCreatorBrainAnalyze();
  const { readInsightIds, markInsightRead, setLastInsightCount } = useAppStore();
  const [categoryFilter, setCategoryFilter] = useState('all');

  useEffect(() => {
    if (insights) {
      setLastInsightCount(insights.length);
    }
  }, [insights, setLastInsightCount]);

  const lastAnalysis = history && history.length > 0 ? history[0] : null;

  function formatTimeAgo(dateStr: string | null): string {
    if (!dateStr) {return 'Never';}
    const diffMs = Date.now() - new Date(dateStr).getTime();
    const diffMins = Math.floor(diffMs / 60000);
    if (diffMins < 1) {return 'Just now';}
    if (diffMins < 60) {return `${diffMins}m ago`;}
    const diffHours = Math.floor(diffMins / 60);
    if (diffHours < 24) {return `${diffHours}h ago`;}
    return `${Math.floor(diffHours / 24)}d ago`;
  }

  useEffect(() => {
    captureEvent('creator_brain_viewed');
  }, []);

  useEffect(() => {
    if (insights && insights.length > 0) {
      captureEvent('insight_viewed', { count: insights.length });
    }
  }, [insights]);

  useEffect(() => {
    if (recommendations && recommendations.length > 0) {
      captureEvent('recommendation_viewed', { count: recommendations.length });
    }
  }, [recommendations]);
  const { data: feedbackMap } = useRecommendationFeedbackMap();
  const feedbackMutation = useSubmitRecommendationFeedback();
  const serverFeedback = useMemo(() => {
    if (!feedbackMap) { return {}; }
    const merged: Record<number, string> = {};
    for (const [recId, fbType] of Object.entries(feedbackMap)) {
      merged[Number(recId)] = fbType;
    }
    return merged;
  }, [feedbackMap]);

  const [localFeedback, setLocalFeedback] = useState<Record<number, string>>({});

  const feedbackState = useMemo(() => ({
    ...serverFeedback,
    ...localFeedback,
  }), [serverFeedback, localFeedback]);

  if (error) {
    return (
      <div data-testid="error-card" className="space-y-6">
        <div className="flex items-center gap-3">
          <Brain className="w-8 h-8 text-primary" />
          <h1 className="text-3xl font-bold">Creator Brain</h1>
        </div>
        <div className="bg-destructive/10 border border-destructive/20 rounded-lg p-6 flex items-start gap-4">
          <AlertCircle className="w-5 h-5 text-destructive flex-shrink-0 mt-1" />
          <div>
            <h3 className="font-semibold text-destructive">Failed to load insights</h3>
            <p className="text-sm text-muted-foreground mt-1">{error instanceof Error ? error.message : 'Unknown error'}</p>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex items-start justify-between gap-4">
        <div className="flex items-center gap-3">
          <Brain className="w-8 h-8 text-primary" />
          <h1 className="text-3xl font-bold">Creator Brain</h1>
        </div>
        <div className="flex items-center gap-3 flex-shrink-0">
          {lastAnalysis && (
            <span className="text-xs text-muted-foreground flex items-center gap-1">
              <Clock className="w-3.5 h-3.5" />
              Analyzed {formatTimeAgo(lastAnalysis.created_at ?? null)}
            </span>
          )}
          <Button
            size="sm"
            className="gap-1.5"
            onClick={() => analyzeMutation.mutate()}
            disabled={analyzeMutation.isPending}
          >
            {analyzeMutation.isPending ? (
              <Loader2 className="w-4 h-4 animate-spin" />
            ) : (
              <RefreshCw className="w-4 h-4" />
            )}
            {analyzeMutation.isPending ? 'Analyzing...' : 'Run Analysis'}
          </Button>
        </div>
      </div>
      <p className="text-muted-foreground">AI-powered strategic insights with evidence and reasoning for your content.</p>

      {/* Insights Section */}
      <div>
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-xl font-semibold text-foreground">Insights</h2>
          {insights && insights.length > 0 && (
            <div className="flex gap-1 bg-muted rounded-lg p-0.5">
              {INSIGHT_CATEGORIES.map((cat) => (
                <button
                  key={cat.key}
                  onClick={() => setCategoryFilter(cat.key)}
                  className={`px-2.5 py-1 text-xs font-medium rounded-md transition-colors ${
                    categoryFilter === cat.key
                      ? 'bg-card text-foreground shadow-sm'
                      : 'text-muted-foreground hover:text-foreground'
                  }`}
                >
                  {cat.label}
                </button>
              ))}
            </div>
          )}
        </div>
        {loading ? (
          <div data-testid="loading" className="flex items-center justify-center py-12 gap-3">
            <Loader2 className="w-5 h-5 animate-spin text-muted-foreground" />
            <span className="text-muted-foreground">Loading insights...</span>
          </div>
        ) : !insights || insights.length === 0 ? (
          <div data-testid="empty-state" className="bg-muted/30 border border-dashed border-muted-foreground/20 rounded-lg p-12 text-center">
            <Brain className="w-12 h-12 text-muted-foreground/40 mx-auto mb-4" />
            <h3 className="font-semibold text-lg mb-2">No insights yet</h3>
            <p className="text-sm text-muted-foreground">Connect your YouTube channel and run an analysis.</p>
          </div>
        ) : (
          <div className="grid gap-4">
            {insights
              .filter((insight) => {
                if (categoryFilter === 'all') {return true;}
                const type = (insight.metadata_json?.insight_type || insight.type || '').toLowerCase();
                if (categoryFilter === 'audience') {return type.includes('audience') || type.includes('engagement') || type.includes('viewer');}
                if (categoryFilter === 'content') {return type.includes('content') || type.includes('video') || type.includes('topic') || type.includes('format');}
                if (categoryFilter === 'growth') {return type.includes('growth') || type.includes('trend') || type.includes('forecast') || type.includes('opportunity');}
                if (categoryFilter === 'risk') {return type.includes('risk') || type.includes('warning') || type.includes('decline') || type.includes('alert');}
                return true;
              })
              .map((insight) => {
              const isNew = !readInsightIds.includes(insight.id);
              return (
                 <div key={insight.id} data-testid="insight-card" role="button" tabIndex={0} className={`bg-card border rounded-lg p-6 transition-colors ${isNew ? 'border-sidebar-primary/30 bg-sidebar-primary/[0.02]' : 'border-border'}`}
                  onClick={() => markInsightRead(insight.id)} onKeyDown={(e) => { if (e.key === 'Enter' || e.key === ' ') { markInsightRead(insight.id); } }}>
                  <div className="flex items-start justify-between gap-4 mb-3">
                    <div className="flex-1">
                      <h3 className="font-semibold text-lg">{insight.title}</h3>
                      <p className="text-sm text-muted-foreground mt-1">{insight.description}</p>
                    </div>
                    <div className="flex items-center gap-2 flex-shrink-0">
                      <Badge variant="secondary">{Math.round(insight.confidence * 100)}% confident</Badge>
                      <span className={`text-xs px-2 py-0.5 rounded font-medium ${
                        insight.priority === 'high'
                          ? 'bg-red-500/10 text-red-700'
                          : insight.priority === 'medium'
                            ? 'bg-yellow-500/10 text-yellow-700'
                            : 'bg-green-500/10 text-green-700'
                      }`}>
                        {insight.priority}
                      </span>
                    </div>
                  </div>

                  <InsightEvidencePanel insight={insight} />

                  <div className="flex items-center gap-4 text-xs text-muted-foreground mt-3 pt-2 border-t border-border">
                    {insight.source && (
                      <span className="flex items-center gap-1">
                        <span className={`w-2 h-2 rounded-full ${
                          insight.source === 'verified' ? 'bg-green-500' : 'bg-yellow-500'
                        }`} />
                        {insight.source === 'verified' ? 'Verified' : 'Estimated'}
                      </span>
                    )}
                    {insight.created_at && <span>{formatTimeAgo(insight.created_at)}</span>}
                    {insight.metadata_json?.priority_score && typeof insight.metadata_json.priority_score === 'number' && (
                      <span>Score: {(insight.metadata_json.priority_score * 100).toFixed(0)}/100</span>
                    )}
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>

      {/* Recommendations Section */}
      <div>
        <h2 className="text-xl font-semibold text-foreground mb-4 flex items-center gap-2">
          <Lightbulb className="w-5 h-5" />
          Recommendations
        </h2>
        {recsLoading ? (
          <div data-testid="loading" className="flex items-center justify-center py-12 gap-3">
            <Loader2 className="w-5 h-5 animate-spin text-muted-foreground" />
            <span className="text-muted-foreground">Loading recommendations...</span>
          </div>
        ) : !recommendations || recommendations.length === 0 ? (
          <div data-testid="empty-state" className="bg-muted/30 border border-dashed border-muted-foreground/20 rounded-lg p-12 text-center">
            <Lightbulb className="w-12 h-12 text-muted-foreground/40 mx-auto mb-4" />
            <h3 className="font-semibold text-lg mb-2">No recommendations yet</h3>
            <p className="text-sm text-muted-foreground">Run a full analysis to get personalized content recommendations.</p>
          </div>
        ) : (
          <div className="grid gap-4">
            {recommendations.map((rec) => {
              const fbState = feedbackState[rec.id];
              return (
                <div key={rec.id} data-testid="recommendation-card" className="bg-card border border-border rounded-lg p-6">
                  <div className="flex items-start justify-between gap-4 mb-3">
                    <div className="flex-1">
                      <span className="text-xs font-medium text-muted-foreground uppercase">{rec.recommendation_type}</span>
                      <p className="text-sm text-foreground mt-1">{rec.content}</p>
                      {rec.reasoning && (
                        <p className="text-xs text-muted-foreground mt-2 flex items-start gap-1">
                          <BarChart3 className="w-3 h-3 mt-0.5 flex-shrink-0" />
                          <span>{rec.reasoning}</span>
                        </p>
                      )}
                      {rec.expected_outcome && (
                        <p className="text-xs text-emerald-600 mt-1">Expected: {rec.expected_outcome}</p>
                      )}
                    </div>
                    <Badge variant="outline">{Math.round(rec.confidence * 100)}%</Badge>
                  </div>
                  <div className="flex items-center justify-between mt-4 pt-3 border-t border-border">
                    <p className="text-xs text-muted-foreground">{formatTimeAgo(rec.created_at)}</p>
                    <div className="flex items-center gap-1">
                      <button
                        data-testid="feedback-button"
                        data-feedback-type="applied"
                        onClick={() => {
                          setLocalFeedback((prev) => ({ ...prev, [rec.id]: 'applied' }));
                          captureEvent('recommendation_feedback', { recommendation_id: rec.id, feedback_type: 'applied' });
                          feedbackMutation.mutate({ recommendationId: rec.id, feedbackType: 'applied' });
                        }}
                        className={`inline-flex items-center gap-1 px-2 py-1 text-xs rounded transition-colors ${
                          fbState === 'applied'
                            ? 'bg-green-500/10 text-green-600 dark:text-green-400'
                            : 'hover:bg-green-500/10 hover:text-green-600 dark:hover:text-green-400'
                        }`}
                        title="Applied"
                      >
                        <Check className="w-3.5 h-3.5" /> Applied
                      </button>
                      <button
                        data-testid="feedback-button"
                        data-feedback-type="not_useful"
                        onClick={() => {
                          setLocalFeedback((prev) => ({ ...prev, [rec.id]: 'not_useful' }));
                          captureEvent('recommendation_feedback', { recommendation_id: rec.id, feedback_type: 'not_useful' });
                          feedbackMutation.mutate({ recommendationId: rec.id, feedbackType: 'not_useful' });
                        }}
                        className={`inline-flex items-center gap-1 px-2 py-1 text-xs rounded transition-colors ${
                          fbState === 'not_useful'
                            ? 'bg-red-500/10 text-red-600 dark:text-red-400'
                            : 'hover:bg-red-500/10 hover:text-red-600 dark:hover:text-red-400'
                        }`}
                        title="Not useful"
                      >
                        <X className="w-3.5 h-3.5" /> Not useful
                      </button>
                      <button
                        data-testid="feedback-button"
                        data-feedback-type="remind_later"
                        onClick={() => {
                          setLocalFeedback((prev) => ({ ...prev, [rec.id]: 'remind_later' }));
                          captureEvent('recommendation_feedback', { recommendation_id: rec.id, feedback_type: 'remind_later' });
                          feedbackMutation.mutate({ recommendationId: rec.id, feedbackType: 'remind_later' });
                        }}
                        className={`inline-flex items-center gap-1 px-2 py-1 text-xs rounded transition-colors ${
                          fbState === 'remind_later'
                            ? 'bg-blue-500/10 text-blue-600 dark:text-blue-400'
                            : 'hover:bg-blue-500/10 hover:text-blue-600 dark:hover:text-blue-400'
                        }`}
                        title="Remind me later"
                      >
                        <Clock className="w-3.5 h-3.5" /> Later
                      </button>
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>
    </div>
  );
}

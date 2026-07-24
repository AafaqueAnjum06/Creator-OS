'use client';

import { Zap, ArrowRight, ChevronDown, ChevronUp } from 'lucide-react';
import Link from 'next/link';
import { useState } from 'react';

import { useCreatorBrainInsights } from '@/lib/hooks/useCreatorData';

import { DataCard } from '../ui/DataCard';

interface AIInsightsPreviewProps {
  isLoading?: boolean;
}

function InsightCard({ insight }: { insight: { id: number; title: string; description: string; priority: string; confidence: number; source: string; metadata_json: Record<string, unknown> } }) {
  const [expanded, setExpanded] = useState(false);
  const meta = insight.metadata_json || {};
  const why = typeof meta.why === 'string' ? meta.why : undefined;

  return (
    <div key={insight.id} data-testid="insight-card" className="rounded-lg border border-sidebar-primary/20 bg-sidebar-primary/5 p-4 hover:shadow-md transition-shadow">
      <div className="space-y-3">
        <div className="flex items-start justify-between gap-2">
          <h3 className="font-semibold text-foreground text-sm">{insight.title}</h3>
          <span className={`text-xs px-2 py-0.5 rounded font-medium whitespace-nowrap ${
            insight.priority === 'high'
              ? 'bg-red-500/10 text-red-700'
              : insight.priority === 'medium'
                ? 'bg-yellow-500/10 text-yellow-700'
                : 'bg-green-500/10 text-green-700'
          }`}>
            {insight.priority}
          </span>
        </div>
        <p className="text-sm text-muted-foreground line-clamp-2">{insight.description}</p>

        {why && (
          <button
            onClick={() => setExpanded(!expanded)}
            className="flex items-center gap-1 text-xs font-medium text-muted-foreground hover:text-foreground transition-colors"
          >
            {expanded ? 'Hide' : 'Why'} {expanded ? <ChevronUp className="w-3 h-3" /> : <ChevronDown className="w-3 h-3" />}
          </button>
        )}

        {expanded && why && (
          <p className="text-xs text-muted-foreground bg-background/50 p-2 rounded">{why}</p>
        )}

        <div className="flex items-center justify-between pt-2 border-t border-sidebar-primary/10">
          <span className="text-xs text-muted-foreground">{Math.round(insight.confidence * 100)}% confidence</span>
          <span className={`text-xs px-2 py-0.5 rounded ${
            insight.source === 'verified'
              ? 'bg-green-500/10 text-green-700'
              : 'bg-yellow-500/10 text-yellow-700'
          }`}>
            {insight.source === 'verified' ? '✓ Verified' : '~ Estimated'}
          </span>
        </div>
      </div>
    </div>
  );
}

export default function AIInsightsPreview({ isLoading: externalLoading }: AIInsightsPreviewProps) {
  const { data: insights, isLoading: insightsLoading, error: insightsError } = useCreatorBrainInsights();

  const isLoading = externalLoading || insightsLoading;
  const topInsights = (insights || []).slice(0, 3);

  if (insightsError) {
    return (
      <div className="space-y-4">
        <h2 className="text-xl font-semibold text-foreground">AI Insights Preview</h2>
        <div data-testid="error-card" className="rounded-lg border border-destructive/20 bg-destructive/5 p-4">
          <p className="text-sm text-destructive">Failed to load insights. Please try again.</p>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <h2 className="text-xl font-semibold text-foreground flex items-center gap-2">
          <Zap className="w-5 h-5 text-sidebar-primary" />
          AI Insights Preview
        </h2>
        <Link href="/creator-brain" className="text-sm font-medium text-sidebar-primary hover:underline flex items-center gap-1">
          View all <ArrowRight className="w-4 h-4" />
        </Link>
      </div>

      {isLoading ? (
        <div data-testid="loading" className="grid grid-cols-1 md:grid-cols-3 gap-4">
          {[1, 2, 3].map((i) => (
            <DataCard key={i} title={`Insight ${i}`} isLoading={true} />
          ))}
        </div>
      ) : topInsights.length === 0 ? (
        <div data-testid="empty-state" className="rounded-lg border border-border bg-card p-6 text-center">
          <p className="text-muted-foreground text-sm">No insights available yet.</p>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          {topInsights.map((insight) => (
            <InsightCard key={insight.id} insight={insight} />
          ))}
        </div>
      )}
    </div>
  );
}

import { TrendingUp, ChevronDown, ChevronUp, ExternalLink, BarChart3, Clock } from 'lucide-react';
import { useState } from 'react';

import type { ExecutiveOpportunity } from '@/lib/api/endpoints';

interface OpportunityCardProps {
  opportunity: ExecutiveOpportunity;
}

export default function OpportunityCard({ opportunity }: OpportunityCardProps) {
  const [expanded, setExpanded] = useState(false);

  return (
    <div className="rounded-xl border border-emerald-500/20 bg-gradient-to-br from-emerald-500/5 to-emerald-500/10 p-5">
      <div className="flex items-start justify-between mb-3">
        <div className="flex items-center gap-2">
          <div className="p-1.5 rounded-lg bg-emerald-500/10">
            <TrendingUp className="w-4 h-4 text-emerald-600" />
          </div>
          <span className="text-xs font-semibold uppercase tracking-wider text-emerald-600">Top Opportunity</span>
        </div>
        <div className="flex items-center gap-2">
          <span className="text-xs font-medium bg-emerald-500/10 text-emerald-600 px-2 py-0.5 rounded">
            {Math.round(opportunity.confidence * 100)}% confidence
          </span>
          <span className={`text-xs px-2 py-0.5 rounded font-medium ${
            opportunity.difficulty === 'low' ? 'bg-green-500/10 text-green-600' :
            opportunity.difficulty === 'medium' ? 'bg-amber-500/10 text-amber-600' :
            'bg-red-500/10 text-red-600'
          }`}>
            {opportunity.difficulty}
          </span>
        </div>
      </div>

      <h3 className="font-semibold text-foreground mb-1">{opportunity.title}</h3>
      <p className="text-sm text-muted-foreground mb-3">{opportunity.description}</p>

      <div className="flex items-center gap-4 text-xs text-muted-foreground mb-3">
        <span className="flex items-center gap-1">
          <BarChart3 className="w-3.5 h-3.5" />
          {opportunity.expected_impact}
        </span>
        <span className="flex items-center gap-1">
          <Clock className="w-3.5 h-3.5" />
          {opportunity.time_required}
        </span>
      </div>

      <button
        onClick={() => setExpanded(!expanded)}
        className="flex items-center gap-1 text-xs font-medium text-muted-foreground hover:text-foreground transition-colors"
      >
        {expanded ? 'Hide' : 'Show'} evidence
        {expanded ? <ChevronUp className="w-3.5 h-3.5" /> : <ChevronDown className="w-3.5 h-3.5" />}
      </button>

      {expanded && (
        <div className="mt-3 pt-3 border-t border-emerald-500/10 space-y-2">
          <p className="text-xs font-semibold text-muted-foreground uppercase tracking-wider">Evidence</p>
          {Object.entries(opportunity.evidence).map(([key, value]) => {
            if (key === 'supporting_videos') {
              const videos = value as Array<Record<string, unknown>>;
              if (videos.length === 0) {return null;}
              return (
                <div key={key}>
                  <p className="text-xs text-muted-foreground mb-1">Supporting videos:</p>
                  <div className="space-y-1">
                    {videos.map((v, i) => (
                      <div key={i} className="flex items-center gap-2 text-xs text-muted-foreground">
                        <ExternalLink className="w-3 h-3" />
                        <span className="truncate">{(v.title as string) || 'Untitled'}</span>
                        <span className="ml-auto">{(v.views as number)?.toLocaleString()} views</span>
                      </div>
                    ))}
                  </div>
                </div>
              );
            }
            return (
              <div key={key} className="flex items-center justify-between text-xs">
                <span className="text-muted-foreground capitalize">{key.replace(/_/g, ' ')}</span>
                <span className="font-medium">{String(value)}</span>
              </div>
            );
          })}
          <p className="text-xs text-muted-foreground mt-2 pt-2 border-t border-emerald-500/10">
            Priority score: {(opportunity.priority_score * 100).toFixed(0)}/100
          </p>
        </div>
      )}
    </div>
  );
}

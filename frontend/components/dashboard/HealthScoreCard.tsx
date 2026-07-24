import { AlertCircle, TrendingUp } from 'lucide-react';

import type { CreatorScoreData } from '@/lib/api/endpoints';

import { CircularProgress } from '../ui/CircularProgress';

interface HealthScoreCardProps {
  score?: CreatorScoreData;
  isLoading?: boolean;
  error?: Error | null;
  compact?: boolean;
}

export default function HealthScoreCard({
  score,
  isLoading,
  error,
  compact,
}: HealthScoreCardProps) {
  if (compact && score) {
    const scoreValue = Math.round(score.score || 0);
    return (
      <div data-testid="health-score" className="rounded-xl border border-sidebar-primary/20 bg-gradient-to-br from-sidebar-primary/5 to-sidebar-primary/10 p-5 h-full">
        <div className="flex flex-col items-center justify-center h-full">
          <p className="text-xs font-semibold text-muted-foreground uppercase tracking-wider mb-2">Health Score</p>
          <div className="mb-3">
            <CircularProgress value={scoreValue} max={100} size={90} strokeWidth={6} />
          </div>
          <span className={`text-xs font-semibold ${
            scoreValue >= 70 ? 'text-emerald-600' : scoreValue >= 40 ? 'text-amber-600' : 'text-red-500'
          }`}>
            {score.category || 'Developing'}
          </span>
        </div>
      </div>
    );
  }

  if (isLoading) {
    return (
      <div data-testid="loading" className="rounded-lg border border-border bg-card p-8">
        <div className="space-y-4">
          <div className="h-6 w-40 bg-muted rounded animate-pulse" />
          <div className="flex items-center justify-between">
            <div className="w-32 h-32 bg-muted rounded-full animate-pulse" />
            <div className="flex-1 ml-8 space-y-3">
              <div className="h-4 w-48 bg-muted rounded animate-pulse" />
              <div className="h-4 w-56 bg-muted rounded animate-pulse" />
              <div className="h-4 w-40 bg-muted rounded animate-pulse" />
            </div>
          </div>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div data-testid="error-card" className="rounded-lg border border-destructive/20 bg-destructive/5 p-6 flex items-start gap-4">
        <AlertCircle className="w-5 h-5 text-destructive flex-shrink-0 mt-1" />
        <div>
          <h3 className="font-semibold text-destructive">Failed to load health score</h3>
          <p className="text-sm text-destructive/80 mt-1">
            {error instanceof Error ? error.message : 'Please try again'}
          </p>
        </div>
      </div>
    );
  }

  if (!score) {
    return null;
  }

  const scoreValue = Math.round(score.score || 0);

  return (
    <div data-testid="health-score" className="rounded-lg border border-sidebar-primary/20 bg-gradient-to-br from-sidebar-primary/5 to-sidebar-primary/10 p-8">
      <div className="space-y-6">
        <div className="flex items-start justify-between">
          <div>
            <h2 className="text-2xl font-bold text-foreground">
              Creator Health Score
            </h2>
            <p className="text-sm text-muted-foreground mt-1">
              AI assessment of your channel&apos;s overall performance and growth potential
            </p>
          </div>
        </div>

        <div className="flex items-center gap-8">
          <div className="flex-shrink-0">
            <CircularProgress
              value={scoreValue}
              max={100}
              size={140}
              strokeWidth={8}
            />
          </div>

          <div className="flex-1 space-y-4">
            <div>
              <div className="flex items-center justify-between mb-1">
                <span className="text-sm font-medium text-muted-foreground">Consistency</span>
                <span className="text-sm font-semibold text-foreground">
                  {Math.round(score.consistency_score || 0)}%
                </span>
              </div>
              <div className="h-2 bg-secondary rounded-full overflow-hidden">
                <div className="h-full bg-sidebar-primary transition-all" style={{ width: `${score.consistency_score || 0}%` }} />
              </div>
            </div>

            <div>
              <div className="flex items-center justify-between mb-1">
                <span className="text-sm font-medium text-muted-foreground">Growth</span>
                <span className="text-sm font-semibold text-foreground">
                  {Math.round(score.growth_score || 0)}%
                </span>
              </div>
              <div className="h-2 bg-secondary rounded-full overflow-hidden">
                <div className="h-full bg-sidebar-primary transition-all" style={{ width: `${score.growth_score || 0}%` }} />
              </div>
            </div>

            <div>
              <div className="flex items-center justify-between mb-1">
                <span className="text-sm font-medium text-muted-foreground">Engagement</span>
                <span className="text-sm font-semibold text-foreground">
                  {Math.round(score.engagement_score || 0)}%
                </span>
              </div>
              <div className="h-2 bg-secondary rounded-full overflow-hidden">
                <div className="h-full bg-sidebar-primary transition-all" style={{ width: `${score.engagement_score || 0}%` }} />
              </div>
            </div>

            <div>
              <div className="flex items-center justify-between mb-1">
                <span className="text-sm font-medium text-muted-foreground">Topic</span>
                <span className="text-sm font-semibold text-foreground">
                  {Math.round(score.topic_score || 0)}%
                </span>
              </div>
              <div className="h-2 bg-secondary rounded-full overflow-hidden">
                <div className="h-full bg-sidebar-primary transition-all" style={{ width: `${score.topic_score || 0}%` }} />
              </div>
            </div>
          </div>
        </div>

        <div className="space-y-3 border-t border-sidebar-primary/10 pt-6">
          <div className="flex items-center gap-2">
            <TrendingUp className="w-4 h-4 text-sidebar-primary" />
            <span className="text-sm font-medium text-foreground">
              Category: <span className="font-bold">{score.category || 'Developing'}</span>
            </span>
          </div>

          {score.improvement_suggestions && score.improvement_suggestions.length > 0 && (
            <div className="space-y-2 mt-4">
              <p className="text-xs font-semibold text-muted-foreground uppercase tracking-wider">Improvement Suggestions</p>
              <ul className="space-y-1">
                {score.improvement_suggestions.slice(0, 3).map((suggestion, idx) => (
                  <li key={idx} className="text-sm text-muted-foreground flex items-start gap-2">
                    <span className="text-sidebar-primary mt-1">•</span>
                    <span>{suggestion}</span>
                  </li>
                ))}
              </ul>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

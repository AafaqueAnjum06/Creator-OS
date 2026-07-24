import { TrendingUp, TrendingDown, Minus, AlertCircle } from 'lucide-react';

import type { ExecutiveMomentum } from '@/lib/api/endpoints';

interface MomentumIndicatorProps {
  momentum: ExecutiveMomentum;
}

export default function MomentumIndicator({ momentum }: MomentumIndicatorProps) {
  const isAccelerating = momentum.direction === 'accelerating';
  const isDeclining = momentum.direction === 'declining';

  const colorClass = isAccelerating
    ? 'text-emerald-600'
    : isDeclining
      ? 'text-red-500'
      : 'text-amber-500';

  const bgClass = isAccelerating
    ? 'bg-emerald-500/10 border-emerald-500/20'
    : isDeclining
      ? 'bg-red-500/10 border-red-500/20'
      : 'bg-amber-500/10 border-amber-500/20';

  return (
    <div className={`rounded-xl border p-5 ${bgClass}`}>
      <div className="flex items-center justify-between mb-3">
        <div className="flex items-center gap-2">
          <div className={`p-1.5 rounded-lg ${bgClass}`}>
            {isAccelerating ? (
              <TrendingUp className={`w-4 h-4 ${colorClass}`} />
            ) : isDeclining ? (
              <TrendingDown className={`w-4 h-4 ${colorClass}`} />
            ) : (
              <Minus className={`w-4 h-4 ${colorClass}`} />
            )}
          </div>
          <span className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">Momentum</span>
        </div>
        <div className={`text-lg font-bold ${colorClass}`}>
          {(momentum.score * 100).toFixed(0)}
          <span className="text-xs font-normal text-muted-foreground">/100</span>
        </div>
      </div>

      <p className="text-sm font-medium mb-1">{momentum.assessment}</p>

      <div className="h-2 bg-background/60 rounded-full overflow-hidden mt-2">
        <div
          className={`h-full rounded-full transition-all ${isAccelerating ? 'bg-emerald-500' : isDeclining ? 'bg-red-500' : 'bg-amber-500'}`}
          style={{ width: `${momentum.score * 100}%` }}
        />
      </div>

      {momentum.momentum_pct !== null && (
        <div className="flex items-center justify-between mt-3 text-xs text-muted-foreground">
          <span>Recent vs older: {momentum.momentum_pct > 0 ? '+' : ''}{(momentum.momentum_pct * 100).toFixed(1)}%</span>
          {momentum.short_term_trend !== null && (
            <span>Short-term trend: {momentum.short_term_trend > 0 ? '+' : ''}{(momentum.short_term_trend * 100).toFixed(1)}%</span>
          )}
        </div>
      )}
    </div>
  );
}

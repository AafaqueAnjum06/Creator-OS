import { ArrowRight, Target, AlertTriangle, Info } from 'lucide-react';

import type { ExecutiveNextAction } from '@/lib/api/endpoints';

interface NextActionCardProps {
  action: ExecutiveNextAction;
  confidence: number;
}

export default function NextActionCard({ action, confidence }: NextActionCardProps) {
  const priorityColors = {
    high: 'bg-emerald-500/10 border-emerald-500/30 text-emerald-600',
    medium: 'bg-amber-500/10 border-amber-500/30 text-amber-600',
    low: 'bg-blue-500/10 border-blue-500/30 text-blue-600',
  };

  const priorityColor = priorityColors[action.priority as keyof typeof priorityColors] || priorityColors.low;

  return (
    <div className={`rounded-xl border-2 p-6 ${priorityColor}`}>
      <div className="flex items-start justify-between mb-4">
        <div className="flex items-center gap-3">
          <div className="p-2.5 rounded-lg bg-background/80">
            {action.priority === 'high' ? (
              <Target className="w-5 h-5" />
            ) : action.priority === 'medium' ? (
              <AlertTriangle className="w-5 h-5" />
            ) : (
              <Info className="w-5 h-5" />
            )}
          </div>
          <div>
            <p className="text-xs font-semibold uppercase tracking-wider opacity-60">
              {action.priority === 'high' ? 'Top Priority' : action.priority === 'medium' ? 'Recommended' : 'Monitor'}
            </p>
            <h2 className="text-lg font-bold">What to do next</h2>
          </div>
        </div>
        <span className="text-xs font-medium bg-background/60 px-2 py-1 rounded">
          {Math.round(confidence * 100)}% confident
        </span>
      </div>

      <div className="space-y-3">
        <p className="text-base font-semibold">{action.action}</p>
        <p className="text-sm opacity-80">{action.reason}</p>
        <div className="flex items-center gap-2 text-sm font-medium">
          <ArrowRight className="w-4 h-4" />
          Expected: {action.expected_outcome}
        </div>
      </div>
    </div>
  );
}

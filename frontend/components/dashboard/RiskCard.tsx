import { AlertTriangle, ChevronDown, ChevronUp, Shield } from 'lucide-react';
import { useState } from 'react';

import type { ExecutiveRisk } from '@/lib/api/endpoints';

interface RiskCardProps {
  risk: ExecutiveRisk;
}

export default function RiskCard({ risk }: RiskCardProps) {
  const [expanded, setExpanded] = useState(false);

  const severityColors = {
    high: 'bg-red-500/10 border-red-500/20 text-red-600',
    medium: 'bg-amber-500/10 border-amber-500/20 text-amber-600',
    low: 'bg-yellow-500/10 border-yellow-500/20 text-yellow-600',
  };

  const sc = severityColors[risk.severity as keyof typeof severityColors] || severityColors.low;

  return (
    <div className={`rounded-xl border p-5 ${sc}`}>
      <div className="flex items-start justify-between mb-3">
        <div className="flex items-center gap-2">
          <div className="p-1.5 rounded-lg bg-background/60">
            <AlertTriangle className="w-4 h-4" />
          </div>
          <span className="text-xs font-semibold uppercase tracking-wider">Top Risk</span>
        </div>
        <div className="flex items-center gap-2">
          <span className={`text-xs font-medium px-2 py-0.5 rounded capitalize bg-background/40`}>
            {risk.severity}
          </span>
          <span className="text-xs font-medium bg-background/40 px-2 py-0.5 rounded">
            {Math.round(risk.probability * 100)}% probable
          </span>
        </div>
      </div>

      <h3 className="font-semibold text-foreground mb-1">{risk.title}</h3>
      <p className="text-sm text-muted-foreground mb-2">{risk.description}</p>
      <p className="text-xs font-medium flex items-center gap-1 mb-3">
        <Shield className="w-3 h-3" />
        Impact: {risk.impact}
      </p>

      <button
        onClick={() => setExpanded(!expanded)}
        className="flex items-center gap-1 text-xs font-medium text-muted-foreground hover:text-foreground transition-colors"
      >
        {expanded ? 'Hide' : 'Show'} details
        {expanded ? <ChevronUp className="w-3.5 h-3.5" /> : <ChevronDown className="w-3.5 h-3.5" />}
      </button>

      {expanded && (
        <div className="mt-3 pt-3 border-t border-border/50 space-y-2">
          <p className="text-xs font-semibold text-muted-foreground uppercase tracking-wider">Mitigation</p>
          <p className="text-xs">{risk.mitigation}</p>
          <p className="text-xs font-semibold text-muted-foreground uppercase tracking-wider mt-2">Evidence</p>
          {Object.entries(risk.evidence).map(([key, value]) => (
            <div key={key} className="flex items-center justify-between text-xs">
              <span className="text-muted-foreground capitalize">{key.replace(/_/g, ' ')}</span>
              <span className="font-medium">{typeof value === 'number' ? value.toFixed(2) : String(value)}</span>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

'use client';

import { BarChart3, Info } from 'lucide-react';
import { useMemo, useState } from 'react';
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Cell } from 'recharts';

interface DecisionScore {
  name: string;
  key: string;
  score: number;
  explanation: string;
}

interface DecisionScoreChartProps {
  scores: DecisionScore[];
}

const SCORE_COLORS = [
  '#22c55e', '#16a34a', '#eab308', '#f59e0b',
  '#f97316', '#ef4444', '#6366f1', '#8b5cf6',
  '#ec4899', '#14b8a6', '#06b6d4', '#3b82f6',
];

function CustomTooltip({ active, payload }: { active?: boolean; payload?: Array<{ payload: DecisionScore }> }) {
  if (!active || !payload || payload.length === 0) {
    return null;
  }
  const d = payload[0].payload;
  return (
    <div className="bg-card border border-border rounded-lg shadow-lg p-3 text-xs max-w-48">
      <p className="font-semibold text-foreground mb-1">{d.name}</p>
      <p className="text-muted-foreground mb-1">Score: {(d.score * 100).toFixed(0)}/100</p>
      {d.explanation && <p className="text-muted-foreground">{d.explanation}</p>}
    </div>
  );
}

export default function DecisionScoreChart({ scores }: DecisionScoreChartProps) {
  const [expanded, setExpanded] = useState(false);

  const displayScores = useMemo(() => {
    return expanded ? scores : scores.slice(0, 8);
  }, [scores, expanded]);

  if (scores.length === 0) {
    return (
      <div className="rounded-xl border border-dashed border-muted-foreground/20 bg-muted/10 p-6 text-center">
        <Info className="w-6 h-6 text-muted-foreground/40 mx-auto mb-1" />
        <p className="text-xs text-muted-foreground">No decision scores computed yet</p>
      </div>
    );
  }

  return (
    <div className="rounded-xl border border-border bg-card p-5" role="figure" aria-label={`Decision scores chart with ${scores.length} dimensions`}>
      <div className="flex items-center justify-between mb-3">
        <div>
          <h3 className="text-sm font-semibold text-foreground">Decision Scores</h3>
          <p className="text-xs text-muted-foreground">Channel health scores across all dimensions</p>
        </div>
        <BarChart3 className="w-4 h-4 text-muted-foreground" />
      </div>

      <div className="h-64" role="img" aria-label={`Bar chart of ${displayScores.length} channel health scores`}>
        <p className="sr-only">
          {displayScores.map(s => `${s.name}: ${(s.score * 100).toFixed(0)} out of 100. ${s.explanation}`).join('. ')}
        </p>
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={displayScores} layout="vertical" margin={{ top: 0, right: 10, left: 80, bottom: 0 }}>
            <CartesianGrid strokeDasharray="3 3" opacity={0.3} horizontal={false} />
            <XAxis type="number" domain={[0, 1]} tick={{ fontSize: 10 }} tickFormatter={v => `${(v*100).toFixed(0)}`} />
            <YAxis type="category" dataKey="name" tick={{ fontSize: 10 }} width={80} />
            <Tooltip content={<CustomTooltip />} />
            <Bar dataKey="score" radius={[0, 4, 4, 0]} maxBarSize={16}>
              {displayScores.map((_, index) => (
                <Cell key={index} fill={SCORE_COLORS[index % SCORE_COLORS.length]} fillOpacity={0.8} />
              ))}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>

      {scores.length > 8 && (
        <button
          onClick={() => setExpanded(e => !e)}
          className="text-xs text-sidebar-primary hover:underline mt-2 font-medium"
          aria-expanded={expanded}
          aria-controls="decision-scores-chart"
          aria-label={expanded ? 'Show only top 8 scores' : `Show all ${scores.length} scores`}
        >
          {expanded ? 'Show top 8' : `Show all ${scores.length} scores`}
        </button>
      )}
    </div>
  );
}

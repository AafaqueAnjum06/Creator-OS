'use client';

import { Info, BarChart3, TrendingUp, TrendingDown, Minus } from 'lucide-react';
import { useMemo, useState } from 'react';
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Cell, ReferenceLine } from 'recharts';

interface TopicTrend {
  topic: string;
  score: number;
  avg_views: number;
  vs_average: number;
  video_count: number;
}

interface TopicPerformanceTrendsProps {
  topics: TopicTrend[];
}

function CustomTooltip({ active, payload }: { active?: boolean; payload?: Array<{ payload: TopicTrend }> }) {
  if (!active || !payload || payload.length === 0) {
    return null;
  }
  const t = payload[0].payload;
  return (
    <div className="bg-card border border-border rounded-lg shadow-lg p-3 text-xs max-w-48">
      <p className="font-semibold text-foreground mb-1">{t.topic}</p>
      <div className="space-y-1 text-muted-foreground">
        <p>Avg views: {t.avg_views.toLocaleString()}</p>
        <p>vs channel avg: {(t.vs_average * 100).toFixed(0)}%</p>
        <p>Score: {(t.score * 100).toFixed(0)}/100</p>
        <p>Videos: {t.video_count}</p>
      </div>
    </div>
  );
}

function TrendIcon({ vs_average }: { vs_average: number }) {
  if (vs_average > 1.1) {
    return <TrendingUp className="w-3 h-3 text-emerald-500" />;
  }
  if (vs_average < 0.9) {
    return <TrendingDown className="w-3 h-3 text-red-500" />;
  }
  return <Minus className="w-3 h-3 text-muted-foreground" />;
}

export default function TopicPerformanceTrends({ topics }: TopicPerformanceTrendsProps) {
  const [sortBy, setSortBy] = useState<'score' | 'avg_views' | 'vs_average'>('score');

  const sorted = useMemo(() => {
    return [...topics].sort((a, b) => {
      if (sortBy === 'score') {
        return b.score - a.score;
      }
      if (sortBy === 'avg_views') {
        return b.avg_views - a.avg_views;
      }
      return b.vs_average - a.vs_average;
    });
  }, [topics, sortBy]);

  const chartData = useMemo(() => {
    return sorted.map(t => ({
      ...t,
      name: t.topic.length > 18 ? t.topic.slice(0, 16) + '…' : t.topic,
      value: t.vs_average,
    }));
  }, [sorted]);

  if (topics.length === 0) {
    return (
      <div className="rounded-xl border border-dashed border-muted-foreground/20 bg-muted/10 p-6 text-center">
        <Info className="w-6 h-6 text-muted-foreground/40 mx-auto mb-1" />
        <p className="text-xs text-muted-foreground">No topic performance data yet</p>
        <p className="text-[10px] text-muted-foreground/60 mt-0.5">Analyze more videos to see topic trends</p>
      </div>
    );
  }

  const srSummary = sorted.map(t =>
    `${t.topic}: ${(t.vs_average * 100).toFixed(0)}% of channel average, ${t.avg_views.toLocaleString()} avg views from ${t.video_count} videos`
  ).join('. ');

  return (
    <div className="rounded-xl border border-border bg-card p-5" role="figure" aria-label={`Topic performance trends for ${topics.length} topics`}>
      <div className="flex items-center justify-between mb-3">
        <div>
          <h3 className="text-sm font-semibold text-foreground">Topic Performance</h3>
          <p className="text-xs text-muted-foreground">How each topic performs vs channel average</p>
        </div>
        <BarChart3 className="w-4 h-4 text-muted-foreground" />
      </div>

      <div className="flex items-center gap-1 mb-3" role="toolbar" aria-label="Sort topics by">
        {(['score', 'avg_views', 'vs_average'] as const).map(s => (
          <button
            key={s}
            onClick={() => setSortBy(s)}
            className={`text-[10px] px-2 py-1 rounded font-medium ${
              sortBy === s
                ? 'bg-sidebar-primary/10 text-sidebar-primary'
                : 'text-muted-foreground hover:text-foreground'
            }`}
            aria-pressed={sortBy === s}
            aria-label={`Sort by ${s.replace('_', ' ')}`}
          >
            {s === 'score' ? 'Score' : s === 'avg_views' ? 'Views' : 'vs Avg'}
          </button>
        ))}
      </div>

      <div className="h-56" role="img" aria-label={`Bar chart of topic performance with ${sorted.length} topics`}>
        <p className="sr-only">{srSummary}</p>
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={chartData} layout="vertical" margin={{ top: 0, right: 10, left: 70, bottom: 0 }}>
            <CartesianGrid strokeDasharray="3 3" opacity={0.3} horizontal={false} />
            <XAxis
              type="number"
              domain={[0, 'auto']}
              tick={{ fontSize: 10 }}
              tickFormatter={v => `${(v * 100).toFixed(0)}%`}
            />
            <YAxis type="category" dataKey="name" tick={{ fontSize: 10 }} width={70} />
            <Tooltip content={<CustomTooltip />} />
            <ReferenceLine x={1.0} stroke="var(--color-border, #e5e7eb)" strokeDasharray="4 4" />
            <Bar dataKey="value" radius={[0, 4, 4, 0]} maxBarSize={14}>
              {chartData.map((entry, index) => (
                <Cell
                  key={index}
                  fill={entry.vs_average >= 1.0 ? '#22c55e' : '#ef4444'}
                  fillOpacity={entry.vs_average >= 1.0 ? Math.min(entry.vs_average / 2, 0.8) : 0.5}
                />
              ))}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>

      <div className="space-y-1.5 mt-3">
        {sorted.slice(0, 5).map((t, i) => (
          <div key={i} className="flex items-center justify-between text-xs py-1">
            <div className="flex items-center gap-1.5 min-w-0">
              <TrendIcon vs_average={t.vs_average} />
              <span className="text-foreground truncate">{t.topic}</span>
            </div>
            <div className="flex items-center gap-3 text-muted-foreground flex-shrink-0">
              <span>{(t.vs_average * 100).toFixed(0)}%</span>
              <span className="w-12 text-right">{t.avg_views.toLocaleString()}</span>
              <span className="text-[10px] w-6 text-right">{t.video_count}</span>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

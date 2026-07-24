'use client';

import { Maximize2, Minimize2 } from 'lucide-react';
import { useMemo, useState, useCallback } from 'react';
import {
  Area, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer,
  Legend, ComposedChart, Line,
} from 'recharts';

interface ForecastPoint {
  date: string;
  views: number;
  likes: number;
  comments: number;
  type: string;
  period: string;
  views_low?: number;
  views_high?: number;
  label?: string;
  confidence?: number;
}

interface ForecastChartProps {
  historical: ForecastPoint[];
  forecast: ForecastPoint[];
  height?: number;
}

function CustomTooltip({ active, payload, label }: { active?: boolean; payload?: Array<{ name: string; value: number; color: string }>; label?: string }) {
  if (!active || !payload || payload.length === 0) {
    return null;
  }
  return (
    <div className="bg-card border border-border rounded-lg shadow-lg p-3 text-xs space-y-1">
      <p className="font-semibold text-foreground mb-1">{label}</p>
      {payload.map((p, i) => (
        <div key={i} className="flex items-center justify-between gap-4">
          <span className="flex items-center gap-1">
            <span className="w-2 h-2 rounded-full" style={{ backgroundColor: p.color }} />
            {p.name}
          </span>
          <span className="font-medium text-foreground">{p.value.toLocaleString()}</span>
        </div>
      ))}
    </div>
  );
}

export default function ForecastChart({ historical, forecast, height = 300 }: ForecastChartProps) {
  const [fullscreen, setFullscreen] = useState(false);
  const [showConfidence, setShowConfidence] = useState(true);
  const [metric, setMetric] = useState<'views' | 'likes'>('views');

  const chartData = useMemo(() => {
    const histPoints = (historical || []).map(p => ({
      date: p.date,
      views: p.views,
      likes: p.likes,
      comments: p.comments,
      views_low: p.views_low,
      views_high: p.views_high,
      label: p.label,
      confidence: p.confidence,
      type: p.type,
      historical: true,
    }));

    const fcPoints = (forecast || []).map(p => ({
      date: p.date,
      views: p.views,
      likes: p.likes,
      comments: p.comments,
      views_low: p.views_low,
      views_high: p.views_high,
      label: p.label,
      confidence: p.confidence,
      type: p.type,
      historical: false,
    }));

    return [...histPoints, ...fcPoints];
  }, [historical, forecast]);

  const dataMax = useMemo(() => {
    const vals = chartData.map(d => Math.max(d.views, d.views_high || 0, d.likes));
    return Math.max(...vals, 1);
  }, [chartData]);

  const tickFormatter = useCallback((value: number) => {
    if (value >= 1000000) {
      return `${(value / 1000000).toFixed(1)}M`;
    }
    if (value >= 1000) {
      return `${(value / 1000).toFixed(0)}K`;
    }
    return value.toString();
  }, []);

  const containerClass = fullscreen
    ? 'fixed inset-4 z-50 bg-card border border-border rounded-xl shadow-2xl p-6 overflow-auto'
    : 'rounded-xl border border-border bg-card p-4';

  const chartLabel = `${metric === 'views' ? 'Views' : 'Likes'} forecast chart with ${historical.length} historical and ${forecast.length} predicted data points`;
  const chartSummary = `Chart showing ${metric === 'views' ? 'view' : 'like'} counts over time. Historical data shown as solid area, forecast as dashed line${showConfidence ? ' with confidence interval bands' : ''}.`;

  return (
    <div className={containerClass} role="figure" aria-label={chartLabel}>
      <div className="flex items-center justify-between mb-4">
        <div>
          <h3 className="text-sm font-semibold text-foreground">Views Forecast</h3>
          <p className="text-xs text-muted-foreground">Historical + predicted performance</p>
        </div>
        <div className="flex items-center gap-2" role="toolbar" aria-label="Chart controls">
          <button
            onClick={() => setMetric(m => m === 'views' ? 'likes' : 'views')}
            className="text-xs px-2 py-1 rounded bg-muted hover:bg-muted/80 text-muted-foreground font-medium"
            aria-pressed={metric === 'views'}
            aria-label={`Show ${metric === 'views' ? 'likes' : 'views'} metric`}
          >
            {metric === 'views' ? 'Views' : 'Likes'}
          </button>
          <button
            onClick={() => setShowConfidence(s => !s)}
            className={`text-xs px-2 py-1 rounded font-medium ${showConfidence ? 'bg-sidebar-primary/10 text-sidebar-primary' : 'bg-muted text-muted-foreground'}`}
            aria-pressed={showConfidence}
            aria-label={`${showConfidence ? 'Hide' : 'Show'} confidence intervals`}
          >
            Intervals
          </button>
          <button
            onClick={() => setFullscreen(s => !s)}
            className="p-1 rounded hover:bg-muted text-muted-foreground"
            aria-label={fullscreen ? 'Exit fullscreen' : 'Fullscreen'}
          >
            {fullscreen ? <Minimize2 className="w-4 h-4" /> : <Maximize2 className="w-4 h-4" />}
          </button>
        </div>
      </div>

      <div role="img" aria-label={chartLabel}>
        <p className="sr-only">{chartSummary}</p>
        <ResponsiveContainer width="100%" height={fullscreen ? 500 : height}>
          <ComposedChart data={chartData} margin={{ top: 5, right: 10, left: 0, bottom: 5 }}>
            <defs>
              <linearGradient id="colorViews" x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%" stopColor="var(--color-sidebar-primary, #6366f1)" stopOpacity={0.3} />
                <stop offset="95%" stopColor="var(--color-sidebar-primary, #6366f1)" stopOpacity={0.05} />
              </linearGradient>
              <linearGradient id="colorViewsFc" x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%" stopColor="var(--color-chart-1, #f59e0b)" stopOpacity={0.2} />
                <stop offset="95%" stopColor="var(--color-chart-1, #f59e0b)" stopOpacity={0.02} />
              </linearGradient>
            </defs>
            <CartesianGrid strokeDasharray="3 3" stroke="var(--color-border, #e5e7eb)" opacity={0.4} />
            <XAxis
              dataKey="date"
              tick={{ fontSize: 11, fill: 'var(--color-muted-foreground, #6b7280)' }}
              tickLine={false}
              axisLine={false}
              interval="preserveStartEnd"
            />
            <YAxis
              tickFormatter={tickFormatter}
              tick={{ fontSize: 11, fill: 'var(--color-muted-foreground, #6b7280)' }}
              tickLine={false}
              axisLine={false}
              width={50}
              domain={[0, dataMax * 1.2]}
            />
            <Tooltip content={<CustomTooltip />} />

            {showConfidence && forecast.length > 0 && (
              <Area
                type="monotone"
                dataKey="views_high"
                fill="var(--color-chart-1, #f59e0b)"
                stroke="none"
                fillOpacity={0.1}
                activeDot={false}
                name="Upper Bound"
              />
            )}
            {showConfidence && forecast.length > 0 && (
              <Area
                type="monotone"
                dataKey="views_low"
                fill="transparent"
                stroke="none"
                activeDot={false}
                name="Lower Bound"
              />
            )}

            <Area
              type="monotone"
              dataKey={metric}
              stroke="var(--color-sidebar-primary, #6366f1)"
              fill="url(#colorViews)"
              strokeWidth={2}
              dot={false}
              activeDot={{ r: 4, strokeWidth: 0 }}
              name={metric === 'views' ? 'Views' : 'Likes'}
              connectNulls={false}
            />

            {chartData.some(d => !d.historical) && (
              <Line
                type="monotone"
                dataKey={metric}
                stroke="var(--color-chart-1, #f59e0b)"
                strokeWidth={2}
                strokeDasharray="5 5"
                dot={{ r: 3, fill: 'var(--color-chart-1, #f59e0b)' }}
                activeDot={{ r: 5 }}
                name="Forecast"
                connectNulls={true}
              />
            )}

            <Legend
              wrapperStyle={{ fontSize: '11px', color: 'var(--color-muted-foreground, #6b7280)' }}
            />
          </ComposedChart>
        </ResponsiveContainer>
      </div>

      {forecast.length > 0 && (
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 mt-4 pt-4 border-t border-border" role="list" aria-label="Forecast summary">
          {forecast.map((f, i) => (
            <div key={i} className="text-center p-2 rounded-lg bg-muted/30" role="listitem">
              <p className="text-xs text-muted-foreground">{f.label || f.date}</p>
              <p className="text-sm font-bold text-foreground" aria-label={`Predicted views: ${f.views?.toLocaleString() || 'N/A'}`}>
                {f.views?.toLocaleString() || '—'}
              </p>
              {f.views_low && f.views_high && (
                <p className="text-[10px] text-muted-foreground" aria-label={`Range: ${f.views_low.toLocaleString()} to ${f.views_high.toLocaleString()}`}>
                  {f.views_low.toLocaleString()} – {f.views_high.toLocaleString()}
                </p>
              )}
              {f.confidence !== undefined && (
                <p className="text-[10px] text-muted-foreground" aria-label={`Confidence: ${(f.confidence * 100).toFixed(0)} percent`}>
                  {(f.confidence * 100).toFixed(0)}% conf
                </p>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

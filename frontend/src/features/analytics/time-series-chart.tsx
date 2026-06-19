"use client";

import { useState, useEffect, useRef } from "react";
import {
  AreaChart,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
} from "recharts";
import { Card, CardContent } from "@/components/ui/card";
import { cn } from "@/lib/utils";
import type { TimeSeriesPoint } from "@/types/api";

export type MetricKey = "views" | "likes" | "comments";

interface TimeSeriesChartProps {
  data: TimeSeriesPoint[];
  title: string;
  selectedMetrics?: MetricKey[];
  onMetricsChange?: (metrics: MetricKey[]) => void;
}

const METRIC_CONFIG: Record<MetricKey, { label: string; gradientId: string; chartVar: string }> = {
  views: { label: "Views", gradientId: "viewsGradient", chartVar: "--chart-1" },
  likes: { label: "Likes", gradientId: "likesGradient", chartVar: "--chart-2" },
  comments: { label: "Comments", gradientId: "commentsGradient", chartVar: "--chart-3" },
};

function formatDate(dateStr: string): string {
  const date = new Date(dateStr);
  return date.toLocaleDateString("en-US", { month: "short", day: "numeric" });
}

function formatNumber(value: number): string {
  if (value >= 1_000_000) return `${(value / 1_000_000).toFixed(1)}M`;
  if (value >= 1_000) return `${(value / 1_000).toFixed(1)}K`;
  return value.toLocaleString();
}

interface TooltipPayloadEntry {
  name: string;
  value: number;
  color: string;
  dataKey: string;
}

function CustomTooltip({
  active,
  payload,
  label,
}: {
  active?: boolean;
  payload?: TooltipPayloadEntry[];
  label?: string;
}) {
  if (!active || !payload || !payload.length) return null;

  const metrics = payload.map((entry) => ({
    key: entry.dataKey as MetricKey,
    value: entry.value,
    color: entry.color,
  }));

  return (
    <div className="rounded-xl border border-white/10 bg-card/95 backdrop-blur-md px-4 py-3 shadow-2xl min-w-[180px]">
      <p className="mb-2.5 text-xs font-semibold tracking-wide text-muted-foreground">
        {label ? formatDate(label) : ""}
      </p>
      <div className="space-y-1.5">
        {metrics.map((m) => {
          const config = METRIC_CONFIG[m.key];
          return (
            <div key={m.key} className="flex items-center justify-between gap-6">
              <div className="flex items-center gap-2">
                <div
                  className="h-2 w-2 rounded-full"
                  style={{ backgroundColor: m.color }}
                />
                <span className="text-xs font-medium text-muted-foreground">
                  {config?.label ?? m.key}
                </span>
              </div>
              <span className="text-xs font-bold tabular-nums text-foreground">
                {m.value.toLocaleString()}
              </span>
            </div>
          );
        })}
      </div>
    </div>
  );
}

export function TimeSeriesChart({
  data,
  title,
  selectedMetrics = ["views", "likes", "comments"],
  onMetricsChange,
}: TimeSeriesChartProps) {
  const [mounted, setMounted] = useState(false);
  const containerRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    setMounted(true);
  }, []);

  if (!mounted) {
    return (
      <Card>
        <CardContent className="p-6">
          <div ref={containerRef} className="min-h-[350px] w-full" />
        </CardContent>
      </Card>
    );
  }

  const chartData = data.map((point) => ({
    ...point,
    formattedDate: formatDate(point.date),
  }));

  const metricList = Object.entries(METRIC_CONFIG) as [MetricKey, typeof METRIC_CONFIG[MetricKey]][];

  return (
    <Card>
      <CardContent className="p-6">
        <div className="mb-6 flex flex-wrap items-center justify-between gap-3">
          <h3 className="text-sm font-semibold text-foreground">
            {title}
          </h3>
          {onMetricsChange && (
            <div className="flex gap-1.5">
              {metricList.map(([key, config]) => {
                const isSelected = selectedMetrics.includes(key);
                return (
                  <button
                    key={key}
                    onClick={() => {
                      if (selectedMetrics.length === 1 && isSelected) return;
                      const next = isSelected
                        ? selectedMetrics.filter((m) => m !== key)
                        : [...selectedMetrics, key];
                      onMetricsChange(next);
                    }}
                    className={cn(
                      "rounded-lg px-2.5 py-1 text-xs font-medium transition-all duration-200",
                      isSelected
                        ? "bg-primary/15 text-primary ring-1 ring-primary/30"
                        : "text-muted-foreground hover:bg-accent hover:text-foreground"
                    )}
                  >
                    {config.label}
                  </button>
                );
              })}
            </div>
          )}
        </div>
        <div className="min-h-[350px] w-full">
          <ResponsiveContainer width="100%" height={350}>
            <AreaChart
              data={chartData}
              margin={{ top: 5, right: 8, left: -20, bottom: 0 }}
            >
              <defs>
                {metricList.map(([key, config]) => (
                  <linearGradient
                    key={config.gradientId}
                    id={config.gradientId}
                    x1="0"
                    y1="0"
                    x2="0"
                    y2="1"
                  >
                    <stop offset="0%" stopColor={`var(${config.chartVar})`} stopOpacity={0.35} />
                    <stop offset="100%" stopColor={`var(${config.chartVar})`} stopOpacity={0} />
                  </linearGradient>
                ))}
              </defs>
              <CartesianGrid
                strokeDasharray="3 3"
                stroke="var(--border)"
                vertical={false}
                strokeOpacity={0.4}
              />
              <XAxis
                dataKey="date"
                tickFormatter={formatDate}
                tick={{ fontSize: 11, fill: "var(--muted-foreground)" }}
                axisLine={false}
                tickLine={false}
                minTickGap={50}
                dy={8}
              />
              <YAxis
                tickFormatter={formatNumber}
                tick={{ fontSize: 11, fill: "var(--muted-foreground)" }}
                axisLine={false}
                tickLine={false}
                width={45}
                dx={-4}
              />
              <Tooltip
                content={<CustomTooltip />}
                cursor={{ stroke: "var(--muted-foreground)", strokeWidth: 1, strokeOpacity: 0.3, strokeDasharray: "4 4" }}
              />
              {metricList.map(([key, config]) => {
                if (!selectedMetrics.includes(key)) return null;
                return (
                  <Area
                    key={key}
                    type="monotone"
                    dataKey={key}
                    stroke={`var(${config.chartVar})`}
                    strokeWidth={2}
                    fill={`url(#${config.gradientId})`}
                    name={config.label}
                    isAnimationActive={mounted}
                    animationDuration={800}
                    animationEasing="ease-out"
                  />
                );
              })}
            </AreaChart>
          </ResponsiveContainer>
        </div>
      </CardContent>
    </Card>
  );
}

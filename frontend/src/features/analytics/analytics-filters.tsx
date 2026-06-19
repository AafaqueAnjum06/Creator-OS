"use client";

import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";

export type Granularity = "daily" | "weekly";

interface DailyRange {
  label: string;
  value: number;
}

interface WeeklyRange {
  label: string;
  value: number;
}

const dailyRanges: DailyRange[] = [
  { label: "7d", value: 7 },
  { label: "14d", value: 14 },
  { label: "30d", value: 30 },
  { label: "90d", value: 90 },
];

const weeklyRanges: WeeklyRange[] = [
  { label: "4w", value: 4 },
  { label: "8w", value: 8 },
  { label: "12w", value: 12 },
  { label: "24w", value: 24 },
];

interface AnalyticsFiltersProps {
  granularity: Granularity;
  onGranularityChange: (g: Granularity) => void;
  days: number;
  onDaysChange: (d: number) => void;
  weeks: number;
  onWeeksChange: (w: number) => void;
}

export function AnalyticsFilters({
  granularity,
  onGranularityChange,
  days,
  onDaysChange,
  weeks,
  onWeeksChange,
}: AnalyticsFiltersProps) {
  return (
    <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
      {/* Granularity toggle */}
      <div className="inline-flex rounded-lg border border-white/5 bg-card p-0.5">
        <button
          onClick={() => onGranularityChange("daily")}
          className={cn(
            "rounded-md px-4 py-1.5 text-sm font-medium transition-all duration-200",
            granularity === "daily"
              ? "bg-primary text-primary-foreground shadow-sm"
              : "text-muted-foreground hover:text-foreground"
          )}
        >
          Daily
        </button>
        <button
          onClick={() => onGranularityChange("weekly")}
          className={cn(
            "rounded-md px-4 py-1.5 text-sm font-medium transition-all duration-200",
            granularity === "weekly"
              ? "bg-primary text-primary-foreground shadow-sm"
              : "text-muted-foreground hover:text-foreground"
          )}
        >
          Weekly
        </button>
      </div>

      {/* Date range selector */}
      <div className="flex gap-1.5">
        {granularity === "daily"
          ? dailyRanges.map((range) => (
              <Button
                key={range.value}
                variant={days === range.value ? "default" : "outline"}
                size="sm"
                onClick={() => onDaysChange(range.value)}
              >
                {range.label}
              </Button>
            ))
          : weeklyRanges.map((range) => (
              <Button
                key={range.value}
                variant={weeks === range.value ? "default" : "outline"}
                size="sm"
                onClick={() => onWeeksChange(range.value)}
              >
                {range.label}
              </Button>
            ))}
      </div>
    </div>
  );
}

import type { LucideIcon } from "lucide-react";
import { Card, CardContent } from "@/components/ui/card";
import { AnimatedCounter } from "@/components/animated-counter";
import { TrendingUp, TrendingDown } from "lucide-react";

interface StatCardProps {
  label: string;
  value: number;
  icon: LucideIcon;
  trend?: number;
  formatter?: (n: number) => string;
  className?: string;
}

export function StatCard({
  label,
  value,
  icon: Icon,
  trend,
  formatter,
  className = "",
}: StatCardProps) {
  return (
    <Card className={className}>
      <CardContent className="p-5">
        <div className="flex items-center justify-between">
          <p className="text-xs font-medium uppercase tracking-wider text-muted-foreground">
            {label}
          </p>
          <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-primary/10">
            <Icon className="h-4 w-4 text-primary" />
          </div>
        </div>
        <div className="mt-2">
          <AnimatedCounter
            value={value}
            formatter={formatter}
            className="text-2xl font-bold tracking-tight text-foreground"
          />
        </div>
        {trend !== undefined && (
          <div className="mt-2 flex items-center gap-1.5">
            <div className={`flex items-center gap-0.5 rounded-full px-2 py-0.5 text-xs font-medium ${
              trend >= 0
                ? "bg-emerald-500/10 text-emerald-400"
                : "bg-red-500/10 text-red-400"
            }`}>
              {trend >= 0 ? (
                <TrendingUp className="h-3 w-3" />
              ) : (
                <TrendingDown className="h-3 w-3" />
              )}
              {trend >= 0 ? "+" : ""}
              {trend.toFixed(1)}%
            </div>
            <span className="text-xs text-muted-foreground">
              vs last period
            </span>
          </div>
        )}
      </CardContent>
    </Card>
  );
}

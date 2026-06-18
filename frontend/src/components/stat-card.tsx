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
    <Card className={`transition-all hover:shadow-lg hover:shadow-primary/5 ${className}`}>
      <CardContent className="p-6">
        <div className="flex items-center justify-between">
          <p className="text-sm font-medium text-muted-foreground">
            {label}
          </p>
          <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-primary/10">
            <Icon className="h-4 w-4 text-primary" />
          </div>
        </div>
        <div className="mt-3">
          <AnimatedCounter
            value={value}
            formatter={formatter}
            className="text-3xl font-bold text-foreground"
          />
        </div>
        {trend !== undefined && (
          <div className="mt-2 flex items-center gap-1">
            {trend >= 0 ? (
              <TrendingUp className="h-3.5 w-3.5 text-green-400" />
            ) : (
              <TrendingDown className="h-3.5 w-3.5 text-red-400" />
            )}
            <span
              className={`text-xs font-medium ${trend >= 0 ? "text-green-400" : "text-red-400"}`}
            >
              {trend >= 0 ? "+" : ""}
              {trend.toFixed(1)}%
            </span>
            <span className="text-xs text-muted-foreground">
              vs last period
            </span>
          </div>
        )}
      </CardContent>
    </Card>
  );
}

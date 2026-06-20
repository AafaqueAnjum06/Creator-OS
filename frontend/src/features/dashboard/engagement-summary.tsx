import { Card, CardContent } from "@/components/ui/card";
import { Eye, ThumbsUp, MessageSquare } from "lucide-react";
import type { TotalsData } from "@/types/api";

interface EngagementSummaryProps {
  totals: TotalsData;
}

export function EngagementSummary({ totals }: EngagementSummaryProps) {
  const items = [
    {
      label: "Total Views",
      value: totals.views,
      icon: Eye,
      color: "text-blue-400",
      bg: "bg-blue-400/10",
    },
    {
      label: "Total Likes",
      value: totals.likes,
      icon: ThumbsUp,
      color: "text-green-400",
      bg: "bg-green-400/10",
    },
    {
      label: "Total Comments",
      value: totals.comments,
      icon: MessageSquare,
      color: "text-purple-400",
      bg: "bg-purple-400/10",
    },
  ];

  return (
    <Card>
      <CardContent className="p-5">
        <h3 className="mb-4 text-xs font-semibold uppercase tracking-wider text-muted-foreground">
          Engagement Overview
        </h3>
        <div className="space-y-3">
          {items.map((item) => {
            const Icon = item.icon;
            return (
              <div
                key={item.label}
                className="flex items-center justify-between rounded-lg p-2 transition-colors hover:bg-accent/50"
              >
                <div className="flex items-center gap-3">
                  <div
                    className={`flex h-8 w-8 items-center justify-center rounded-lg ${item.bg} ring-1 ring-white/5`}
                  >
                    <Icon className={`h-4 w-4 ${item.color}`} />
                  </div>
                  <span className="text-sm text-muted-foreground">
                    {item.label}
                  </span>
                </div>
                <span className="text-sm font-semibold tabular-nums text-foreground">
                  {item.value.toLocaleString()}
                </span>
              </div>
            );
          })}
        </div>
      </CardContent>
    </Card>
  );
}

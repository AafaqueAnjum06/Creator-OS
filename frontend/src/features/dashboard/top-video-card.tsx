import { Card, CardContent } from "@/components/ui/card";
import { Trophy, Eye, ThumbsUp, MessageSquare } from "lucide-react";
import type { TopVideoSummary } from "@/types/api";

interface TopVideoCardProps {
  video: TopVideoSummary;
}

export function TopVideoCard({ video }: TopVideoCardProps) {
  return (
    <Card>
      <CardContent className="p-6">
        <div className="mb-4 flex items-center gap-2">
          <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-amber-500/10">
            <Trophy className="h-4 w-4 text-amber-400" />
          </div>
          <h3 className="font-semibold text-foreground">
            Top Performing Video
          </h3>
        </div>
        <p className="mb-4 line-clamp-2 text-sm font-medium text-foreground">
          {video.title}
        </p>
        <div className="flex flex-wrap gap-4 text-sm text-muted-foreground">
          <span className="flex items-center gap-1">
            <Eye className="h-3.5 w-3.5" />
            {video.views.toLocaleString()} views
          </span>
        </div>
      </CardContent>
    </Card>
  );
}

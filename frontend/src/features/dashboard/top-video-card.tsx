import { Card, CardContent } from "@/components/ui/card";
import { Trophy, Eye, ThumbsUp, MessageSquare } from "lucide-react";
import type { TopVideoSummary } from "@/types/api";

interface TopVideoCardProps {
  video: TopVideoSummary;
}

export function TopVideoCard({ video }: TopVideoCardProps) {
  return (
    <Card>
      <CardContent className="p-5">
        <div className="mb-4 flex items-center gap-2">
          <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-amber-500/10 ring-1 ring-amber-500/20">
            <Trophy className="h-4 w-4 text-amber-400" />
          </div>
          <h3 className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">
            Top Performing Video
          </h3>
        </div>
        <p className="mb-4 line-clamp-2 text-sm font-medium leading-snug text-foreground">
          {video.title}
        </p>
        <div className="flex flex-wrap gap-3 text-xs text-muted-foreground">
          <span className="flex items-center gap-1.5 rounded-md bg-blue-500/10 px-2 py-1 text-blue-400">
            <Eye className="h-3 w-3" />
            {video.views.toLocaleString()} views
          </span>
          <span className="flex items-center gap-1.5 rounded-md bg-purple-500/10 px-2 py-1 text-purple-400">
            <ThumbsUp className="h-3 w-3" />
            {video.likes.toLocaleString()} likes
          </span>
          <span className="flex items-center gap-1.5 rounded-md bg-cyan-500/10 px-2 py-1 text-cyan-400">
            <MessageSquare className="h-3 w-3" />
            {video.comments.toLocaleString()} comments
          </span>
        </div>
      </CardContent>
    </Card>
  );
}

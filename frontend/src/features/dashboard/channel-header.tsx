import { Card, CardContent } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { CheckCircle2 } from "lucide-react";
import type { OverviewData } from "@/types/api";

interface ChannelHeaderProps {
  data: OverviewData;
}

export function ChannelHeader({ data }: ChannelHeaderProps) {
  return (
    <Card>
      <CardContent className="flex flex-col gap-4 p-6 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex items-center gap-4">
          <div className="flex h-14 w-14 items-center justify-center rounded-full bg-primary/10 text-xl font-bold text-primary">
            {data.channel.title.charAt(0).toUpperCase()}
          </div>
          <div>
            <div className="flex items-center gap-2">
              <h2 className="text-xl font-bold text-foreground">
                {data.channel.title}
              </h2>
              <Badge variant="secondary" className="gap-1">
                <CheckCircle2 className="h-3 w-3" />
                Connected
              </Badge>
            </div>
            <p className="text-sm text-muted-foreground">
              {data.channel.subscribers.toLocaleString()} subscribers
              {" \u00B7 "}
              {data.channel.videos.toLocaleString()} videos
            </p>
          </div>
        </div>
      </CardContent>
    </Card>
  );
}

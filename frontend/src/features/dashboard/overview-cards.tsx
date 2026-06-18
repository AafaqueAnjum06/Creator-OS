import { Users, Eye, ThumbsUp, Video } from "lucide-react";
import { StatCard } from "@/components/stat-card";
import type { OverviewData } from "@/types/api";

interface OverviewCardsProps {
  data: OverviewData;
}

export function OverviewCards({ data }: OverviewCardsProps) {
  return (
    <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
      <StatCard
        label="Subscribers"
        value={data.channel.subscribers}
        icon={Users}
      />
      <StatCard
        label="Total Views"
        value={data.totals.views}
        icon={Eye}
      />
      <StatCard
        label="Total Likes"
        value={data.totals.likes}
        icon={ThumbsUp}
      />
      <StatCard
        label="Total Videos"
        value={data.channel.videos}
        icon={Video}
      />
    </div>
  );
}

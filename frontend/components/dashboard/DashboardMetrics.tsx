import { Eye, ThumbsUp, MessageSquare, Users } from 'lucide-react';

import type { OverviewData } from '@/lib/api/endpoints';

import { DataCard } from '../ui/DataCard';

interface DashboardMetricsProps {
  overview?: OverviewData;
  isLoading?: boolean;
}

export default function DashboardMetrics({ overview, isLoading }: DashboardMetricsProps) {
  const metrics = [
    {
      title: 'Total Views',
      value: overview?.totals?.views?.toLocaleString() || '0',
      icon: <Eye className="w-5 h-5" />,
      description: 'Across all videos',
    },
    {
      title: 'Total Likes',
      value: overview?.totals?.likes?.toLocaleString() || '0',
      icon: <ThumbsUp className="w-5 h-5" />,
      description: 'Engagement metric',
    },
    {
      title: 'Total Comments',
      value: overview?.totals?.comments?.toLocaleString() || '0',
      icon: <MessageSquare className="w-5 h-5" />,
      description: 'Community interaction',
    },
    {
      title: 'Subscribers',
      value: overview?.channel?.subscribers?.toLocaleString() || '0',
      icon: <Users className="w-5 h-5" />,
      description: 'Current channel subscribers',
    },
  ];

  return (
    <div className="space-y-4">
      <h2 className="text-xl font-semibold text-foreground">Channel Metrics</h2>
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {metrics.map((metric, idx) => (
          <DataCard
            key={idx}
            title={metric.title}
            value={metric.value}
            icon={metric.icon}
            description={metric.description}
            isLoading={isLoading}
            variant={idx % 2 === 0 ? 'default' : 'highlight'}
          />
        ))}
      </div>
    </div>
  );
}

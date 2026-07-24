import { BarChart3, Users, TrendingUp, Eye } from 'lucide-react';

import type { ExecutivePrediction } from '@/lib/api/endpoints';

interface PredictionCardProps {
  label: string;
  icon: 'eye' | 'users' | 'trending';
  prediction: ExecutivePrediction;
}

const icons = {
  eye: Eye,
  users: Users,
  trending: TrendingUp,
};

function getValue(data: Record<string, unknown> | undefined, key: string): number | null {
  if (!data) {return null;}
  const v = data[key];
  if (typeof v === 'number') {return v;}
  return null;
}

function getConfidenceInterval(data: Record<string, unknown> | undefined): { low: number; high: number } | null {
  if (!data) {return null;}
  const ci = data.confidence_interval;
  if (ci && typeof ci === 'object' && 'low' in (ci as object) && 'high' in (ci as object)) {
    const c = ci as Record<string, unknown>;
    return { low: Number(c.low ?? 0), high: Number(c.high ?? 0) };
  }
  if (ci && typeof ci === 'object' && 'views_low' in (ci as object) && 'views_high' in (ci as object)) {
    const c = ci as Record<string, unknown>;
    return { low: Number(c.views_low ?? 0), high: Number(c.views_high ?? 0) };
  }
  return null;
}

export default function PredictionCard({ label, icon, prediction }: PredictionCardProps) {
  const Icon = icons[icon];
  const data = prediction.available ? (prediction.data as Record<string, unknown> | undefined) : undefined;
  const interval = getConfidenceInterval(data);
  const confidence = getValue(data, 'confidence');
  const predictedViews = getValue(data, 'predicted_views') ?? getValue(data, 'predicted_total_views');
  const predictedSubGain = getValue(data, 'predicted_subscriber_gain');
  const predictedRevenue = getValue(data, 'predicted_revenue');
  const predictedUploads = getValue(data, 'predicted_uploads');
  const explanation = data?.explanation as string | undefined;

  if (!prediction.available) {
    return (
      <div className="rounded-xl border border-border/50 bg-card p-4">
        <div className="flex items-center gap-2 mb-2">
          <div className="p-1.5 rounded-lg bg-muted">
            <Icon className="w-4 h-4 text-muted-foreground" />
          </div>
          <span className="text-xs font-semibold text-muted-foreground uppercase">{label}</span>
        </div>
        <p className="text-xs text-muted-foreground">{prediction.reason || 'Insufficient data'}</p>
      </div>
    );
  }

  return (
    <div className="rounded-xl border border-border/50 bg-card p-4">
      <div className="flex items-center gap-2 mb-3">
        <div className="p-1.5 rounded-lg bg-sidebar-primary/10">
          <Icon className="w-4 h-4 text-sidebar-primary" />
        </div>
        <span className="text-xs font-semibold text-muted-foreground uppercase">{label}</span>
        {confidence !== null && (
          <span className="text-xs text-muted-foreground ml-auto">
            {Math.round(confidence * 100)}% confidence
          </span>
        )}
      </div>

      <div className="space-y-2">
        {interval && (
          <>
            <div className="flex items-center justify-between">
              <span className="text-xs text-muted-foreground">Expected</span>
              <span className="text-sm font-bold">
                {predictedViews?.toLocaleString() || '—'}
              </span>
            </div>
            <div className="flex items-center justify-between">
              <span className="text-xs text-muted-foreground">Range</span>
              <span className="text-xs font-medium">
                {interval.low.toLocaleString()} – {interval.high.toLocaleString()}
              </span>
            </div>
          </>
        )}

        {predictedSubGain !== null && (
          <div className="flex items-center justify-between">
            <span className="text-xs text-muted-foreground">Subscriber gain</span>
            <span className="text-sm font-bold">+{predictedSubGain.toLocaleString()}</span>
          </div>
        )}

        {predictedRevenue !== null && (
          <div className="flex items-center justify-between">
            <span className="text-xs text-muted-foreground">Est. revenue</span>
            <span className="text-sm font-bold">${predictedRevenue.toFixed(0)}</span>
          </div>
        )}

        {predictedUploads !== null && (
          <div className="flex items-center justify-between">
            <span className="text-xs text-muted-foreground">Expected uploads</span>
            <span className="text-sm font-bold">{predictedUploads}/month</span>
          </div>
        )}

        {explanation && (
          <p className="text-xs text-muted-foreground mt-2 pt-2 border-t border-border/50">{explanation}</p>
        )}
      </div>
    </div>
  );
}

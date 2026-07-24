'use client';

import { Upload, TrendingUp, AlertTriangle, Info } from 'lucide-react';
import { useMemo } from 'react';

const EVENT_ICONS: Record<string, typeof Upload> = {
  upload: Upload,
  opportunity: TrendingUp,
  risk: AlertTriangle,
  warning: AlertTriangle,
  trend_change: TrendingUp,
};

const EVENT_COLORS: Record<string, string> = {
  upload: 'bg-blue-500/10 border-blue-500/20 text-blue-600',
  opportunity: 'bg-emerald-500/10 border-emerald-500/20 text-emerald-600',
  risk: 'bg-red-500/10 border-red-500/20 text-red-500',
  warning: 'bg-amber-500/10 border-amber-500/20 text-amber-600',
  trend_change: 'bg-purple-500/10 border-purple-500/20 text-purple-600',
};

interface TimelineEvent {
  date: string;
  type: string;
  title: string;
  description: string;
  metrics?: Record<string, number | string>;
  impact?: string;
}

interface TimelineIntelligenceProps {
  events: TimelineEvent[];
}

export default function TimelineIntelligence({ events }: TimelineIntelligenceProps) {
  const grouped = useMemo(() => {
    const groups: Record<string, TimelineEvent[]> = {};
    for (const e of events) {
      if (!e.date) {
        continue;
      }
      const day = e.date.slice(0, 10);
      if (!groups[day]) {
        groups[day] = [];
      }
      groups[day].push(e);
    }
    return Object.entries(groups)
      .sort(([a], [b]) => b.localeCompare(a))
      .slice(0, 20);
  }, [events]);

  if (events.length === 0) {
    return (
      <div className="rounded-xl border border-dashed border-muted-foreground/20 bg-muted/10 p-8 text-center">
        <Info className="w-8 h-8 text-muted-foreground/40 mx-auto mb-2" />
        <p className="text-sm text-muted-foreground">No timeline events yet</p>
        <p className="text-xs text-muted-foreground/60 mt-1">Events will appear as you upload and analyze content</p>
      </div>
    );
  }

  return (
    <div className="rounded-xl border border-border bg-card p-5" role="region" aria-label={`Intelligence timeline with ${events.length} events`}>
      <h3 className="text-sm font-semibold text-foreground mb-1">Intelligence Timeline</h3>
      <p className="text-xs text-muted-foreground mb-4">Chronological view of uploads, risks, and opportunities</p>

      <div className="relative">
        <div className="absolute left-4 top-0 bottom-0 w-px bg-border" aria-hidden="true" />

        <ol className="space-y-4" aria-label="Timeline events">
          {grouped.map(([date, dayEvents]) => (
            <li key={date}>
              <p className="text-[10px] font-semibold text-muted-foreground uppercase mb-2 ml-10">
                {new Date(date).toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' })}
              </p>
              <ul className="space-y-2">
                {dayEvents.map((event, i) => {
                  const Icon = EVENT_ICONS[event.type] || Info;
                  const colorClass = EVENT_COLORS[event.type] || 'bg-muted border-border text-muted-foreground';

                  return (
                    <li key={`${date}-${i}`} className="relative flex items-start gap-3 ml-0 mb-2">
                      <div className={`absolute left-[-16px] p-1 rounded-full border ${colorClass}`} aria-hidden="true">
                        <Icon className="w-3 h-3" />
                      </div>
                      <div className="flex-1 ml-8 p-3 rounded-lg border border-border/50 bg-muted/20">
                        <div className="flex items-start justify-between gap-2">
                          <p className="text-xs font-semibold text-foreground">{event.title}</p>
                          <span className={`text-[10px] px-1.5 py-0.5 rounded font-medium ${
                            event.impact === 'growth_opportunity' ? 'bg-emerald-500/10 text-emerald-600' :
                            event.impact === 'risk_warning' ? 'bg-red-500/10 text-red-500' :
                            event.impact === 'content_warning' ? 'bg-amber-500/10 text-amber-600' :
                            'bg-muted text-muted-foreground'
                          }`} aria-label={`Impact: ${event.impact?.replace(/_/g, ' ') || 'event'}`}>
                            {event.impact?.replace(/_/g, ' ') || 'event'}
                          </span>
                        </div>
                        <p className="text-xs text-muted-foreground mt-1">{event.description}</p>
                        {event.metrics && Object.keys(event.metrics).length > 0 && (
                          <div className="flex flex-wrap gap-2 mt-2">
                            {Object.entries(event.metrics).map(([key, value]) => (
                              <span key={key} className="text-[10px] text-muted-foreground bg-background/50 px-1.5 py-0.5 rounded">
                                {key.replace(/_/g, ' ')}: {typeof value === 'number' ? value.toLocaleString() : value}
                              </span>
                            ))}
                          </div>
                        )}
                      </div>
                    </li>
                  );
                })}
              </ul>
            </li>
          ))}
        </ol>
      </div>
    </div>
  );
}

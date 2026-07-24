'use client';

import { Beaker } from 'lucide-react';

import { usePageView } from '@/lib/hooks/usePageView';

export default function ExperimentsPage() {
  usePageView('experiments_viewed');

  return (
    <div className="space-y-6">
      <div className="flex items-center gap-3">
        <Beaker className="w-8 h-8 text-primary" />
        <h1 className="text-3xl font-bold text-balance">Experiments</h1>
      </div>

      <div data-testid="empty-state" className="bg-muted/30 border border-dashed border-muted-foreground/20 rounded-lg p-12 text-center">
        <Beaker className="w-12 h-12 text-muted-foreground/40 mx-auto mb-4" />
        <h3 className="font-semibold text-lg mb-2">Coming Soon</h3>
        <p className="text-sm text-muted-foreground max-w-md mx-auto">
          Track and analyze your content experiments to optimize performance.
          This feature is being built — check back soon!
        </p>
      </div>
    </div>
  );
}

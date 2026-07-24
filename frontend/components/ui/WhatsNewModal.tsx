'use client';

import { X, Sparkles } from 'lucide-react';
import { useEffect, useState } from 'react';

import { changelog, CURRENT_VERSION } from '@/lib/changelog';
import { useFocusTrap } from '@/lib/hooks/useFocusTrap';
import { useAppStore } from '@/lib/store/useAppStore';

export function WhatsNewModal() {
  const { seenChangelogVersion, setSeenChangelogVersion } = useAppStore();
  const [open, setOpen] = useState(false);
  const dialogRef = useFocusTrap(open);

  useEffect(() => {
    if (seenChangelogVersion !== CURRENT_VERSION) {
      setOpen(true);
    }
  }, [seenChangelogVersion]);

  function handleClose() {
    setSeenChangelogVersion(CURRENT_VERSION);
    setOpen(false);
  }

  if (!open) {return null;}

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center">
      <div role="button" tabIndex={0} className="absolute inset-0 bg-black/50" onClick={handleClose} onKeyDown={(e) => { if (e.key === 'Enter' || e.key === ' ') { handleClose(); } }} />
      <div ref={dialogRef} className="relative bg-card border border-border rounded-xl shadow-2xl max-w-lg w-full mx-4 max-h-[80vh] flex flex-col">
        <div className="flex items-center justify-between px-6 pt-6 pb-2">
          <div className="flex items-center gap-3">
            <div className="w-8 h-8 rounded-full bg-sidebar-primary/10 flex items-center justify-center">
              <Sparkles className="w-4 h-4 text-sidebar-primary" />
            </div>
            <div>
              <h2 className="text-lg font-bold text-foreground">What&apos;s New</h2>
              <p className="text-xs text-muted-foreground">{CURRENT_VERSION}</p>
            </div>
          </div>
          <button
            onClick={handleClose}
            className="p-1.5 rounded-md hover:bg-muted transition-colors"
            aria-label="Close"
          >
            <X className="w-5 h-5 text-muted-foreground" />
          </button>
        </div>
        <div className="overflow-y-auto px-6 py-4 space-y-5">
          {changelog.map((entry) => (
            <div key={entry.version}>
              <div className="flex items-baseline gap-2 mb-2">
                <span className="text-sm font-semibold text-foreground">{entry.title}</span>
                <span className="text-xs text-muted-foreground">{entry.version} · {entry.date}</span>
              </div>
              <ul className="space-y-1">
                {entry.items.map((item, i) => (
                  <li key={i} className="text-xs text-muted-foreground flex items-start gap-2">
                    <span className="text-sidebar-primary mt-0.5">•</span>
                    <span>{item}</span>
                  </li>
                ))}
              </ul>
            </div>
          ))}
        </div>
        <div className="px-6 pb-6 pt-2">
          <button
            onClick={handleClose}
            className="w-full py-2 rounded-lg bg-sidebar-primary text-sidebar-primary-foreground text-sm font-medium hover:opacity-90 transition-opacity"
          >
            Got it
          </button>
        </div>
      </div>
    </div>
  );
}

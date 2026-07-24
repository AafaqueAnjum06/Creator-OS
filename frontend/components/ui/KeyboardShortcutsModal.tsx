'use client';

import { useState, useEffect } from 'react';

import { useFocusTrap } from '@/lib/hooks/useFocusTrap';

const shortcuts = [
  { keys: '?', description: 'Toggle this help modal' },
  { keys: 'g then d', description: 'Go to Dashboard' },
  { keys: 'g then v', description: 'Go to Videos' },
  { keys: 'g then b', description: 'Go to Creator Brain' },
  { keys: 'g then g', description: 'Go to Growth' },
  { keys: 'g then i', description: 'Go to Ideas' },
  { keys: 'g then s', description: 'Go to Settings' },
  { keys: 'Esc', description: 'Close modal or dialog' },
];

export function KeyboardShortcutsModal() {
  const [open, setOpen] = useState(false);
  const dialogRef = useFocusTrap(open);

  useEffect(() => {
    function handleKeyDown(e: KeyboardEvent) {
      if (e.key === '?' && !e.metaKey && !e.ctrlKey && !e.shiftKey) {
        const tag = (e.target as HTMLElement)?.tagName;
        if (tag === 'INPUT' || tag === 'TEXTAREA') {return;}
        e.preventDefault();
        setOpen((prev) => !prev);
      }
      if (e.key === 'Escape' && open) {
        setOpen(false);
      }
    }
    document.addEventListener('keydown', handleKeyDown);
    return () => document.removeEventListener('keydown', handleKeyDown);
  }, [open]);

  if (!open) {return null;}

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center">
      <div role="button" tabIndex={0} className="absolute inset-0 bg-black/50" onClick={() => setOpen(false)} onKeyDown={(e) => { if (e.key === 'Enter' || e.key === ' ') { setOpen(false); } }} />
      <div ref={dialogRef} className="relative bg-card border border-border rounded-xl shadow-2xl max-w-sm w-full mx-4" role="dialog" aria-modal="true" aria-label="Keyboard shortcuts">
        <div className="px-5 pt-5 pb-3">
          <h2 className="text-base font-bold text-foreground">Keyboard Shortcuts</h2>
          <p className="text-xs text-muted-foreground mt-0.5">Press ? to toggle this window</p>
        </div>
        <div className="px-5 pb-4 space-y-1">
          {shortcuts.map((s) => (
            <div key={s.keys} className="flex items-center justify-between py-1.5">
              <span className="text-xs text-muted-foreground">{s.description}</span>
              <kbd className="text-xs px-2 py-0.5 rounded bg-muted text-foreground font-mono border border-border">
                {s.keys}
              </kbd>
            </div>
          ))}
        </div>
        <div className="px-5 pb-5">
          <button
            onClick={() => setOpen(false)}
            className="w-full py-2 rounded-lg bg-sidebar-primary text-sidebar-primary-foreground text-sm font-medium hover:opacity-90 transition-opacity"
          >
            Got it
          </button>
        </div>
      </div>
    </div>
  );
}

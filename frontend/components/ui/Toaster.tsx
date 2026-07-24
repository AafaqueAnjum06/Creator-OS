'use client';

import { AlertCircle, CheckCircle2, Info, AlertTriangle, X } from 'lucide-react';
import { useEffect, useRef } from 'react';

import { useToastStore, type ToastType } from '@/lib/store/useToastStore';

const iconMap: Record<ToastType, typeof AlertCircle> = {
  success: CheckCircle2,
  error: AlertCircle,
  info: Info,
  warning: AlertTriangle,
};

const colorMap: Record<ToastType, string> = {
  success: 'border-green-500/30 bg-green-500/10 text-green-700 dark:text-green-400',
  error: 'border-destructive/30 bg-destructive/10 text-destructive',
  info: 'border-blue-500/30 bg-blue-500/10 text-blue-700 dark:text-blue-400',
  warning: 'border-yellow-500/30 bg-yellow-500/10 text-yellow-700 dark:text-yellow-400',
};

export function Toaster() {
  const { toasts, removeToast } = useToastStore();
  const listRef = useRef<HTMLDivElement>(null);
  const prevCount = useRef(toasts.length);

  useEffect(() => {
    if (toasts.length > prevCount.current && listRef.current) {
      const firstToast = listRef.current.querySelector('[data-toast]');
      firstToast?.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
    }
    prevCount.current = toasts.length;
  }, [toasts.length]);

  const visibleToasts = toasts.slice(0, 3);
  const overflowCount = toasts.length - 3;

  return (
    <div
      ref={listRef}
      role="region"
      aria-live="polite"
      aria-label="Notifications"
      className="fixed bottom-4 right-4 z-[100] flex flex-col-reverse gap-2 max-w-sm w-full pointer-events-none"
    >
      {overflowCount > 0 && (
        <div className="pointer-events-auto text-center text-xs text-muted-foreground bg-card border border-border rounded-lg px-3 py-1.5 shadow-sm">
          +{overflowCount} more
        </div>
      )}
      {visibleToasts.map((toast) => {
        const Icon = iconMap[toast.type];
        return (
          <div
            key={toast.id}
            data-testid="toast"
            data-toast
            role="alert"
            className={`pointer-events-auto rounded-lg border px-4 py-3 shadow-lg backdrop-blur-sm animate-in slide-in-from-right ${colorMap[toast.type]}`}
          >
            <div className="flex items-start gap-3">
              <Icon className="w-5 h-5 flex-shrink-0 mt-0.5" />
              <div className="flex-1 min-w-0">
                <p className="text-sm font-semibold">{toast.title}</p>
                {toast.message && (
                  <p className="text-xs mt-0.5 opacity-80">{toast.message}</p>
                )}
              </div>
              <button
                onClick={() => removeToast(toast.id)}
                className="flex-shrink-0 p-0.5 rounded hover:bg-black/10 dark:hover:bg-white/10 transition-colors"
                aria-label="Dismiss"
              >
                <X className="w-4 h-4" />
              </button>
            </div>
          </div>
        );
      })}
    </div>
  );
}

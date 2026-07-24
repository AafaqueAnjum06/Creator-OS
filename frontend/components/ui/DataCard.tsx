import { AlertCircle, type LucideIcon } from 'lucide-react';
import type { ReactNode } from 'react';

interface DataCardProps {
  title: string;
  value?: string | number;
  icon?: ReactNode;
  description?: string;
  confidence?: number;
  source?: string; // "estimated" | "verified"
  isLoading?: boolean;
  isEmpty?: boolean;
  children?: ReactNode;
  variant?: 'default' | 'highlight' | 'muted';
  className?: string;
}

/**
 * Reusable card for displaying creator data
 * Shows confidence score and data source (estimated vs verified)
 */
export function DataCard({
  title,
  value,
  icon,
  description,
  confidence,
  source,
  isLoading,
  isEmpty,
  children,
  variant = 'default',
  className = '',
}: DataCardProps) {
  const baseClasses =
    'rounded-lg border p-6 transition-colors';
  const variantClass = variant === 'highlight'
    ? 'bg-sidebar-primary/10 border-sidebar-primary/20'
    : variant === 'muted'
      ? 'bg-muted border-border'
      : 'bg-card border-border';

  if (isLoading) {
    return (
      <div data-testid="loading" className={`${baseClasses} ${variantClass} ${className}`}>
        <div className="flex items-start gap-3 mb-3">
          <div className="w-9 h-9 rounded-md bg-muted animate-pulse" />
          <div className="flex-1 space-y-2">
            <div className="h-3 w-24 bg-muted rounded animate-pulse" />
            <div className="h-2 w-16 bg-muted rounded animate-pulse" />
          </div>
        </div>
        <div className="h-7 w-28 bg-muted rounded animate-pulse mb-2" />
        {description && (
          <div className="h-3 w-40 bg-muted rounded animate-pulse" />
        )}
      </div>
    );
  }

  if (isEmpty) {
    return (
      <div data-testid="empty-state" className={`${baseClasses} ${variantClass} ${className}`}>
        <div className="text-center py-4">
          <p className="text-muted-foreground text-sm">{title}</p>
          <p className="text-muted-foreground text-xs mt-1">No data available</p>
        </div>
      </div>
    );
  }

  return (
    <div data-testid="data-card" className={`${baseClasses} ${variantClass} ${className}`}>
      <div className="space-y-3">
        {/* Header with icon and title */}
        <div className="flex items-start justify-between">
          <div className="flex items-start gap-3 flex-1">
            {icon && (
              <div className="p-2 rounded-md bg-sidebar-primary/10 text-sidebar-primary">
                {icon}
              </div>
            )}
            <div>
              <h3 className="text-sm font-medium text-muted-foreground">
                {title}
              </h3>
              {source && (
                <div className="flex items-center gap-1 mt-1">
                  <span
                    className={`text-xs px-2 py-0.5 rounded ${
                      source === 'verified'
                        ? 'bg-green-500/10 text-green-700 dark:text-green-400'
                        : 'bg-yellow-500/10 text-yellow-700 dark:text-yellow-400'
                    }`}
                  >
                    {source === 'verified' ? '✓ Verified' : '~ Estimated'}
                  </span>
                </div>
              )}
            </div>
          </div>
          {confidence !== undefined && (
            <div className="text-right">
              <span className="text-xs text-muted-foreground">
                {Math.round(confidence * 100)}% confidence
              </span>
            </div>
          )}
        </div>

        {/* Main value */}
        {value !== undefined && (
          <div data-testid="trend-indicator" className="text-2xl font-bold text-foreground">{value}</div>
        )}

        {/* Description */}
        {description && (
          <p className="text-sm text-muted-foreground">{description}</p>
        )}

        {/* Children (custom content) */}
        {children}
      </div>
    </div>
  );
}

/**
 * Empty state card for when no data is available
 */
export function EmptyStateCard({
  title,
  description,
  action,
}: {
  title: string;
  description: string;
  action?: ReactNode;
}) {
  return (
    <div data-testid="empty-state" className="rounded-lg border border-border bg-card p-8 text-center">
      <div className="flex justify-center mb-3">
        <AlertCircle aria-hidden="true" className="w-12 h-12 text-muted-foreground" />
      </div>
      <h3 className="font-medium text-foreground mb-1">{title}</h3>
      <p className="text-sm text-muted-foreground mb-4">{description}</p>
      {action}
    </div>
  );
}

/**
 * Unified empty state with icon, title, description, and optional action
 */
export function UnifiedEmptyState({
  icon: Icon,
  title,
  description,
  action,
  className,
}: {
  icon?: LucideIcon;
  title: string;
  description: string;
  action?: ReactNode;
  className?: string;
}) {
  const IconComponent = Icon || AlertCircle;
  return (
    <div data-testid="empty-state" className={`bg-muted/30 border border-dashed border-muted-foreground/20 rounded-lg p-12 text-center ${className || ''}`}>
      <IconComponent className="w-12 h-12 text-muted-foreground/40 mx-auto mb-4" />
      <h3 className="font-semibold text-lg mb-2">{title}</h3>
      <p className="text-sm text-muted-foreground max-w-md mx-auto mb-4">{description}</p>
      {action && <div>{action}</div>}
    </div>
  );
}

/**
 * Error state card
 */
export function ErrorCard({
  title = 'Error loading data',
  message,
  retry,
}: {
  title?: string;
  message?: string;
  retry?: () => void;
}) {
  return (
    <div data-testid="error-card" className="rounded-lg border border-destructive/20 bg-destructive/5 p-4">
      <div className="flex gap-3">
        <AlertCircle aria-hidden="true" className="w-5 h-5 text-destructive flex-shrink-0 mt-0.5" />
        <div className="flex-1">
          <h4 className="font-medium text-destructive">{title}</h4>
          {message && (
            <p className="text-sm text-destructive/80 mt-1">{message}</p>
          )}
          {retry && (
            <button
              onClick={retry}
              className="text-sm text-destructive underline hover:no-underline mt-2"
            >
              Try again
            </button>
          )}
        </div>
      </div>
    </div>
  );
}

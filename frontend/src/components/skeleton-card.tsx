import { Skeleton } from "@/components/ui/skeleton";

interface SkeletonCardProps {
  lines?: number;
  className?: string;
}

export function SkeletonCard({
  lines = 3,
  className = "",
}: SkeletonCardProps) {
  return (
    <div
      className={`rounded-xl border border-white/5 bg-card p-6 ${className}`}
    >
      <Skeleton className="mb-4 h-4 w-24" />
      <Skeleton className="mb-2 h-8 w-32" />
      {Array.from({ length: lines }).map((_, i) => (
        <Skeleton
          key={i}
          className="mt-3 h-3"
          style={{ width: `${80 - i * 15}%` }}
        />
      ))}
    </div>
  );
}

export function SkeletonTable({
  rows = 5,
}: {
  rows?: number;
}) {
  return (
    <div className="rounded-xl border border-border bg-card">
      <div className="border-b border-border p-4">
        <div className="flex gap-4">
          {Array.from({ length: 5 }).map((_, i) => (
            <Skeleton key={i} className="h-4 flex-1" />
          ))}
        </div>
      </div>
      {Array.from({ length: rows }).map((_, i) => (
        <div
          key={i}
          className="flex gap-4 border-b border-border p-4 last:border-0"
        >
          <Skeleton className="h-4 w-10 shrink-0" />
          <Skeleton className="h-4 flex-1" />
          <Skeleton className="h-4 w-16 shrink-0" />
          <Skeleton className="h-4 w-16 shrink-0" />
          <Skeleton className="h-4 w-16 shrink-0" />
        </div>
      ))}
    </div>
  );
}

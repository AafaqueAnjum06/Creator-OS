'use client';

import { Film, Image as ImageIcon } from 'lucide-react';
import Image from 'next/image';
import { useEffect, useState } from 'react';

const THUMBNAIL_QUALITIES = [
  'maxresdefault',
  'sddefault',
  'hqdefault',
  'mqdefault',
  'default',
];

function getYouTubeFallbackUrl(originalUrl: string | null, qualityIndex: number): string | null {
  if (!originalUrl || !originalUrl.includes('i.ytimg.com')) {
    return null;
  }
  const quality = THUMBNAIL_QUALITIES[qualityIndex];
  if (!quality) {
    return null;
  }
  return originalUrl.replace(/\/[^/]+\.jpg$/, `/${quality}.jpg`);
}

interface ThumbnailWithFallbackProps {
  src: string | null;
  alt: string;
  width?: number;
  height?: number;
  className?: string;
  containerClassName?: string;
  icon?: 'film' | 'image';
}

export default function ThumbnailWithFallback({
  src,
  alt,
  width = 96,
  height = 96,
  className = 'w-24 h-24 rounded object-cover flex-shrink-0',
  containerClassName = 'w-24 h-24 rounded bg-muted flex items-center justify-center flex-shrink-0',
  icon = 'film',
}: ThumbnailWithFallbackProps) {
  const [resolvedSrc, setResolvedSrc] = useState<string | null>(null);

  useEffect(() => {
    if (!src) {
      return;
    }

    const isYouTube = src.includes('i.ytimg.com');
    if (isYouTube && src.includes('/vi/demo_')) {
      return;
    }
    const candidates: string[] = [src];
    if (isYouTube) {
      for (let i = 0; i < THUMBNAIL_QUALITIES.length; i++) {
        const fallback = getYouTubeFallbackUrl(src, i);
        if (fallback && !candidates.includes(fallback)) {
          candidates.push(fallback);
        }
      }
    }

    let cancelled = false;
    let resolved = false;

    const tryIndex = (idx: number) => {
      if (cancelled || resolved || idx >= candidates.length) {
        if (!resolved) {
          resolved = true;
        }
        return;
      }
      const url = candidates[idx];
      const probe = document.createElement('img');
      probe.onload = () => {
        if (!cancelled && !resolved) {
          resolved = true;
          setResolvedSrc(url);
        }
      };
      probe.onerror = () => {
        tryIndex(idx + 1);
      };
      probe.src = url;
    };

    tryIndex(0);

    return () => {
      cancelled = true;
    };
  }, [src]);

  if (resolvedSrc) {
    return (
      <Image
        src={resolvedSrc}
        alt={alt}
        width={width}
        height={height}
        className={className}
      />
    );
  }

  const Icon = icon === 'film' ? Film : ImageIcon;
  return (
    <div className={containerClassName}>
      <Icon className="w-8 h-8 text-muted-foreground/40" />
    </div>
  );
}

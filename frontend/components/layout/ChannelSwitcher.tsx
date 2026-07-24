'use client';

import { Check, ChevronDown, Tv, Loader2 } from 'lucide-react';
import { useEffect, useRef, useState } from 'react';

import ThumbnailWithFallback from '@/components/ui/ThumbnailWithFallback';
import { useMyChannels } from '@/lib/hooks/useCreatorData';
import { useAppStore } from '@/lib/store/useAppStore';


export default function ChannelSwitcher() {
  const { currentChannelId, setCurrentChannelId } = useAppStore();
  const { data: channels, isLoading } = useMyChannels();
  const [open, setOpen] = useState(false);
  const ref = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (channels && channels.length > 0 && !currentChannelId) {
      setCurrentChannelId(channels[0].id);
    }
  }, [channels, currentChannelId, setCurrentChannelId]);

  useEffect(() => {
    function handleClickOutside(e: MouseEvent) {
      if (ref.current && !ref.current.contains(e.target as Node)) {
        setOpen(false);
      }
    }
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  useEffect(() => {
    function handleEscape(e: KeyboardEvent) {
      if (e.key === 'Escape') {setOpen(false);}
    }
    document.addEventListener('keydown', handleEscape);
    return () => document.removeEventListener('keydown', handleEscape);
  }, []);

  const active = channels?.find((ch) => ch.id === currentChannelId);

  if (isLoading) {
    return (
      <div data-testid="loading" className="flex items-center gap-2 px-3 py-1.5 text-sm text-muted-foreground">
        <Loader2 className="w-4 h-4 animate-spin" />
        <span>Loading...</span>
      </div>
    );
  }

  if (!channels || channels.length === 0) {return null;}

  return (
    <div data-testid="channel-switcher" ref={ref} className="relative">
      <button
        data-testid="channel-switcher-button"
        onClick={() => setOpen(!open)}
        className={`
          flex items-center gap-2.5 px-3 py-1.5 pr-2 text-sm rounded-lg
          border border-border bg-background
          hover:bg-accent hover:text-accent-foreground
          transition-all duration-150
          ${open ? 'bg-accent text-accent-foreground border-primary/30 shadow-sm' : ''}
        `}
        aria-expanded={open}
        aria-haspopup="listbox"
      >
        <div className="w-6 h-6 rounded-full bg-muted flex items-center justify-center shrink-0 overflow-hidden ring-1 ring-border">
          {active?.thumbnail_url ? (
            <ThumbnailWithFallback src={active.thumbnail_url} alt="" width={24} height={24} className="w-full h-full object-cover" containerClassName="w-full h-full" icon="image" />
          ) : (
            <Tv className="w-3 h-3 text-muted-foreground" />
          )}
        </div>
        <span className="max-w-[140px] truncate text-sm font-medium">
          {active?.title ?? 'Select channel'}
        </span>
        <span className="text-xs text-muted-foreground ml-auto tabular-nums">
          {active?.subscribers?.toLocaleString() ?? ''}
        </span>
        <ChevronDown
          className={`w-3.5 h-3.5 text-muted-foreground transition-transform duration-200 ${open ? 'rotate-180' : ''}`}
        />
      </button>

      {open && (
        <div
          className="absolute left-0 top-full mt-1.5 w-72 bg-popover border border-border rounded-xl shadow-xl z-50 overflow-hidden animate-in fade-in slide-in-from-top-1 duration-150"
          role="listbox"
        >
          <div className="p-1.5">
            {channels.map((ch) => {
              const isActive = ch.id === currentChannelId;
              return (
                <button
                  key={ch.id}
                  onClick={() => {
                    setCurrentChannelId(ch.id);
                    setOpen(false);
                  }}
                  role="option"
                  aria-selected={isActive}
                  className={`
                    w-full flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm text-left transition-all duration-100
                    ${isActive
                      ? 'bg-primary/10 text-primary'
                      : 'text-foreground hover:bg-muted'
                    }
                  `}
                >
                  <div className="w-8 h-8 rounded-full bg-muted flex items-center justify-center shrink-0 overflow-hidden ring-1 ring-border">
                    {ch.thumbnail_url ? (
                      <ThumbnailWithFallback src={ch.thumbnail_url} alt="" width={32} height={32} className="w-full h-full object-cover" containerClassName="w-full h-full" icon="image" />
                    ) : (
                      <Tv className="w-4 h-4 text-muted-foreground" />
                    )}
                  </div>
                  <div className="flex-1 min-w-0">
                    <div className="font-medium truncate">{ch.title}</div>
                    <div className="text-xs text-muted-foreground">
                      {ch.subscribers?.toLocaleString() ?? 0} subscribers
                    </div>
                  </div>
                  {isActive && (
                    <Check className="w-4 h-4 shrink-0 text-primary" />
                  )}
                </button>
              );
            })}
          </div>
        </div>
      )}
    </div>
  );
}


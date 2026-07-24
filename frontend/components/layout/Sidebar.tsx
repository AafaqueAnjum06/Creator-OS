'use client';

import {
  LayoutGrid,
  Brain,
  Video,
  TrendingUp,
  Lightbulb,
  Settings,
  LogOut,
  ChevronLeft,
  ChevronRight,
  ChevronDown,
  Menu,
  X,
  AlertTriangle,
  Sun,
  Moon,
  Monitor,
  Tv,
} from 'lucide-react';
import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { useState, useEffect, useRef } from 'react';

import ThumbnailWithFallback from '@/components/ui/ThumbnailWithFallback';
import { useCreatorBrainInsights, useMyChannels } from '@/lib/hooks/useCreatorData';
import { useAppStore } from '@/lib/store/useAppStore';


function formatRelativeTime(dateStr: string): string {
  const diffMs = Date.now() - new Date(dateStr).getTime();
  const mins = Math.floor(diffMs / 60000);
  if (mins < 1) {return 'now';}
  if (mins < 60) {return `${mins}m ago`;}
  const hours = Math.floor(mins / 60);
  if (hours < 24) {return `${hours}h ago`;}
  const days = Math.floor(hours / 24);
  if (days < 7) {return `${days}d ago`;}
  return new Date(dateStr).toLocaleDateString('en-GB', { day: 'numeric', month: 'short' });
}


const navigationItems = [
  { name: 'Dashboard', href: '/dashboard', icon: LayoutGrid, category: 'Main' },
  { name: 'Creator Brain', href: '/creator-brain', icon: Brain, category: 'Main' },
  { name: 'Videos', href: '/videos', icon: Video, category: 'Content' },
  { name: 'Growth', href: '/growth', icon: TrendingUp, category: 'Analytics' },
  { name: 'Ideas', href: '/ideas', icon: Lightbulb, category: 'AI' },
  { name: 'Settings', href: '/settings', icon: Settings, category: 'Account' },
];

function ThemeToggle({ collapsed }: { collapsed: boolean }) {
  const { theme, setTheme } = useAppStore();
  const next = { system: 'light', light: 'dark', dark: 'system' } as const;

  return (
    <button
      onClick={() => setTheme(next[theme])}
      className="w-full flex items-center gap-3 px-3 py-2 rounded-md text-sidebar-foreground hover:bg-sidebar-accent transition-colors text-sm"
      aria-label={`Theme: ${theme}. Click to switch to ${next[theme]}`}
      title={collapsed ? `Theme: ${theme}` : undefined}
    >
      {theme === 'system' && <Monitor className="w-5 h-5 flex-shrink-0" />}
      {theme === 'light' && <Sun className="w-5 h-5 flex-shrink-0" />}
      {theme === 'dark' && <Moon className="w-5 h-5 flex-shrink-0" />}
      {!collapsed && (
        <span className="text-sm capitalize">
          {theme === 'system' ? 'System' : theme === 'light' ? 'Light' : 'Dark'}
        </span>
      )}
    </button>
  );
}

type NavContentProps = {
  pathname: string;
  sidebarOpen: boolean;
  setSidebarOpen: (open: boolean) => void;
  closeOnNavigate?: boolean;
  setMobileSidebarOpen: (open: boolean) => void;
  user: { name: string; email: string } | null;
  setShowLogoutConfirm: (show: boolean) => void;
  currentChannelId: number | null;
  setCurrentChannelId: (id: number | null) => void;
  channels: { id: number; title: string; thumbnail_url: string | null }[] | undefined;
  latestInsightTime: string | null;
};

function NavContent({
  pathname,
  sidebarOpen,
  setSidebarOpen,
  closeOnNavigate,
  setMobileSidebarOpen,
  user,
  setShowLogoutConfirm,
  insightCount,
  latestInsightTime,
  currentChannelId,
  setCurrentChannelId,
  channels,
}: NavContentProps & { insightCount: number }) {
  const [channelOpen, setChannelOpen] = useState(false);
  const channelRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    function handleClickOutside(e: MouseEvent) {
      if (channelRef.current && !channelRef.current.contains(e.target as Node)) {
        setChannelOpen(false);
      }
    }
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  const activeChannel = channels?.find((ch) => ch.id === currentChannelId);

  const groupedItems = navigationItems.reduce(
    (acc, item) => {
      if (!acc[item.category]) { acc[item.category] = []; }
      acc[item.category].push(item);
      return acc;
    },
    {} as Record<string, typeof navigationItems>
  );

  return (
    <>
      <div className={`flex items-center h-16 px-5 border-b border-sidebar-border shrink-0 overflow-hidden ${sidebarOpen || closeOnNavigate ? 'justify-between' : 'justify-center'}`}>
        {sidebarOpen || closeOnNavigate ? (
          <div className="flex items-baseline gap-0">
            <span className="text-xl font-bold tracking-tight text-sidebar-foreground">Creator</span>
            <span className="text-xl font-bold tracking-tight text-sidebar-primary ml-1.5">OS</span>
          </div>
        ) : null}
        {closeOnNavigate ? (
          <button
            onClick={() => setMobileSidebarOpen(false)}
            className="p-1.5 hover:bg-sidebar-accent rounded-md transition-colors"
            aria-label="Close menu"
          >
            <X className="w-5 h-5 text-sidebar-foreground" />
          </button>
        ) : (
          <button
            onClick={() => setSidebarOpen(!sidebarOpen)}
            className="p-1.5 hover:bg-sidebar-accent rounded-md transition-colors"
            aria-label="Toggle sidebar"
          >
            {sidebarOpen ? (
              <ChevronLeft className="w-5 h-5 text-sidebar-foreground" />
            ) : (
              <ChevronRight className="w-5 h-5 text-sidebar-foreground" />
            )}
          </button>
        )}
      </div>

      <nav className="flex-1 overflow-y-auto px-2 py-4">
        {Object.entries(groupedItems).map(([category, items]) => (
          <div key={category} className="mb-6">
            {(sidebarOpen || closeOnNavigate) && (
              <h3 className="px-3 py-2 text-xs font-semibold text-sidebar-foreground/50 uppercase tracking-wider">
                {category}
              </h3>
            )}
            <div className="space-y-1">
              {items.map((item) => {
                const Icon = item.icon;
                const isActive = pathname === item.href;
                const showBadge = item.href === '/creator-brain' && insightCount > 0 && !isActive;
                const isCreatorBrain = item.href === '/creator-brain';
                return (
                  <Link
                    key={item.href}
                    href={item.href}
                    onClick={closeOnNavigate ? () => setMobileSidebarOpen(false) : undefined}
                    className={`flex items-center gap-3 px-3 py-2 rounded-md transition-colors ${
                      isActive
                        ? 'bg-sidebar-primary text-sidebar-primary-foreground'
                        : 'text-sidebar-foreground hover:bg-sidebar-accent'
                    } ${showBadge && !sidebarOpen && !closeOnNavigate ? 'relative' : ''}`}
                    title={!sidebarOpen && !closeOnNavigate ? item.name : undefined}
                  >
                    <Icon className="w-5 h-5 flex-shrink-0" />
                    {(sidebarOpen || closeOnNavigate) && (
                      <div className="flex-1 min-w-0">
                        <span className="text-sm">{item.name}</span>
                        {isCreatorBrain && latestInsightTime && (
                          <p className="text-[10px] text-sidebar-foreground/50 truncate leading-tight">
                            {formatRelativeTime(latestInsightTime)} · {insightCount} insight{insightCount !== 1 ? 's' : ''}
                          </p>
                        )}
                      </div>
                    )}
                    {showBadge && (sidebarOpen || closeOnNavigate) && (
                      <span className="ml-auto flex items-center justify-center min-w-[18px] h-[18px] px-1 text-[10px] font-bold rounded-full bg-sidebar-primary text-sidebar-primary-foreground">
                        {insightCount > 9 ? '9+' : insightCount}
                      </span>
                    )}
                    {showBadge && !sidebarOpen && !closeOnNavigate && (
                      <span className="absolute -top-0.5 -right-0.5 w-2.5 h-2.5 bg-red-500 rounded-full ring-2 ring-sidebar" title={`${insightCount} unread insight${insightCount !== 1 ? 's' : ''}`} />
                    )}
                  </Link>
                );
              })}
            </div>
          </div>
        ))}
      </nav>

      <div className="border-t border-sidebar-border p-2 space-y-1 shrink-0">
        {/* Channel selector */}
        {channels && channels.length > 0 && (
          <div ref={channelRef} className="relative">
            <button
              onClick={() => setChannelOpen(!channelOpen)}
              className={`w-full flex items-center gap-2 px-3 py-2 rounded-md text-sidebar-foreground hover:bg-sidebar-accent transition-colors ${sidebarOpen || closeOnNavigate ? '' : 'justify-center'}`}
              title={!sidebarOpen && !closeOnNavigate ? activeChannel?.title : undefined}
            >
              <div className="w-6 h-6 rounded-full bg-muted flex items-center justify-center shrink-0 overflow-hidden">
                {activeChannel?.thumbnail_url ? (
                  <ThumbnailWithFallback src={activeChannel.thumbnail_url} alt="" width={24} height={24} className="w-full h-full object-cover" containerClassName="w-full h-full" icon="image" />
                ) : (
                  <Tv className="w-3 h-3 text-sidebar-foreground/70" />
                )}
              </div>
              {(sidebarOpen || closeOnNavigate) && (
                <>
                  <span className="text-xs font-medium truncate flex-1 text-left">{activeChannel?.title || 'Channel'}</span>
                  <ChevronDown className={`w-3 h-3 text-sidebar-foreground/50 transition-transform ${channelOpen ? 'rotate-180' : ''}`} />
                </>
              )}
            </button>
            {channelOpen && (sidebarOpen || closeOnNavigate) && (
              <div className="absolute left-0 bottom-full mb-1 w-full bg-popover border border-border rounded-lg shadow-lg z-50 overflow-hidden">
                <div className="p-1 max-h-48 overflow-y-auto">
                  {channels.map((ch) => (
                    <button
                      key={ch.id}
                      onClick={() => { setCurrentChannelId(ch.id); setChannelOpen(false); }}
                      className={`w-full flex items-center gap-2 px-3 py-2 rounded-md text-xs text-left transition-colors ${
                        ch.id === activeChannel?.id
                          ? 'bg-primary/10 text-primary font-medium'
                          : 'text-foreground hover:bg-muted'
                      }`}
                    >
                      <div className="w-5 h-5 rounded-full bg-muted flex items-center justify-center shrink-0 overflow-hidden">
                        {ch.thumbnail_url ? (
                          <ThumbnailWithFallback src={ch.thumbnail_url} alt="" width={20} height={20} className="w-full h-full object-cover" containerClassName="w-full h-full" icon="image" />
                        ) : (
                          <Tv className="w-2.5 h-2.5 text-muted-foreground" />
                        )}
                      </div>
                      <span className="truncate">{ch.title}</span>
                    </button>
                  ))}
                </div>
              </div>
            )}
          </div>
        )}
        {(sidebarOpen || closeOnNavigate) && user && (
          <div className="px-3 py-1.5 text-xs text-sidebar-foreground/70">
            <p className="font-semibold truncate">{user.name}</p>
            <p className="text-sidebar-foreground/50 truncate">{user.email}</p>
          </div>
        )}
        <ThemeToggle collapsed={!sidebarOpen && !closeOnNavigate} />
        <button
          onClick={() => setShowLogoutConfirm(true)}
          className="w-full flex items-center gap-3 px-3 py-2 rounded-md text-sidebar-foreground hover:bg-sidebar-accent transition-colors text-sm"
        >
          <LogOut className="w-5 h-5 flex-shrink-0" />
          {(sidebarOpen || closeOnNavigate) && <span>Logout</span>}
        </button>
      </div>
    </>
  );
}

export default function Sidebar() {
  const pathname = usePathname();
  const { sidebarOpen, setSidebarOpen, mobileSidebarOpen, setMobileSidebarOpen, logout, user, currentChannelId, setCurrentChannelId } = useAppStore();
  const [showLogoutConfirm, setShowLogoutConfirm] = useState(false);
  const { data: insights } = useCreatorBrainInsights();
  const { data: channels } = useMyChannels();
  const insightCount = insights?.length ?? 0;
  const latestInsightTime = insights && insights.length > 0
    ? insights.reduce((latest, i) => i.created_at > latest ? i.created_at : latest, insights[0].created_at)
    : null;


  return (
    <>
      {/* Mobile hamburger button */}
      <button
        data-testid="hamburger-menu"
        onClick={() => setMobileSidebarOpen(true)}
        className="md:hidden fixed top-4 left-4 z-50 p-2 rounded-md bg-sidebar text-sidebar-foreground shadow-md border border-sidebar-border"
        aria-label="Open menu"
      >
        <Menu className="w-5 h-5" />
      </button>

      {/* Mobile drawer overlay */}
      {mobileSidebarOpen && (
        <div
          role="button"
          tabIndex={0}
          className="md:hidden fixed inset-0 z-40 bg-black/50"
          onClick={() => setMobileSidebarOpen(false)}
          onKeyDown={(e) => { if (e.key === 'Enter' || e.key === ' ') { setMobileSidebarOpen(false); } }}
        />
      )}

      {/* Mobile drawer */}
      <aside
        data-testid="mobile-sidebar"
        className={`md:hidden fixed inset-y-0 left-0 z-50 w-64 bg-sidebar border-r border-sidebar-border flex flex-col transition-transform duration-300 ${
          mobileSidebarOpen ? 'translate-x-0' : '-translate-x-full invisible'
        }`}
      >
        <NavContent
          pathname={pathname}
          sidebarOpen={sidebarOpen}
          setSidebarOpen={setSidebarOpen}
          closeOnNavigate
          setMobileSidebarOpen={setMobileSidebarOpen}
          user={user}
          setShowLogoutConfirm={setShowLogoutConfirm}
          insightCount={insightCount}
          latestInsightTime={latestInsightTime}
          currentChannelId={currentChannelId}
          setCurrentChannelId={setCurrentChannelId}
          channels={channels}
        />
      </aside>

      {/* Desktop sidebar */}
      <aside
        data-testid="sidebar"
        className={`hidden md:flex ${
          sidebarOpen ? 'w-64' : 'w-20'
        } bg-sidebar border-r border-sidebar-border transition-all duration-300 flex-col overflow-hidden`}
      >
        <NavContent
          pathname={pathname}
          sidebarOpen={sidebarOpen}
          setSidebarOpen={setSidebarOpen}
          setMobileSidebarOpen={setMobileSidebarOpen}
          user={user}
          setShowLogoutConfirm={setShowLogoutConfirm}
          insightCount={insightCount}
          latestInsightTime={latestInsightTime}
          currentChannelId={currentChannelId}
          setCurrentChannelId={setCurrentChannelId}
          channels={channels}
        />
      </aside>
      {/* Logout confirmation dialog */}
      {showLogoutConfirm && (
        <div className="fixed inset-0 z-50 flex items-center justify-center">
          <div
            className="absolute inset-0 bg-black/50"
            role="button"
            tabIndex={0}
            onClick={() => setShowLogoutConfirm(false)}
            onKeyDown={(e) => { if (e.key === 'Enter' || e.key === ' ') { setShowLogoutConfirm(false); } }}
            aria-label="Close dialog"
          />
          <div className="relative bg-background rounded-lg shadow-xl border border-border p-6 w-80 mx-4">
            <div className="flex items-start gap-3 mb-4">
              <AlertTriangle className="w-6 h-6 text-destructive flex-shrink-0 mt-0.5" />
              <div>
                <h3 className="font-semibold text-foreground">Log out?</h3>
                <p className="text-sm text-muted-foreground mt-1">You will need to sign in again to access your channel data.</p>
              </div>
            </div>
            <div className="flex justify-end gap-2">
              <button
                onClick={() => setShowLogoutConfirm(false)}
                className="px-4 py-2 rounded-md text-sm font-medium text-foreground hover:bg-secondary transition-colors"
              >
                Cancel
              </button>
              <button
                onClick={() => { setShowLogoutConfirm(false); logout(); }}
                className="px-4 py-2 rounded-md text-sm font-medium bg-destructive text-destructive-foreground hover:opacity-90 transition-opacity"
              >
                Log out
              </button>
            </div>
          </div>
        </div>
      )}
    </>
  );
}

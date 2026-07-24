'use client';

import { useQueryClient } from '@tanstack/react-query';
import { Settings as SettingsIcon, Tv, ExternalLink, RefreshCw, BrainCircuit, CheckCircle2, AlertCircle, Clock, History, ChevronDown, Trash2, AlertTriangle, Target, Bell, Sparkles } from 'lucide-react';
import { useState, useEffect } from 'react';

import ThumbnailWithFallback from '@/components/ui/ThumbnailWithFallback';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { captureEvent } from '@/lib/analytics';
import type { ChannelListItem } from '@/lib/api/endpoints';
import { changelog } from '@/lib/changelog';
import { useDashboardOverview, useMyChannels, useConnectYouTube, useDisconnectYouTube, useFullCreatorSync, useJobStatus, useSyncHistory } from '@/lib/hooks/useCreatorData';
import { useFocusTrap } from '@/lib/hooks/useFocusTrap';
import { useAppStore } from '@/lib/store/useAppStore';



function formatDuration(seconds: number): string {
  const mins = Math.floor(seconds / 60);
  const secs = seconds % 60;
  if (mins === 0) {return `${secs}s`;}
  return `${mins}m ${secs}s`;
}

function formatTimeAgo(dateStr: string | null): string {
  if (!dateStr) {return 'Never';}
  const now = Date.now();
  const then = new Date(dateStr).getTime();
  const diffMs = now - then;
  const diffMins = Math.floor(diffMs / 60000);
  if (diffMins < 1) {return 'Just now';}
  if (diffMins < 60) {return `${diffMins}m ago`;}
  const diffHours = Math.floor(diffMins / 60);
  if (diffHours < 24) {return `${diffHours}h ago`;}
  const diffDays = Math.floor(diffHours / 24);
  return `${diffDays}d ago`;
}

function formatDate(dateStr: string | null): string {
  if (!dateStr) {return '—';}
  return new Date(dateStr).toLocaleDateString('en-GB', {
    day: 'numeric',
    month: 'short',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  });
}

export default function SettingsPage() {
  const {
    user, currentChannelId, setCurrentChannelId,
    weeklySubscriberGoal, weeklyViewsGoal, monthlyUploadGoal,
    weeklyDigestEnabled, notifyInsightsReady, notifyMilestoneReached, notifyContentDecay,
    setWeeklySubscriberGoal, setWeeklyViewsGoal, setMonthlyUploadGoal,
    setWeeklyDigestEnabled, setNotifyInsightsReady, setNotifyMilestoneReached, setNotifyContentDecay,
  } = useAppStore();

  useEffect(() => {
    captureEvent('settings_viewed');
  }, []);
  const { data: overview } = useDashboardOverview();
  const { data: channels } = useMyChannels();
  const connectYouTube = useConnectYouTube();
  const disconnectYouTube = useDisconnectYouTube();
  const fullSync = useFullCreatorSync();
  const queryClient = useQueryClient();

  const [syncJobId, setSyncJobId] = useState<number | null>(null);
  const [channelSelectorOpen, setChannelSelectorOpen] = useState(false);
  const [disconnectDialogOpen, setDisconnectDialogOpen] = useState(false);
  const disconnectRef = useFocusTrap(disconnectDialogOpen);

  const { data: jobStatus } = useJobStatus(syncJobId ?? 0, syncJobId !== null);

  const hasChannel = overview && !('message' in overview);

  const activeChannel: ChannelListItem | undefined = channels?.find((ch) => ch.id === currentChannelId);

  const { data: syncHistoryData } = useSyncHistory(activeChannel?.id ?? null, { limit: 5 });

  const lastIntelligenceUpdate = activeChannel?.last_intelligence_updated_at ?? null;

  const isSyncRunning = fullSync.isPending || (jobStatus?.status === 'pending' || jobStatus?.status === 'running');

  useEffect(() => {
    if (channels && channels.length > 0 && !currentChannelId) {
      setCurrentChannelId(channels[0].id);
    }
  }, [channels, currentChannelId, setCurrentChannelId]);

  useEffect(() => {
    if (jobStatus?.status === 'completed') {
      queryClient.invalidateQueries({ queryKey: ['dashboard'] });
      queryClient.invalidateQueries({ queryKey: ['creator-scores'] });
      queryClient.invalidateQueries({ queryKey: ['creator-brain'] });
      if (activeChannel?.id) {
        queryClient.invalidateQueries({ queryKey: ['sync-history', activeChannel.id] });
      }
    }
  }, [jobStatus?.status, queryClient, activeChannel?.id]);

  useEffect(() => {
    if (jobStatus?.status === 'completed' || jobStatus?.status === 'failed') {
      const timer = setTimeout(() => {
        setSyncJobId(null);
      }, 5000);
      return () => clearTimeout(timer);
    }
  }, [jobStatus?.status]);

  const handleFullSync = () => {
    if (!activeChannel?.id) {return;}
    fullSync.mutate(activeChannel.id, {
      onSuccess: (res) => {
        setSyncJobId(res.data.job_id);
      },
    });
  };

  const syncProgress = jobStatus?.progress ?? 0;
  const syncLabel = (() => {
    if (jobStatus?.status === 'completed') {return 'Sync Complete';}
    if (jobStatus?.status === 'failed') {return 'Sync Failed';}
    if (isSyncRunning) {return `Syncing... ${syncProgress}%`;}
    return 'Sync Channel Intelligence';
  })();

  const syncIcon = (() => {
    if (jobStatus?.status === 'completed') {return <CheckCircle2 className="w-4 h-4" />;}
    if (jobStatus?.status === 'failed') {return <AlertCircle className="w-4 h-4" />;}
    if (isSyncRunning) {return <RefreshCw className="w-4 h-4 animate-spin" />;}
    return <BrainCircuit className="w-4 h-4" />;
  })();

  const syncButtonVariant = (() => {
    if (jobStatus?.status === 'completed') {return 'default' as const;}
    if (jobStatus?.status === 'failed') {return 'destructive' as const;}
    return 'default' as const;
  })();

  const latestSync = syncHistoryData && syncHistoryData.length > 0 ? syncHistoryData[0] : null;

  return (
    <>
      <div className="space-y-6">
      <div className="flex items-center gap-3">
        <SettingsIcon className="w-8 h-8 text-primary" />
        <h1 className="text-3xl font-bold">Settings</h1>
      </div>
      <p className="text-muted-foreground">Manage your account and channel settings.</p>

      {/* Account info */}
      <div className="bg-card border border-border rounded-lg p-6 space-y-4">
        <h2 className="text-lg font-semibold">Account</h2>
        <div className="space-y-3">
          <div>
            <label htmlFor="settings-name" className="text-sm font-medium text-muted-foreground">Name</label>
            <p className="text-foreground" id="settings-name">{user?.name || '—'}</p>
          </div>
          <div>
            <label htmlFor="settings-email" className="text-sm font-medium text-muted-foreground">Email</label>
            <p className="text-foreground" id="settings-email">{user?.email || '—'}</p>
          </div>
        </div>
      </div>

      {/* Connected Channels */}
      <div className="bg-card border border-border rounded-lg p-6 space-y-4">
        <h2 className="text-lg font-semibold flex items-center gap-2">
          <Tv className="w-5 h-5 text-red-500" />
          Connected Channels
        </h2>

        {hasChannel && channels && channels.length > 0 ? (
          <div className="space-y-4">
            <div>
              <label htmlFor="settings-active-channel" className="text-sm font-medium text-muted-foreground">Active Channel</label>
              <div className="relative mt-2">
                <button
                  id="settings-active-channel"
                  onClick={() => setChannelSelectorOpen(!channelSelectorOpen)}
                  className="w-full flex items-center gap-3 px-3 py-2 rounded-md border border-border bg-background hover:bg-muted transition-colors text-left"
                >
                  <div className="w-7 h-7 rounded-full bg-muted flex items-center justify-center shrink-0 overflow-hidden">
                    {activeChannel?.thumbnail_url ? (
                      <ThumbnailWithFallback src={activeChannel.thumbnail_url} alt="" width={28} height={28} className="w-full h-full object-cover" containerClassName="w-full h-full" icon="image" />
                    ) : (
                      <Tv className="w-3.5 h-3.5 text-muted-foreground" />
                    )}
                  </div>
                  <span className="flex-1 truncate">{activeChannel?.title ?? 'Select channel'}</span>
                  <Badge variant="secondary" className="bg-green-500/10 text-green-700 border-green-200">Connected</Badge>
                  <ChevronDown className="w-4 h-4 text-muted-foreground shrink-0" />
                </button>
                {channelSelectorOpen && (
                  <div className="absolute left-0 top-full mt-1 w-full bg-popover border border-border rounded-lg shadow-lg z-50 overflow-hidden">
                    <div className="p-1">
                      {channels.map((ch) => (
                        <button
                          key={ch.id}
                          onClick={() => {
                            setCurrentChannelId(ch.id);
                            setChannelSelectorOpen(false);
                          }}
                          className={`w-full flex items-center gap-3 px-3 py-2 rounded-md text-sm text-left transition-colors ${
                            ch.id === activeChannel?.id
                              ? 'bg-primary/10 text-primary font-medium'
                              : 'text-foreground hover:bg-muted'
                          }`}
                        >
                          <div className="w-7 h-7 rounded-full bg-muted flex items-center justify-center shrink-0 overflow-hidden">
                            {ch.thumbnail_url ? (
                              <ThumbnailWithFallback src={ch.thumbnail_url} alt="" width={28} height={28} className="w-full h-full object-cover" containerClassName="w-full h-full" icon="image" />
                            ) : (
                              <Tv className="w-3.5 h-3.5 text-muted-foreground" />
                            )}
                          </div>
                          <span className="truncate">{ch.title}</span>
                        </button>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            </div>
            <div>
              <label htmlFor="settings-subscribers" className="text-sm font-medium text-muted-foreground">Subscribers</label>
              <p className="text-foreground mt-1" id="settings-subscribers">{activeChannel?.subscribers?.toLocaleString() || '—'}</p>
            </div>

            {/* Creator Intelligence freshness */}
            <div className="bg-primary/5 border border-primary/10 rounded-lg p-4 space-y-2">
              <div className="flex items-center gap-2">
                <BrainCircuit className="w-5 h-5 text-primary" />
                <h3 className="font-semibold text-sm">Creator Intelligence</h3>
              </div>
              <p className="text-sm text-muted-foreground flex items-center gap-1.5">
                <Clock className="w-3.5 h-3.5" />
                Last updated: {lastIntelligenceUpdate ? (
                  <span title={formatDate(lastIntelligenceUpdate)}>
                    {formatTimeAgo(lastIntelligenceUpdate)}
                  </span>
                ) : 'Never'}
              </p>
              <Button
                data-testid="sync-button"
                variant={syncButtonVariant}
                size="sm"
                className="gap-2"
                onClick={() => {
                  captureEvent('sync_started', { source: 'settings' });
                  handleFullSync();
                }}
                disabled={isSyncRunning}
              >
                {syncIcon}
                <span>{isSyncRunning ? syncLabel : 'Refresh Intelligence'}</span>
              </Button>
              {isSyncRunning && syncProgress > 0 && (
                <div data-testid="sync-progress" className="w-full">
                  <div
                    role="progressbar"
                    aria-valuenow={syncProgress}
                    aria-valuemin={0}
                    aria-valuemax={100}
                    className="bg-muted rounded-full h-2 overflow-hidden"
                  >
                    <div
                      className="bg-primary h-full rounded-full transition-all duration-500"
                      style={{ width: `${syncProgress}%` }}
                    />
                  </div>
                  <p className="text-xs text-muted-foreground mt-1">
                    {jobStatus?.status === 'pending' ? 'Waiting to start...' : `${syncProgress}% complete`}
                  </p>
                </div>
              )}
              {jobStatus?.status === 'completed' && (
                <p className="text-sm text-green-600 flex items-center gap-1">
                  <CheckCircle2 className="w-4 h-4" />
                  Intelligence updated successfully
                </p>
              )}
              {jobStatus?.status === 'failed' && (
                <p className="text-sm text-red-600 flex items-center gap-1">
                  <AlertCircle className="w-4 h-4" />
                  Sync failed: {jobStatus?.error || 'Unknown error'}
                </p>
              )}
            </div>

            {/* Sync History */}
            <div className="space-y-3">
              <h3 className="text-sm font-semibold flex items-center gap-2">
                <History className="w-4 h-4 text-muted-foreground" />
                Sync History
              </h3>
              {syncHistoryData && syncHistoryData.length > 0 ? (
                <div className="space-y-2">
                  <div className="bg-muted/30 rounded-lg p-3 space-y-1">
                    <div className="flex items-center gap-2">
                      {latestSync!.status === 'completed' ? (
                        <CheckCircle2 className="w-4 h-4 text-green-600" />
                      ) : (
                        <AlertCircle className="w-4 h-4 text-red-600" />
                      )}
                      <span className="text-sm font-medium">
                        {latestSync!.status === 'completed' ? 'Completed' : 'Failed'}
                      </span>
                      <span className="text-xs text-muted-foreground ml-auto">
                        {formatDate(latestSync!.started_at)}
                      </span>
                    </div>
                    <div className="text-xs text-muted-foreground space-y-0.5 pl-6">
                      <p>Duration: {latestSync!.duration_seconds ? formatDuration(latestSync!.duration_seconds) : '—'}</p>
                      <p>Videos updated: {latestSync!.videos_updated + latestSync!.videos_created}</p>
                      <p>Insights: {latestSync!.insights_generated}</p>
                      {latestSync!.error_message && (
                        <p className="text-red-500">Error: {latestSync!.error_message}</p>
                      )}
                    </div>
                  </div>
                  {syncHistoryData.length > 1 && (
                    <details className="text-xs">
                      <summary className="cursor-pointer text-muted-foreground hover:text-foreground">
                        Previous syncs ({syncHistoryData.length - 1})
                      </summary>
                      <div className="mt-2 space-y-1.5">
                        {syncHistoryData.slice(1).map((entry) => (
                          <div key={entry.id} className="flex items-center gap-2 text-muted-foreground">
                            {entry.status === 'completed' ? (
                              <CheckCircle2 className="w-3 h-3 text-green-600" />
                            ) : (
                              <AlertCircle className="w-3 h-3 text-red-600" />
                            )}
                            <span className="capitalize">{entry.status}</span>
                            <span>{formatDate(entry.started_at)}</span>
                            {entry.duration_seconds && (
                              <span>({formatDuration(entry.duration_seconds)})</span>
                            )}
                          </div>
                        ))}
                      </div>
                    </details>
                  )}
                </div>
              ) : (
                <p className="text-xs text-muted-foreground">No sync history available</p>
              )}
            </div>

            {/* Disconnect Channel */}
            <div className="border-t border-border pt-4">
              <Button
                variant="outline"
                size="sm"
                className="gap-2 text-destructive hover:text-destructive border-destructive/30 hover:border-destructive/50"
                onClick={() => setDisconnectDialogOpen(true)}
                disabled={disconnectYouTube.isPending}
              >
                <Trash2 className="w-4 h-4" />
                {disconnectYouTube.isPending ? 'Disconnecting...' : 'Disconnect Channel'}
              </Button>
            </div>
          </div>
        ) : (
          <div className="space-y-4">
            <div className="bg-muted/30 rounded-lg p-4 text-center">
              <Tv className="w-10 h-10 text-muted-foreground/40 mx-auto mb-3" />
              <p className="text-sm text-muted-foreground mb-4">Connect your YouTube channel to get started.</p>
              <Button
                className="gap-2"
                onClick={() => {
                  captureEvent('channel_connected');
                  connectYouTube.mutate();
                }}
                disabled={connectYouTube.isPending}
              >
                <ExternalLink className="w-4 h-4" />
                {connectYouTube.isPending ? 'Connecting...' : 'Connect YouTube'}
              </Button>
            </div>
          </div>
        )}
      </div>

      {/* Goals */}
      <div className="bg-card border border-border rounded-lg p-6 space-y-4">
        <h2 className="text-lg font-semibold flex items-center gap-2">
          <Target className="w-5 h-5 text-sidebar-primary" />
          Goals
        </h2>
        <p className="text-xs text-muted-foreground -mt-2">Set targets to track progress against your ambitions.</p>
        <div className="space-y-3">
          <div>
            <label htmlFor="weekly-subscriber-goal" className="text-sm text-muted-foreground">Weekly subscriber goal</label>
            <div className="flex items-center gap-2 mt-1">
              <input
                id="weekly-subscriber-goal"
                type="number"
                min={0}
                placeholder={weeklySubscriberGoal !== null ? String(weeklySubscriberGoal) : 'Not set'}
                className="w-28 px-3 py-1.5 text-sm rounded-md border border-border bg-background text-foreground focus:outline-none focus:ring-2 focus:ring-sidebar-primary/40"
                onChange={(e) => {
                  const v = e.target.value ? parseInt(e.target.value, 10) : null;
                  setWeeklySubscriberGoal(v);
                }}
              />
              <span className="text-xs text-muted-foreground">subscribers / week</span>
              {weeklySubscriberGoal !== null && (
                <button
                  className="text-xs text-muted-foreground hover:text-foreground ml-auto underline"
                  onClick={() => setWeeklySubscriberGoal(null)}
                >
                  Clear
                </button>
              )}
            </div>
          </div>
          <div>
            <label htmlFor="weekly-views-goal" className="text-sm text-muted-foreground">Weekly views goal</label>
            <div className="flex items-center gap-2 mt-1">
              <input
                id="weekly-views-goal"
                type="number"
                min={0}
                placeholder={weeklyViewsGoal !== null ? String(weeklyViewsGoal) : 'Not set'}
                className="w-28 px-3 py-1.5 text-sm rounded-md border border-border bg-background text-foreground focus:outline-none focus:ring-2 focus:ring-sidebar-primary/40"
                onChange={(e) => {
                  const v = e.target.value ? parseInt(e.target.value, 10) : null;
                  setWeeklyViewsGoal(v);
                }}
              />
              <span className="text-xs text-muted-foreground">views / week</span>
              {weeklyViewsGoal !== null && (
                <button
                  className="text-xs text-muted-foreground hover:text-foreground ml-auto underline"
                  onClick={() => setWeeklyViewsGoal(null)}
                >
                  Clear
                </button>
              )}
            </div>
          </div>
          <div>
            <label htmlFor="monthly-upload-goal" className="text-sm text-muted-foreground">Monthly upload goal</label>
            <div className="flex items-center gap-2 mt-1">
              <input
                id="monthly-upload-goal"
                type="number"
                min={0}
                placeholder={monthlyUploadGoal !== null ? String(monthlyUploadGoal) : 'Not set'}
                className="w-28 px-3 py-1.5 text-sm rounded-md border border-border bg-background text-foreground focus:outline-none focus:ring-2 focus:ring-sidebar-primary/40"
                onChange={(e) => {
                  const v = e.target.value ? parseInt(e.target.value, 10) : null;
                  setMonthlyUploadGoal(v);
                }}
              />
              <span className="text-xs text-muted-foreground">videos / month</span>
              {monthlyUploadGoal !== null && (
                <button
                  className="text-xs text-muted-foreground hover:text-foreground ml-auto underline"
                  onClick={() => setMonthlyUploadGoal(null)}
                >
                  Clear
                </button>
              )}
            </div>
          </div>
        </div>
      </div>

      {/* Notifications */}
      <div className="bg-card border border-border rounded-lg p-6 space-y-4">
        <h2 className="text-lg font-semibold flex items-center gap-2">
          <Bell className="w-5 h-5 text-sidebar-primary" />
          Notifications
        </h2>
        <p className="text-xs text-muted-foreground -mt-2">Control what alerts you receive.</p>
        <div className="space-y-3">
          {([
            { key: 'weeklyDigestEnabled' as const, label: 'Weekly digest email', desc: 'Receive a summary of your channel performance every Monday.' },
            { key: 'notifyInsightsReady' as const, label: 'New insights available', desc: 'Notify when Creator Intelligence finishes analyzing your content.' },
            { key: 'notifyMilestoneReached' as const, label: 'Milestone reached', desc: 'Get notified when you hit a subscriber or view milestone.' },
            { key: 'notifyContentDecay' as const, label: 'Content decay warning', desc: 'Alert when older videos experience significant view drop-off.' },
          ]).map(({ key, label, desc }) => (
            <div key={key} className="flex items-start gap-3 py-2">
              <button
                onClick={() => {
                  const setter = {
                    weeklyDigestEnabled: setWeeklyDigestEnabled,
                    notifyInsightsReady: setNotifyInsightsReady,
                    notifyMilestoneReached: setNotifyMilestoneReached,
                    notifyContentDecay: setNotifyContentDecay,
                  }[key];
                  setter(!{ weeklyDigestEnabled, notifyInsightsReady, notifyMilestoneReached, notifyContentDecay }[key]);
                }}
                className={`w-9 h-5 rounded-full transition-colors relative flex-shrink-0 mt-0.5 ${
                  { weeklyDigestEnabled, notifyInsightsReady, notifyMilestoneReached, notifyContentDecay }[key]
                    ? 'bg-sidebar-primary'
                    : 'bg-muted-foreground/30'
                }`}
                role="switch"
                aria-checked={{ weeklyDigestEnabled, notifyInsightsReady, notifyMilestoneReached, notifyContentDecay }[key]}
              >
                <span
                  className={`block w-3.5 h-3.5 rounded-full bg-white shadow-sm transition-transform absolute top-0.5 ${
                    { weeklyDigestEnabled, notifyInsightsReady, notifyMilestoneReached, notifyContentDecay }[key]
                      ? 'translate-x-[18px]'
                      : 'translate-x-[2px]'
                  }`}
                />
              </button>
              <div>
                <p className="text-sm font-medium text-foreground">{label}</p>
                <p className="text-xs text-muted-foreground">{desc}</p>
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* What's New */}
      <div className="bg-card border border-border rounded-lg p-6 space-y-4">
        <h2 className="text-lg font-semibold flex items-center gap-2">
          <Sparkles className="w-5 h-5 text-sidebar-primary" />
          What&apos;s New
        </h2>
        <p className="text-xs text-muted-foreground -mt-2">Latest updates to Creator OS.</p>

        <div className="space-y-4">
          {changelog.slice(0, 2).map((entry) => (
            <div key={entry.version}>
              <div className="flex items-baseline gap-2 mb-1.5">
                <span className="text-sm font-semibold text-foreground">{entry.title}</span>
                <span className="text-xs text-muted-foreground">{entry.version} · {entry.date}</span>
              </div>
              <ul className="space-y-0.5">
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
      </div>

      {/* Data & Privacy */}
      <div className="bg-card border border-border rounded-lg p-6 space-y-4">
        <h2 className="text-lg font-semibold">Data & Privacy</h2>
        <div className="space-y-3 text-sm text-muted-foreground">
          <p>Your data is encrypted and securely stored. Channel data is synced from YouTube and processed by Creator Intelligence.</p>
        </div>
      </div>
    </div>

    {disconnectDialogOpen && (
      <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50">
        {/* eslint-disable-next-line jsx-a11y/no-noninteractive-element-interactions */}
        <section
          ref={disconnectRef}
          className="bg-card border border-border rounded-xl shadow-2xl p-6 max-w-md w-full mx-4 space-y-4"
          role="dialog"
          aria-modal="true"
          tabIndex={-1}
          onClick={(e) => e.stopPropagation()}
          onKeyDown={(e) => { if (e.key === 'Escape') { setDisconnectDialogOpen(false); } }}
        >
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-full bg-destructive/10 flex items-center justify-center">
              <AlertTriangle className="w-5 h-5 text-destructive" />
            </div>
            <div>
              <h3 className="font-semibold text-lg">Disconnect Channel</h3>
              <p className="text-sm text-muted-foreground">This action cannot be undone.</p>
            </div>
          </div>
          <p className="text-sm text-muted-foreground">
            Are you sure you want to disconnect{' '}
            <span className="font-medium text-foreground">{activeChannel?.title || 'your YouTube channel'}</span>?
            All channel data, videos, analytics, and AI insights will be removed. You can reconnect at any time.
          </p>
          <div className="flex gap-3 justify-end">
            <Button
              variant="outline"
              onClick={() => setDisconnectDialogOpen(false)}
              disabled={disconnectYouTube.isPending}
            >
              Cancel
            </Button>
            <Button
              variant="destructive"
              className="gap-2"
              onClick={() => {
                disconnectYouTube.mutate(undefined, {
                  onSuccess: () => {
                    setDisconnectDialogOpen(false);
                    setCurrentChannelId(null);
                    queryClient.invalidateQueries({ queryKey: ['dashboard'] });
                    queryClient.invalidateQueries({ queryKey: ['creator-brain'] });
                    queryClient.invalidateQueries({ queryKey: ['creator-scores'] });
                    queryClient.invalidateQueries({ queryKey: ['channels'] });
                    queryClient.invalidateQueries({ queryKey: ['sync-history'] });
                  },
                  onError: () => {
                    setDisconnectDialogOpen(false);
                  },
                });
              }}
              disabled={disconnectYouTube.isPending}
            >
              <Trash2 className="w-4 h-4" />
              {disconnectYouTube.isPending ? 'Disconnecting...' : 'Disconnect'}
            </Button>
          </div>
        </section>
      </div>
    )}
    </>
  );
}



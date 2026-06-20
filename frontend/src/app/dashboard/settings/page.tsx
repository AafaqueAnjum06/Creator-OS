"use client";

import { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import {
  Dialog,
  DialogContent,
  DialogTitle,
  DialogDescription,
  DialogTrigger,
  DialogClose,
} from "@/components/ui/dialog";
import { useAuth } from "@/hooks/use-auth";
import {
  getOverview,
  getHealth,
  isOverviewData,
} from "@/services/dashboard.service";
import { syncVideos, syncAnalytics } from "@/services/youtube.service";
import { getApiError } from "@/lib/api";
import { PageHeader } from "@/components/page-header";
import { ErrorBoundary } from "@/components/error-boundary";
import { Card, CardContent } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar";
import { Separator } from "@/components/ui/separator";
import { Badge } from "@/components/ui/badge";
import { toast } from "sonner";
import {
  User,
  Video,
  RefreshCw,
  Heart,
  CheckCircle2,
  AlertCircle,
  Loader2,
  LogOut,
} from "lucide-react";

const API_BASE =
  process.env.NEXT_PUBLIC_API_URL ||
  "http://localhost:8000/api/v1";

function SettingsContent() {
  const { user } = useAuth();
  const queryClient = useQueryClient();
  const [syncingVideos, setSyncingVideos] = useState(false);
  const [syncingAnalytics, setSyncingAnalytics] = useState(false);

  const { data: overview } = useQuery({
    queryKey: ["dashboard", "overview"],
    queryFn: getOverview,
    staleTime: 60 * 1000,
  });

  const {
    data: health,
    isLoading: healthLoading,
    refetch: refetchHealth,
  } = useQuery({
    queryKey: ["health"],
    queryFn: getHealth,
    staleTime: 30 * 1000,
  });

  async function handleSyncVideos() {
    setSyncingVideos(true);
    try {
      const result = await syncVideos();
      queryClient.invalidateQueries({ queryKey: ["videos"] });
      queryClient.invalidateQueries({ queryKey: ["dashboard"] });
      toast.success("Videos synced", {
        description: `${result.videos_created} videos processed`,
      });
    } catch (err) {
      toast.error("Video sync failed", {
        description: getApiError(err),
      });
    } finally {
      setSyncingVideos(false);
    }
  }

  async function handleSyncAnalytics() {
    setSyncingAnalytics(true);
    try {
      const result = await syncAnalytics();
      queryClient.invalidateQueries({ queryKey: ["analytics"] });
      queryClient.invalidateQueries({ queryKey: ["growth"] });
      queryClient.invalidateQueries({ queryKey: ["top-videos"] });
      queryClient.invalidateQueries({ queryKey: ["dashboard"] });
      toast.success("Analytics synced", {
        description: `${result.videos_synced} videos updated`,
      });
    } catch (err) {
      toast.error("Analytics sync failed", {
        description: getApiError(err),
      });
    } finally {
      setSyncingAnalytics(false);
    }
  }

  const initials = user?.name
    ? user.name
        .split(" ")
        .map((n) => n[0])
        .join("")
        .toUpperCase()
        .slice(0, 2)
    : "?";

  const channel =
    overview && isOverviewData(overview) ? overview.channel : null;

  return (
    <div className="space-y-8">
      <PageHeader
        title="Settings"
        description="Manage your account and channel"
      />

      {/* Profile Section */}
      <Card>
        <CardContent className="p-6">
          <div className="mb-4 flex items-center gap-2">
            <User className="h-4 w-4 text-muted-foreground" />
            <h3 className="font-semibold text-foreground">Profile</h3>
          </div>
          <div className="flex flex-col gap-4 sm:flex-row sm:items-center">
            <Avatar className="h-16 w-16">
              <AvatarImage
                src={user?.picture ?? undefined}
                alt={user?.name ?? "User"}
              />
              <AvatarFallback className="text-lg">
                {initials}
              </AvatarFallback>
            </Avatar>
            <div>
              <p className="font-semibold text-foreground">
                {user?.name ?? "Unknown"}
              </p>
              <p className="text-sm text-muted-foreground">
                {user?.email ?? "Unknown email"}
              </p>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Connected Channel */}
      <Card>
        <CardContent className="p-6">
          <div className="mb-4 flex items-center gap-2">
            <Video className="h-4 w-4 text-muted-foreground" />
            <h3 className="font-semibold text-foreground">
              Connected Channel
            </h3>
          </div>
          {channel ? (
            <div className="space-y-3">
              <div className="flex items-center gap-2">
                <CheckCircle2 className="h-4 w-4 text-green-400" />
                <span className="font-medium text-foreground">
                  {channel.title}
                </span>
                <Badge variant="secondary">Active</Badge>
              </div>
              <div className="grid gap-2 text-sm text-muted-foreground sm:grid-cols-3">
                <div>
                  <span className="block text-foreground font-medium">
                    {channel.subscribers.toLocaleString()}
                  </span>
                  Subscribers
                </div>
                <div>
                  <span className="block text-foreground font-medium">
                    {channel.videos.toLocaleString()}
                  </span>
                  Videos
                </div>
                <div>
                  <span className="block text-foreground font-medium">
                    {channel.views.toLocaleString()}
                  </span>
                  Total Views
                </div>
              </div>
            </div>
          ) : (
            <div className="space-y-3">
              <p className="text-sm text-muted-foreground">
                No channel connected. Connect your YouTube channel to start tracking analytics.
              </p>
              <Button
                variant="outline"
                size="sm"
                onClick={async () => {
                  try {
                    const { connectChannel } = await import(
                      "@/services/youtube.service"
                    );
                    const result = await connectChannel();
                    toast.success("Channel connected", {
                      description: `Connected to ${result.title}`,
                    });
                  } catch (err) {
                    toast.error("Failed to connect channel", {
                      description: getApiError(err),
                    });
                  }
                }}
              >
                <Video className="mr-2 h-4 w-4" />
                Connect Channel
              </Button>
            </div>
          )}
        </CardContent>
      </Card>

      {/* Sync Controls */}
      <Card>
        <CardContent className="p-6">
          <div className="mb-4 flex items-center gap-2">
            <RefreshCw className="h-4 w-4 text-muted-foreground" />
            <h3 className="font-semibold text-foreground">
              Sync Controls
            </h3>
          </div>
          <p className="mb-4 text-sm text-muted-foreground">
            Manually trigger data synchronization from YouTube.
          </p>
          <div className="flex flex-col gap-3 sm:flex-row">
            <Button
              variant="outline"
              onClick={handleSyncVideos}
              disabled={syncingVideos || syncingAnalytics}
            >
              {syncingVideos ? (
                <Loader2 className="mr-2 h-4 w-4 animate-spin" />
              ) : (
                <Video className="mr-2 h-4 w-4" />
              )}
              {syncingVideos ? "Syncing..." : "Sync Videos"}
            </Button>
            <Button
              variant="outline"
              onClick={handleSyncAnalytics}
              disabled={syncingVideos || syncingAnalytics}
            >
              {syncingAnalytics ? (
                <Loader2 className="mr-2 h-4 w-4 animate-spin" />
              ) : (
                <RefreshCw className="mr-2 h-4 w-4" />
              )}
              {syncingAnalytics ? "Syncing..." : "Sync Analytics"}
            </Button>
          </div>
        </CardContent>
      </Card>

      {/* System Health */}
      <Card>
        <CardContent className="p-6">
          <div className="mb-4 flex items-center gap-2">
            <Heart className="h-4 w-4 text-muted-foreground" />
            <h3 className="font-semibold text-foreground">
              System Health
            </h3>
          </div>
          {healthLoading ? (
            <div className="flex items-center gap-2">
              <Loader2 className="h-4 w-4 animate-spin text-muted-foreground" />
              <span className="text-sm text-muted-foreground">
                Checking...
              </span>
            </div>
          ) : health ? (
            <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:gap-6">
              <div className="flex items-center gap-2">
                <div
                  className={`h-2 w-2 rounded-full ${health.status === "healthy" ? "bg-green-400" : "bg-red-400"}`}
                />
                <span className="text-sm text-foreground">
                  API: {health.status}
                </span>
              </div>
              <div className="flex items-center gap-2">
                <div
                  className={`h-2 w-2 rounded-full ${health.database === "connected" ? "bg-green-400" : "bg-red-400"}`}
                />
                <span className="text-sm text-foreground">
                  Database: {health.database}
                </span>
              </div>
            </div>
          ) : (
            <div className="flex items-center gap-2">
              <AlertCircle className="h-4 w-4 text-muted-foreground" />
              <span className="text-sm text-muted-foreground">
                Unable to check health
              </span>
              <Button
                variant="ghost"
                size="sm"
                onClick={() => refetchHealth()}
              >
                Retry
              </Button>
            </div>
          )}
        </CardContent>
      </Card>

      {/* Sign Out */}
      <Card>
        <CardContent className="p-6">
          <Dialog>
            <DialogTrigger
              render={
                <Button
                  variant="outline"
                  size="sm"
                  className="border-red-500/20 bg-red-500/10 text-red-400 transition-all duration-200 hover:bg-red-500/20 hover:text-red-300"
                />
              }
            >
              <LogOut className="mr-2 h-4 w-4" />
              Sign Out
            </DialogTrigger>
            <DialogContent>
              <DialogTitle className="flex items-center gap-2">
                <LogOut className="h-4 w-4 text-red-400" />
                Sign Out
              </DialogTitle>
              <DialogDescription>
                Are you sure you want to sign out? You will need to log in again to access your dashboard.
              </DialogDescription>
              <div className="flex justify-end gap-3">
                <DialogClose
                  render={<Button variant="outline" size="sm" />}
                >
                  Cancel
                </DialogClose>
                <Button
                  variant="outline"
                  size="sm"
                  className="border-red-500/20 bg-red-500/10 text-red-400 transition-all duration-200 hover:bg-red-500/20 hover:text-red-300"
                  onClick={() => {
                    window.location.href = `${API_BASE}/auth/logout`;
                  }}
                >
                  <LogOut className="mr-2 h-4 w-4" />
                  Sign Out
                </Button>
              </div>
            </DialogContent>
          </Dialog>
        </CardContent>
      </Card>
    </div>
  );
}

export default function SettingsPage() {
  return (
    <ErrorBoundary>
      <SettingsContent />
    </ErrorBoundary>
  );
}

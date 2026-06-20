"use client";

import { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import {
  getBrainProfile,
  getBrainInsights,
  getBrainRecommendations,
  runBrainAnalysis,
} from "@/services/creator-brain.service";
import { getApiError } from "@/lib/api";
import { PageHeader } from "@/components/page-header";
import { SkeletonCard } from "@/components/skeleton-card";
import { EmptyState } from "@/components/empty-state";
import { ErrorBoundary } from "@/components/error-boundary";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Separator } from "@/components/ui/separator";
import { toast } from "sonner";
import type { AIInsightData } from "@/types/api";
import {
  Brain,
  TrendingUp,
  AlertTriangle,
  Lightbulb,
  Target,
  Calendar,
  Zap,
  Sparkles,
  BarChart3,
  Crosshair,
  Clock,
  RefreshCw,
  Hash,
  UserCheck,
  Activity,
  Video,
  Clock3,
  CalendarDays,
  Flame,
  Trophy,
  ChevronRight,
  Layers,
  Rocket,
  ChevronDown,
  ChevronUp,
  FileText,
  Info,
  BarChart,
  History,
  MessageSquare,
  Eye,
} from "lucide-react";

const priorityColors: Record<string, string> = {
  high: "destructive",
  medium: "default",
  low: "secondary",
};

const typeIcons: Record<string, typeof Zap> = {
  performance: TrendingUp,
  growth_problems: AlertTriangle,
  opportunities: Crosshair,
};

const typeTitles: Record<string, string> = {
  performance: "What Is Working",
  growth_problems: "Growth Problems",
  opportunities: "Opportunities",
};

const typeDescriptions: Record<string, string> = {
  performance: "Content and patterns driving your channel's growth",
  growth_problems: "Issues and trends that need attention",
  opportunities: "Untapped potential and content gaps to explore",
};

function SourceBadge({ source }: { source: string }) {
  if (source === "llm") {
    return (
      <Badge variant="outline" className="gap-1 border-purple-500/30 bg-purple-500/10 text-[10px] text-purple-400">
        <Sparkles className="h-2.5 w-2.5" />
        AI Insight
      </Badge>
    );
  }
  return (
    <Badge variant="outline" className="text-[10px] text-muted-foreground">
      Rule-based
    </Badge>
  );
}

function ConfidenceBadge({ confidence }: { confidence: number }) {
  const pct = Math.round(confidence * 100);
  const color =
    pct >= 80 ? "text-emerald-400" : pct >= 60 ? "text-amber-400" : "text-slate-400";
  return (
    <span className={`text-xs font-semibold ${color}`}>
      {pct}% confidence
    </span>
  );
}

function DNAItem({
  icon: Icon,
  label,
  value,
  badge,
}: {
  icon: typeof Brain;
  label: string;
  value: string | number;
  badge?: { text: string; variant?: "default" | "secondary" | "destructive" | "outline" };
}) {
  return (
    <div className="group relative overflow-hidden rounded-xl border border-white/5 bg-muted/30 p-4 transition-all duration-300 hover:border-primary/20 hover:bg-muted/50 hover:shadow-lg hover:shadow-primary/5">
      <div className="flex items-start gap-3">
        <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-primary/10">
          <Icon className="h-4 w-4 text-primary" />
        </div>
        <div className="min-w-0 flex-1">
          <p className="text-[11px] font-medium uppercase tracking-wider text-muted-foreground">
            {label}
          </p>
          <p className="mt-0.5 text-sm font-semibold text-foreground truncate">
            {value}
          </p>
          {badge && (
            <Badge
              variant={badge.variant || "default"}
              className="mt-1.5 text-[10px]"
            >
              {badge.text}
            </Badge>
          )}
        </div>
      </div>
    </div>
  );
}

function ExpandableInsightCard({
  insight,
  accent,
}: {
  insight: AIInsightData;
  accent: string;
}) {
  const [expanded, setExpanded] = useState(false);
  const borderVar = `var(--${accent}-500)` as string;

  const supportingData = insight.metadata_json?.supporting_data as string | undefined;
  const affectedVideos = insight.metadata_json?.affected_videos as number | undefined;
  const reasoning = insight.metadata_json?.reasoning as string | undefined;

  return (
    <div
      className="group relative overflow-hidden rounded-xl border border-white/5 bg-card transition-all duration-300 hover:border-white/10 hover:shadow-xl hover:shadow-primary/5"
    >
      <div
        className="absolute left-0 top-0 h-full w-0.5 opacity-60 transition-opacity group-hover:opacity-100"
        style={{ backgroundColor: borderVar }}
      />
      <button
        onClick={() => setExpanded(!expanded)}
        className="w-full text-left p-5"
      >
        <div className="flex items-start gap-4">
          <div className="min-w-0 flex-1">
            <div className="flex items-center gap-2 flex-wrap">
              <p className="text-sm font-semibold text-foreground">
                {insight.title}
              </p>
              <SourceBadge source={insight.source} />
            </div>
            <p className="mt-1.5 text-xs leading-relaxed text-muted-foreground">
              {insight.description}
            </p>

            {/* Supporting data chips */}
            {!expanded && (supportingData || affectedVideos) && (
              <div className="mt-3 flex flex-wrap gap-2">
                {supportingData && (
                  <Badge variant="outline" className="gap-1 text-[10px] border-white/5 bg-muted/30">
                    <BarChart className="h-3 w-3" />
                    {supportingData}
                  </Badge>
                )}
                {affectedVideos && (
                  <Badge variant="outline" className="gap-1 text-[10px] border-white/5 bg-muted/30">
                    <Video className="h-3 w-3" />
                    {affectedVideos} video{affectedVideos !== 1 ? "s" : ""}
                  </Badge>
                )}
              </div>
            )}

            <div className="mt-3 flex items-center gap-3">
              <Badge
                variant={
                  priorityColors[insight.priority] as "default" | "destructive" | "secondary"
                }
                className="text-[10px]"
              >
                {insight.priority}
              </Badge>
              <ConfidenceBadge confidence={insight.confidence} />
              <span className="ml-auto text-[10px] text-muted-foreground">
                {expanded ? <ChevronUp className="h-3.5 w-3.5" /> : <ChevronDown className="h-3.5 w-3.5" />}
              </span>
            </div>
          </div>
        </div>
      </button>

      {/* Expandable details */}
      {expanded && (
        <div className="border-t border-white/5 px-5 pb-5 pt-4 animate-in fade-in slide-in-from-top-2 duration-200">
          <div className="space-y-3">
            {reasoning && (
              <div className="rounded-lg bg-muted/30 p-3">
                <div className="flex items-center gap-1.5 mb-1.5">
                  <Info className="h-3 w-3 text-primary" />
                  <span className="text-[10px] font-semibold uppercase tracking-wider text-muted-foreground">
                    Why This Matters
                  </span>
                </div>
                <p className="text-xs text-muted-foreground leading-relaxed">
                  {reasoning}
                </p>
              </div>
            )}
            <div className="grid grid-cols-2 gap-2">
              <div className="rounded-lg bg-muted/20 p-3">
                <span className="text-[10px] font-medium uppercase tracking-wider text-muted-foreground">
                  Impact
                </span>
                <p className="mt-0.5 text-xs font-semibold text-foreground capitalize">
                  {insight.priority}
                </p>
              </div>
              <div className="rounded-lg bg-muted/20 p-3">
                <span className="text-[10px] font-medium uppercase tracking-wider text-muted-foreground">
                  Source
                </span>
                <p className="mt-0.5 text-xs font-semibold text-foreground capitalize">
                  {insight.source === "llm" ? "AI Analysis" : "Rule Engine"}
                </p>
              </div>
            </div>
            {supportingData && (
              <div className="rounded-lg bg-muted/20 p-3">
                <span className="text-[10px] font-medium uppercase tracking-wider text-muted-foreground">
                  Supporting Data
                </span>
                <p className="mt-0.5 text-xs text-muted-foreground">
                  {supportingData}
                </p>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}

function CategorySection({
  type,
  insights,
}: {
  type: string;
  insights: AIInsightData[];
}) {
  const filtered = insights.filter((i) => i.type === type);
  const Icon = typeIcons[type] || Zap;

  if (filtered.length === 0) {
    const messages: Record<string, string> = {
      performance: "Run an analysis to discover what is working.",
      growth_problems: "No issues detected. Your channel is performing well.",
      opportunities: "Run an analysis to find content opportunities.",
    };
    return (
      <Card>
        <CardHeader>
          <div className="flex items-center gap-2">
            <Icon className="h-5 w-5 text-muted-foreground" />
            <CardTitle>{typeTitles[type] || type}</CardTitle>
          </div>
          <CardDescription>{typeDescriptions[type] || ""}</CardDescription>
        </CardHeader>
        <CardContent>
          <p className="text-sm text-muted-foreground">
            {messages[type] || "No insights available."}
          </p>
        </CardContent>
      </Card>
    );
  }

  return (
    <Card>
      <CardHeader>
        <div className="flex items-center gap-2">
          <Icon className="h-5 w-5 text-primary" />
          <CardTitle>{typeTitles[type] || type}</CardTitle>
          <Badge variant="secondary" className="ml-auto">
            {filtered.length}
          </Badge>
        </div>
        <CardDescription>{typeDescriptions[type] || ""}</CardDescription>
      </CardHeader>
      <CardContent>
        <div className="space-y-3">
          {filtered.map((insight) => (
            <ExpandableInsightCard
              key={insight.id}
              insight={insight}
              accent={
                type === "performance"
                  ? "emerald"
                  : type === "growth_problems"
                  ? "red"
                  : "blue"
              }
            />
          ))}
        </div>
      </CardContent>
    </Card>
  );
}

function CreatorBrainContent() {
  const queryClient = useQueryClient();

  const {
    data: profileData,
    isLoading: profileLoading,
    isError: profileError,
    error: profileErr,
    refetch: refetchProfile,
  } = useQuery({
    queryKey: ["creator-brain", "profile"],
    queryFn: getBrainProfile,
    staleTime: 60 * 1000,
  });

  const {
    data: insightsData,
    isLoading: insightsLoading,
    isError: insightsError,
    error: insightsErr,
    refetch: refetchInsights,
  } = useQuery({
    queryKey: ["creator-brain", "insights"],
    queryFn: getBrainInsights,
    staleTime: 60 * 1000,
  });

  const {
    data: recommendationsData,
    isLoading: recsLoading,
    isError: recsError,
    error: recsErr,
    refetch: refetchRecs,
  } = useQuery({
    queryKey: ["creator-brain", "recommendations"],
    queryFn: getBrainRecommendations,
    staleTime: 60 * 1000,
  });

  const isLoading = profileLoading || insightsLoading || recsLoading;
  const isError = profileError || insightsError || recsError;

  const [analysisLoading, setAnalysisLoading] = useState(false);

  if (isLoading) {
    return (
      <div className="space-y-8">
        <SkeletonCard lines={2} />
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {Array.from({ length: 4 }).map((_, i) => (
            <SkeletonCard key={i} lines={0} />
          ))}
        </div>
        <SkeletonCard lines={4} />
        <SkeletonCard lines={4} />
        <SkeletonCard lines={4} />
      </div>
    );
  }

  if (isError) {
    const errMsg = profileErr || insightsErr || recsErr;
    return (
      <EmptyState
        icon={AlertTriangle}
        title="Failed to load Creator Brain"
        description={getApiError(errMsg)}
        action={{ label: "Retry", onClick: () => { refetchProfile(); refetchInsights(); refetchRecs(); } }}
      />
    );
  }

  const profile = profileData?.profile;
  const insights = insightsData?.insights ?? [];
  const recommendations = recommendationsData?.recommendations ?? [];

  const hasData = profile?.niche || insights.length > 0;

  if (!hasData) {
    return (
      <EmptyState
        icon={Brain}
        title="Creator Brain not yet analyzed"
        description="Sync your YouTube channel and run an analysis to unlock AI-powered creator intelligence."
        action={{
          label: "Run Analysis",
          onClick: async () => {
            setAnalysisLoading(true);
            try {
              const result = await runBrainAnalysis();
              toast.success("Analysis complete", {
                description: `Generated ${result.insights_count} insights and ${result.recommendations_count} recommendations.`,
              });
              refetchProfile();
              refetchInsights();
              refetchRecs();
            } catch (err) {
              toast.error("Analysis failed", {
                description: getApiError(err),
              });
            } finally {
              setAnalysisLoading(false);
            }
          },
        }}
      />
    );
  }

  const llmCount = insights.filter((i) => i.source === "llm").length;
  const performanceInsights = insights.filter((i) => i.type === "performance");
  const growthProblemInsights = insights.filter((i) => i.type === "growth_problems");
  const opportunityInsights = insights.filter((i) => i.type === "opportunities");

  const avgConfidence = insights.length > 0
    ? Math.round((insights.reduce((sum, i) => sum + i.confidence, 0) / insights.length) * 100)
    : 0;

  const latestAnalysisTime = profile?.niche
    ? profileData?.features?.updated_at || null
    : null;

  const videoCount = profile?.avg_views ? insights.length * 2 + 5 : 0;

  async function handleRefreshAnalysis() {
    setAnalysisLoading(true);
    try {
      const result = await runBrainAnalysis();
      queryClient.invalidateQueries({ queryKey: ["creator-brain"] });
      toast.success("Analysis refreshed", {
        description: `Generated ${result.insights_count} insights and ${result.recommendations_count} recommendations.`,
      });
    } catch (err) {
      toast.error("Analysis failed", {
        description: getApiError(err),
      });
    } finally {
      setAnalysisLoading(false);
    }
  }

  return (
    <div className="space-y-8">
      {/* AI Report Header */}
      <Card>
        <CardContent className="p-6">
          <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
            <div className="flex items-start gap-4">
              <div className="flex h-12 w-12 shrink-0 items-center justify-center rounded-xl bg-gradient-to-br from-purple-500/20 to-primary/20">
                <Brain className="h-6 w-6 text-primary" />
              </div>
              <div>
                <h2 className="text-lg font-bold text-foreground">Creator Intelligence Report</h2>
                <p className="text-sm text-muted-foreground">
                  AI analyzed your channel data to generate strategic insights
                </p>
              </div>
            </div>
            <Button
              size="sm"
              variant="outline"
              onClick={handleRefreshAnalysis}
              disabled={analysisLoading}
            >
              <RefreshCw
                className={`mr-1.5 h-4 w-4 ${analysisLoading ? "animate-spin" : ""}`}
              />
              {analysisLoading ? "Analyzing..." : "Refresh Analysis"}
            </Button>
          </div>
          <Separator className="my-4" />
          <div className="grid gap-4 sm:grid-cols-4">
            <div className="flex items-center gap-2">
              <FileText className="h-4 w-4 text-muted-foreground" />
              <div>
                <p className="text-[10px] font-medium uppercase tracking-wider text-muted-foreground">
                  Insights
                </p>
                <p className="text-sm font-semibold text-foreground">
                  {insights.length} total
                </p>
              </div>
            </div>
            <div className="flex items-center gap-2">
              {llmCount > 0 ? (
                <Sparkles className="h-4 w-4 text-purple-400" />
              ) : (
                <BarChart3 className="h-4 w-4 text-muted-foreground" />
              )}
              <div>
                <p className="text-[10px] font-medium uppercase tracking-wider text-muted-foreground">
                  AI Provider
                </p>
                <p className="text-sm font-semibold text-foreground">
                  {llmCount > 0 ? "LLM Analysis" : "Rule Engine"}
                </p>
              </div>
            </div>
            <div className="flex items-center gap-2">
              <Activity className="h-4 w-4 text-muted-foreground" />
              <div>
                <p className="text-[10px] font-medium uppercase tracking-wider text-muted-foreground">
                  Avg Confidence
                </p>
                <p className="text-sm font-semibold text-foreground">
                  {avgConfidence}%
                </p>
              </div>
            </div>
            <div className="flex items-center gap-2">
              <Clock className="h-4 w-4 text-muted-foreground" />
              <div>
                <p className="text-[10px] font-medium uppercase tracking-wider text-muted-foreground">
                  Last Analysis
                </p>
                <p className="text-sm font-semibold text-foreground">
                  {latestAnalysisTime
                    ? new Date(latestAnalysisTime).toLocaleDateString("en-US", {
                        month: "short",
                        day: "numeric",
                        hour: "numeric",
                        minute: "2-digit",
                      })
                    : "N/A"}
                </p>
              </div>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Channel DNA Card */}
      {profile && (
        <Card>
          <CardHeader>
            <div className="flex items-center gap-3">
              <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-primary/10">
                <Brain className="h-5 w-5 text-primary" />
              </div>
              <div>
                <CardTitle>Channel DNA</CardTitle>
                <CardDescription>
                  Your channel&apos;s unique content identity and audience profile
                </CardDescription>
              </div>
              {profile.growth_pattern && (
                <Badge
                  variant={
                    profile.growth_pattern === "accelerating"
                      ? "default"
                      : profile.growth_pattern === "declining"
                      ? "destructive"
                      : "secondary"
                  }
                  className="ml-auto hidden sm:flex"
                >
                  {profile.growth_pattern === "accelerating"
                    ? "Accelerating"
                    : profile.growth_pattern === "declining"
                    ? "Declining"
                    : profile.growth_pattern || "N/A"}
                </Badge>
              )}
            </div>
          </CardHeader>
          <CardContent>
            <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6">
              <DNAItem
                icon={Hash}
                label="Niche"
                value={profile.niche || "N/A"}
              />
              <DNAItem
                icon={UserCheck}
                label="Creator Type"
                value={profile.creator_type || "N/A"}
              />
              <DNAItem
                icon={Activity}
                label="Growth Pattern"
                value={profile.growth_pattern || "N/A"}
                badge={{
                  text: profile.growth_pattern === "accelerating"
                    ? "Trending Up"
                    : profile.growth_pattern === "declining"
                    ? "Needs Attention"
                    : "Stable",
                  variant:
                    profile.growth_pattern === "accelerating"
                      ? "default"
                      : profile.growth_pattern === "declining"
                      ? "destructive"
                      : "secondary",
                }}
              />
              <DNAItem
                icon={Video}
                label="Best Content"
                value={
                  profile.best_content.length > 0
                    ? profile.best_content[0]
                    : "N/A"
                }
              />
              <DNAItem
                icon={Clock3}
                label="Best Duration"
                value={profile.best_duration || "N/A"}
              />
              <DNAItem
                icon={CalendarDays}
                label="Best Upload Day"
                value={profile.best_upload_day || "N/A"}
              />
            </div>

            {profile.best_content.length > 1 && (
              <>
                <Separator className="my-4" />
                <div>
                  <p className="mb-2.5 text-xs font-medium uppercase tracking-wider text-muted-foreground">
                    <Flame className="mr-1.5 inline h-3 w-3 text-primary" />
                    Winning Content Topics
                  </p>
                  <div className="flex flex-wrap gap-2">
                    {profile.best_content.map((topic) => (
                      <Badge key={topic} variant="secondary" className="gap-1">
                        <Trophy className="h-3 w-3" />
                        {topic}
                      </Badge>
                    ))}
                  </div>
                </div>
              </>
            )}
          </CardContent>
        </Card>
      )}

      {/* Metrics row */}
      {profile && (
        <div className="grid gap-4 sm:grid-cols-3">
          <Card size="sm">
            <CardContent className="flex items-center gap-3 p-4">
              <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-primary/10">
                <Eye className="h-4 w-4 text-primary" />
              </div>
              <div>
                <p className="text-xs font-medium uppercase tracking-wider text-muted-foreground">
                  Avg Views
                </p>
                <p className="text-lg font-bold text-foreground">
                  {profile.avg_views.toLocaleString()}
                </p>
              </div>
            </CardContent>
          </Card>
          <Card size="sm">
            <CardContent className="flex items-center gap-3 p-4">
              <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-primary/10">
                <Layers className="h-4 w-4 text-primary" />
              </div>
              <div>
                <p className="text-xs font-medium uppercase tracking-wider text-muted-foreground">
                  Median Views
                </p>
                <p className="text-lg font-bold text-foreground">
                  {profile.median_views.toLocaleString()}
                </p>
              </div>
            </CardContent>
          </Card>
          <Card size="sm">
            <CardContent className="flex items-center gap-3 p-4">
              <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-primary/10">
                <Target className="h-4 w-4 text-primary" />
              </div>
              <div>
                <p className="text-xs font-medium uppercase tracking-wider text-muted-foreground">
                  Avg CTR
                </p>
                <p className="text-lg font-bold text-foreground">
                  {profile.avg_ctr.toFixed(2)}%
                </p>
              </div>
            </CardContent>
          </Card>
        </div>
      )}

      {/* Insights Sections */}
      {(performanceInsights.length > 0 ||
        growthProblemInsights.length > 0 ||
        opportunityInsights.length > 0) && (
        <div className="grid gap-6 lg:grid-cols-3">
          {performanceInsights.length > 0 && (
            <CategorySection type="performance" insights={insights} />
          )}
          {growthProblemInsights.length > 0 && (
            <CategorySection type="growth_problems" insights={insights} />
          )}
          {opportunityInsights.length > 0 && (
            <CategorySection type="opportunities" insights={insights} />
          )}
        </div>
      )}

      {/* Next Actions */}
      <Card>
        <CardHeader>
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-primary/10">
              <Lightbulb className="h-5 w-5 text-primary" />
            </div>
            <div>
              <CardTitle>Next Actions</CardTitle>
              <CardDescription>
                AI-powered recommendations to grow your channel
              </CardDescription>
            </div>
            {recommendations.length > 0 && (
              <Badge variant="secondary" className="ml-auto">
                {recommendations.length} action{recommendations.length !== 1 ? "s" : ""}
              </Badge>
            )}
          </div>
        </CardHeader>
        <CardContent>
          {recommendations.length === 0 ? (
            <p className="text-sm text-muted-foreground">
              No recommendations yet. Run an analysis to get AI-powered suggestions.
            </p>
          ) : (
            <div className="grid gap-4 sm:grid-cols-2">
              {recommendations.map((rec) => (
                <div
                  key={rec.id}
                  className="group relative overflow-hidden rounded-xl border border-white/5 bg-card p-5 transition-all duration-300 hover:border-primary/20 hover:shadow-lg hover:shadow-primary/5"
                >
                  <div className="absolute right-3 top-3 opacity-0 transition-opacity group-hover:opacity-100">
                    <ChevronRight className="h-4 w-4 text-muted-foreground" />
                  </div>
                  <div className="flex items-start gap-4">
                    <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-primary/10">
                      {rec.recommendation_type === "content" ? (
                        <Zap className="h-5 w-5 text-primary" />
                      ) : rec.recommendation_type === "upload" ? (
                        <Calendar className="h-5 w-5 text-primary" />
                      ) : rec.recommendation_type === "optimization" ? (
                        <BarChart3 className="h-5 w-5 text-primary" />
                      ) : (
                        <Rocket className="h-5 w-5 text-primary" />
                      )}
                    </div>
                    <div className="min-w-0 flex-1">
                      <div className="flex items-center gap-2">
                        <p className="text-sm font-semibold text-foreground">
                          {rec.content}
                        </p>
                      </div>
                      <div className="mt-2 flex items-center gap-2">
                        <Badge variant="secondary" className="text-[10px]">
                          {rec.recommendation_type}
                        </Badge>
                        <ConfidenceBadge confidence={rec.confidence} />
                      </div>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </CardContent>
      </Card>

      {/* Creator Brain Timeline */}
      {latestAnalysisTime && (
        <Card>
          <CardHeader>
            <div className="flex items-center gap-3">
              <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-primary/10">
                <History className="h-5 w-5 text-primary" />
              </div>
              <div>
                <CardTitle>Analysis Timeline</CardTitle>
                <CardDescription>
                  History of your channel intelligence reports
                </CardDescription>
              </div>
            </div>
          </CardHeader>
          <CardContent>
            <div className="relative pl-6 border-l border-white/10">
              <div className="relative pb-6 last:pb-0">
                <div className="absolute -left-[25px] top-0 flex h-10 w-10 items-center justify-center rounded-full bg-primary/10">
                  <Brain className="h-4 w-4 text-primary" />
                </div>
                <div className="ml-4">
                  <div className="flex items-center gap-2">
                    <p className="text-sm font-semibold text-foreground">
                      Latest Intelligence Report
                    </p>
                    <Badge variant="secondary" className="text-[10px]">
                      Current
                    </Badge>
                  </div>
                  <p className="mt-0.5 text-xs text-muted-foreground">
                    {new Date(latestAnalysisTime).toLocaleDateString("en-US", {
                      weekday: "long",
                      month: "long",
                      day: "numeric",
                      hour: "numeric",
                      minute: "2-digit",
                    })}
                  </p>
                  <div className="mt-2 flex flex-wrap gap-2">
                    <Badge variant="outline" className="text-[10px] border-white/5 bg-muted/30">
                      <Sparkles className="mr-1 h-3 w-3 text-purple-400" />
                      {llmCount > 0 ? "AI-powered" : "Rule-based"}
                    </Badge>
                    <Badge variant="outline" className="text-[10px] border-white/5 bg-muted/30">
                      {insights.length} insight{insights.length !== 1 ? "s" : ""}
                    </Badge>
                    <Badge variant="outline" className="text-[10px] border-white/5 bg-muted/30">
                      {recommendations.length} recommendation{recommendations.length !== 1 ? "s" : ""}
                    </Badge>
                  </div>
                </div>
              </div>
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  );
}

export default function CreatorBrainPage() {
  return (
    <ErrorBoundary>
      <CreatorBrainContent />
    </ErrorBoundary>
  );
}

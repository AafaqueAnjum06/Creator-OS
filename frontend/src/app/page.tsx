"use client";

import { useAuth } from "@/hooks/use-auth";
import { useRouter } from "next/navigation";
import { useEffect } from "react";
import {
  BarChart3,
  TrendingUp,
  Video,
  Shield,
  RefreshCw,
  Zap,
  ArrowRight,
  ExternalLink,
  Globe,
  Loader2,
} from "lucide-react";
import { Button } from "@/components/ui/button";

const API_BASE =
  process.env.NEXT_PUBLIC_API_URL ||
  "http://localhost:8000/api/v1";

export default function LandingPage() {
  const { isAuthenticated, isLoading } = useAuth();
  const router = useRouter();

  useEffect(() => {
    if (isAuthenticated) {
      router.replace("/dashboard");
    }
  }, [isAuthenticated, router]);

  if (isLoading) {
    return (
      <div className="flex min-h-screen items-center justify-center">
        <Loader2 className="h-6 w-6 animate-spin text-muted-foreground" />
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-background">
      {/* Navigation */}
      <nav className="sticky top-0 z-50 border-b border-border/50 bg-background/80 backdrop-blur-xl">
        <div className="mx-auto flex h-16 max-w-7xl items-center justify-between px-4 sm:px-6 lg:px-8">
          <div className="flex items-center gap-2">
            <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-primary">
              <BarChart3 className="h-4 w-4 text-primary-foreground" />
            </div>
            <span className="text-lg font-semibold text-foreground">
              Creator Analytics
            </span>
          </div>
          <Button
            size="sm"
            onClick={() => {
              window.location.href = `${API_BASE}/auth/login`;
            }}
          >
            Sign in with Google
          </Button>
        </div>
      </nav>

      {/* Hero */}
      <section className="relative overflow-hidden">
        {/* Background gradient */}
        <div className="absolute inset-0 bg-gradient-to-b from-primary/5 via-transparent to-transparent" />
        <div className="absolute left-1/2 top-0 -z-10 h-[600px] w-[600px] -translate-x-1/2 rounded-full bg-primary/10 blur-3xl" />

        <div className="relative mx-auto max-w-7xl px-4 pb-24 pt-20 sm:px-6 sm:pt-28 lg:px-8 lg:pt-32">
          <div className="mx-auto max-w-3xl text-center">
            <div className="mb-6 inline-flex items-center gap-2 rounded-full border border-border bg-card/50 px-4 py-1.5 text-sm text-muted-foreground backdrop-blur-sm">
              <Zap className="h-3.5 w-3.5 text-primary" />
              Real-time YouTube analytics for creators
            </div>
            <h1 className="text-4xl font-bold tracking-tight text-foreground sm:text-5xl lg:text-6xl">
              Understand your audience.{" "}
              <span className="bg-gradient-to-r from-primary via-primary/80 to-muted-foreground bg-clip-text text-transparent">
                Grow your channel.
              </span>
            </h1>
            <p className="mx-auto mt-6 max-w-2xl text-lg leading-relaxed text-muted-foreground">
              Professional analytics dashboard for YouTube creators.
              Track views, engagement, and growth with beautiful
              real-time visualizations. No complexity, just clarity.
            </p>
            <div className="mt-10 flex flex-col items-center gap-4 sm:flex-row sm:justify-center">
              <Button
                size="lg"
                className="gap-2 px-8"
                onClick={() => {
                  window.location.href = `${API_BASE}/auth/login`;
                }}
              >
                Get Started Free
                <ArrowRight className="h-4 w-4" />
              </Button>
              <p className="text-sm text-muted-foreground">
                Connect your YouTube channel in seconds
              </p>
            </div>
          </div>
        </div>
      </section>

      {/* Dashboard Preview */}
      <section className="relative py-16">
        <div className="mx-auto max-w-5xl px-4 sm:px-6 lg:px-8">
          <div className="overflow-hidden rounded-2xl border border-border bg-card shadow-2xl shadow-black/20">
            {/* Mock window bar */}
            <div className="flex items-center gap-2 border-b border-border px-4 py-3">
              <div className="h-3 w-3 rounded-full bg-red-500/60" />
              <div className="h-3 w-3 rounded-full bg-yellow-500/60" />
              <div className="h-3 w-3 rounded-full bg-green-500/60" />
              <div className="ml-4 h-5 flex-1 rounded-md bg-muted/50" />
            </div>
            {/* Mock dashboard */}
            <div className="p-6">
              <div className="grid grid-cols-2 gap-4 sm:grid-cols-4">
                {[
                  { label: "Subscribers", value: "12,847", color: "text-blue-400" },
                  { label: "Total Views", value: "1.2M", color: "text-green-400" },
                  { label: "Total Likes", value: "89.4K", color: "text-purple-400" },
                  { label: "Videos", value: "156", color: "text-amber-400" },
                ].map((stat) => (
                  <div
                    key={stat.label}
                    className="rounded-xl border border-border bg-background/50 p-4"
                  >
                    <p className="text-xs text-muted-foreground">
                      {stat.label}
                    </p>
                    <p className={`mt-1 text-2xl font-bold ${stat.color}`}>
                      {stat.value}
                    </p>
                  </div>
                ))}
              </div>
              {/* Mock chart */}
              <div className="mt-6 rounded-xl border border-border bg-background/50 p-4">
                <div className="flex items-center justify-between">
                  <p className="text-sm font-medium text-foreground">
                    Views Over Time
                  </p>
                  <div className="flex gap-2">
                    {["7d", "30d", "90d"].map((r) => (
                      <span
                        key={r}
                        className="rounded-md bg-muted px-2 py-0.5 text-xs text-muted-foreground"
                      >
                        {r}
                      </span>
                    ))}
                  </div>
                </div>
                <div className="mt-4 flex h-32 items-end gap-1">
                  {[40, 55, 35, 70, 50, 80, 60, 90, 45, 75, 85, 65, 95, 70, 88, 55, 72, 90, 60, 82].map(
                    (h, i) => (
                      <div
                        key={i}
                        className="flex-1 rounded-t-sm bg-gradient-to-t from-primary/40 to-primary/80"
                        style={{ height: `${h}%` }}
                      />
                    )
                  )}
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Features */}
      <section className="py-24">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
          <div className="mx-auto max-w-2xl text-center">
            <h2 className="text-3xl font-bold tracking-tight text-foreground sm:text-4xl">
              Everything you need to grow
            </h2>
            <p className="mt-4 text-lg text-muted-foreground">
              Powerful analytics tools designed specifically for
              YouTube creators who want to understand their audience.
            </p>
          </div>
          <div className="mt-16 grid gap-8 sm:grid-cols-2 lg:grid-cols-3">
            {[
              {
                icon: BarChart3,
                title: "Real-time Analytics",
                description:
                  "Track views, likes, comments, and subscriber growth with beautiful time-series charts updated on every sync.",
              },
              {
                icon: TrendingUp,
                title: "Growth Tracking",
                description:
                  "See which videos are gaining momentum. Track view velocity and engagement deltas between sync cycles.",
              },
              {
                icon: Video,
                title: "Video Performance",
                description:
                  "Browse your entire video library with sortable metrics, thumbnails, and engagement breakdowns.",
              },
              {
                icon: Zap,
                title: "One-Click Sync",
                description:
                  "Pull the latest data from YouTube with a single click. Videos and analytics sync in parallel for speed.",
              },
              {
                icon: Shield,
                title: "Privacy First",
                description:
                  "Your data stays on your infrastructure. We use httpOnly cookies and never store tokens in URLs.",
              },
              {
                icon: RefreshCw,
                title: "Historical Snapshots",
                description:
                  "Every sync creates a snapshot, building a rich historical dataset for trend analysis over time.",
              },
            ].map((feature) => {
              const Icon = feature.icon;
              return (
                <div
                  key={feature.title}
                  className="group rounded-2xl border border-border bg-card p-6 transition-all hover:border-primary/30 hover:shadow-lg hover:shadow-primary/5"
                >
                  <div className="mb-4 flex h-10 w-10 items-center justify-center rounded-lg bg-primary/10">
                    <Icon className="h-5 w-5 text-primary" />
                  </div>
                  <h3 className="text-lg font-semibold text-foreground">
                    {feature.title}
                  </h3>
                  <p className="mt-2 text-sm leading-relaxed text-muted-foreground">
                    {feature.description}
                  </p>
                </div>
              );
            })}
          </div>
        </div>
      </section>

      {/* Benefits */}
      <section className="border-t border-border bg-card/30 py-24">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
          <div className="mx-auto max-w-2xl text-center">
            <h2 className="text-3xl font-bold tracking-tight text-foreground sm:text-4xl">
              Built for serious creators
            </h2>
            <p className="mt-4 text-lg text-muted-foreground">
              Not a toy dashboard. A professional analytics platform.
            </p>
          </div>
          <div className="mt-16 space-y-16">
            {[
              {
                title: "Data-Driven Insights",
                description:
                  "Stop guessing what works. See exactly which videos drive the most engagement, which topics resonate, and where your growth comes from. Daily and weekly time-series views reveal trends you'd otherwise miss.",
                highlights: ["Daily & weekly trend charts", "Engagement rate analysis", "Top-performing video identification"],
              },
              {
                title: "Automated Data Pipeline",
                description:
                  "One-click sync pulls your entire video library and analytics snapshot. Each sync builds historical data automatically. No manual exports, no CSV files, no spreadsheet chaos.",
                highlights: ["Parallel video + analytics sync", "Historical snapshot accumulation", "Incremental growth tracking"],
              },
              {
                title: "Self-Hosted & Private",
                description:
                  "Your YouTube data stays on your infrastructure. Deploy with Docker, connect your database, and own your analytics. No third-party data sharing, no privacy concerns.",
                highlights: ["Docker-ready deployment", "Your database, your data", "httpOnly cookie authentication"],
              },
            ].map((benefit, i) => (
              <div
                key={benefit.title}
                className={`flex flex-col gap-8 lg:flex-row lg:items-center ${i % 2 === 1 ? "lg:flex-row-reverse" : ""}`}
              >
                <div className="flex-1">
                  <h3 className="text-2xl font-bold text-foreground">
                    {benefit.title}
                  </h3>
                  <p className="mt-3 text-muted-foreground leading-relaxed">
                    {benefit.description}
                  </p>
                  <ul className="mt-4 space-y-2">
                    {benefit.highlights.map((h) => (
                      <li
                        key={h}
                        className="flex items-center gap-2 text-sm text-foreground"
                      >
                        <div className="h-1.5 w-1.5 rounded-full bg-primary" />
                        {h}
                      </li>
                    ))}
                  </ul>
                </div>
                <div className="flex-1">
                  <div className="rounded-2xl border border-border bg-card p-6">
                    {/* Mini visualization for each benefit */}
                    {i === 0 && (
                      <div className="space-y-3">
                        <div className="flex items-center gap-3">
                          <span className="w-16 text-xs text-muted-foreground">Mon</span>
                          <div className="h-3 flex-1 rounded-full bg-muted">
                            <div className="h-3 w-3/4 rounded-full bg-primary/60" />
                          </div>
                          <span className="w-12 text-right text-xs text-foreground">2.4K</span>
                        </div>
                        <div className="flex items-center gap-3">
                          <span className="w-16 text-xs text-muted-foreground">Tue</span>
                          <div className="h-3 flex-1 rounded-full bg-muted">
                            <div className="h-3 w-4/5 rounded-full bg-primary/70" />
                          </div>
                          <span className="w-12 text-right text-xs text-foreground">3.1K</span>
                        </div>
                        <div className="flex items-center gap-3">
                          <span className="w-16 text-xs text-muted-foreground">Wed</span>
                          <div className="h-3 flex-1 rounded-full bg-muted">
                            <div className="h-3 w-[95%] rounded-full bg-primary" />
                          </div>
                          <span className="w-12 text-right text-xs text-foreground">4.8K</span>
                        </div>
                        <div className="flex items-center gap-3">
                          <span className="w-16 text-xs text-muted-foreground">Thu</span>
                          <div className="h-3 flex-1 rounded-full bg-muted">
                            <div className="h-3 w-2/3 rounded-full bg-primary/50" />
                          </div>
                          <span className="w-12 text-right text-xs text-foreground">2.1K</span>
                        </div>
                      </div>
                    )}
                    {i === 1 && (
                      <div className="space-y-4">
                        {[
                          { label: "Videos synced", value: "156", sub: "+3 new" },
                          { label: "Snapshots taken", value: "48", sub: "2x daily" },
                          { label: "Growth tracked", value: "32 days", sub: "since first sync" },
                        ].map((item) => (
                          <div key={item.label} className="flex items-center justify-between rounded-lg border border-border bg-background/50 p-3">
                            <div>
                              <p className="text-xs text-muted-foreground">{item.label}</p>
                              <p className="text-lg font-bold text-foreground">{item.value}</p>
                            </div>
                            <span className="rounded-full bg-green-500/10 px-2 py-0.5 text-xs text-green-400">
                              {item.sub}
                            </span>
                          </div>
                        ))}
                      </div>
                    )}
                    {i === 2 && (
                      <div className="space-y-3">
                        <div className="flex items-center gap-2 rounded-lg border border-green-500/20 bg-green-500/5 p-3">
                          <Shield className="h-4 w-4 text-green-400" />
                          <span className="text-sm text-green-400">Authentication: httpOnly cookie</span>
                        </div>
                        <div className="flex items-center gap-2 rounded-lg border border-green-500/20 bg-green-500/5 p-3">
                          <Shield className="h-4 w-4 text-green-400" />
                          <span className="text-sm text-green-400">Database: Your infrastructure</span>
                        </div>
                        <div className="flex items-center gap-2 rounded-lg border border-green-500/20 bg-green-500/5 p-3">
                          <Shield className="h-4 w-4 text-green-400" />
                          <span className="text-sm text-green-400">Tokens: Never in URLs</span>
                        </div>
                      </div>
                    )}
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* CTA */}
      <section className="py-24">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
          <div className="relative overflow-hidden rounded-3xl border border-border bg-card p-12 text-center sm:p-16">
            <div className="absolute inset-0 bg-gradient-to-br from-primary/5 via-transparent to-primary/10" />
            <div className="relative">
              <h2 className="text-3xl font-bold tracking-tight text-foreground sm:text-4xl">
                Ready to understand your audience?
              </h2>
              <p className="mx-auto mt-4 max-w-xl text-lg text-muted-foreground">
                Connect your YouTube channel and start tracking your
                growth in under a minute. Completely free and
                self-hosted.
              </p>
              <Button
                size="lg"
                className="mt-8 gap-2 px-8"
                onClick={() => {
                  window.location.href = `${API_BASE}/auth/login`;
                }}
              >
                Connect Your Channel
                <ArrowRight className="h-4 w-4" />
              </Button>
            </div>
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="border-t border-border py-12">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
          <div className="flex flex-col items-center justify-between gap-4 sm:flex-row">
            <div className="flex items-center gap-2">
              <div className="flex h-6 w-6 items-center justify-center rounded-md bg-primary">
                <BarChart3 className="h-3 w-3 text-primary-foreground" />
              </div>
              <span className="text-sm font-medium text-foreground">
                Creator Analytics
              </span>
            </div>
            <p className="text-sm text-muted-foreground">
              Open-source YouTube analytics for creators.
            </p>
            <div className="flex items-center gap-4">
              <a
                href="https://github.com"
                target="_blank"
                rel="noopener noreferrer"
                className="text-muted-foreground transition-colors hover:text-foreground"
              >
                <ExternalLink className="h-4 w-4" />
              </a>
              <a
                href="https://twitter.com"
                target="_blank"
                rel="noopener noreferrer"
                className="text-muted-foreground transition-colors hover:text-foreground"
              >
                <Globe className="h-4 w-4" />
              </a>
            </div>
          </div>
        </div>
      </footer>
    </div>
  );
}

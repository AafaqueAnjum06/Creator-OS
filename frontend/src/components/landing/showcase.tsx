"use client";

import { BarChart3, Eye, TrendingUp, Clock, Video, ThumbsUp } from "lucide-react";

export function ShowcaseSection() {
  return (
    <section id="showcase" className="relative py-24">
      <div className="absolute inset-0 bg-gradient-to-b from-background via-primary/[0.02] to-background" />

      <div className="relative mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
        <div className="mx-auto max-w-2xl text-center">
          <h2 className="text-3xl font-bold tracking-tight text-foreground sm:text-4xl">
            Your creator command center
          </h2>
          <p className="mt-4 text-lg text-muted-foreground">
            Everything you need to monitor, analyze, and grow your
            channel in one beautiful interface.
          </p>
        </div>

        <div className="mt-16">
          <div className="glass-card-strong rounded-2xl overflow-hidden shadow-2xl shadow-black/40">
            <div className="flex items-center gap-2 border-b border-border/50 px-5 py-3.5 bg-background/20">
              <div className="flex gap-1.5">
                <div className="h-2.5 w-2.5 rounded-full bg-red-500/60" />
                <div className="h-2.5 w-2.5 rounded-full bg-yellow-500/60" />
                <div className="h-2.5 w-2.5 rounded-full bg-green-500/60" />
              </div>
              <div className="ml-3 flex items-center gap-2">
                <span className="text-xs text-muted-foreground">Creator Analytics</span>
                <span className="text-xs text-muted-foreground/50">/</span>
                <span className="text-xs text-primary">dashboard</span>
              </div>
            </div>

            <div className="p-6 space-y-6">
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
                {[
                  { label: "Total Views", value: "4.8M", change: "+24%", icon: Eye, color: "from-blue-500/20 to-blue-500/5" },
                  { label: "Subscribers", value: "128K", change: "+12%", icon: TrendingUp, color: "from-emerald-500/20 to-emerald-500/5" },
                  { label: "Watch Time", value: "284K hrs", change: "+18%", icon: Clock, color: "from-purple-500/20 to-purple-500/5" },
                  { label: "Videos", value: "156", change: "+8", icon: Video, color: "from-amber-500/20 to-amber-500/5" },
                ].map((stat) => {
                  const Icon = stat.icon;
                  return (
                    <div
                      key={stat.label}
                      className="rounded-xl border border-border/30 bg-gradient-to-br from-background/40 to-background/20 p-4"
                    >
                      <div className="flex items-center justify-between mb-2">
                        <p className="text-[11px] font-medium uppercase tracking-wider text-muted-foreground">
                          {stat.label}
                        </p>
                        <div className={`h-7 w-7 rounded-lg bg-gradient-to-br ${stat.color} flex items-center justify-center`}>
                          <Icon className="h-3.5 w-3.5 text-muted-foreground" />
                        </div>
                      </div>
                      <p className="text-xl font-bold text-foreground">{stat.value}</p>
                      <span className="text-xs text-emerald-400">{stat.change}</span>
                    </div>
                  );
                })}
              </div>

              <div className="grid gap-6 lg:grid-cols-3">
                <div className="lg:col-span-2 rounded-xl border border-border/30 bg-gradient-to-br from-background/40 to-background/20 p-5">
                  <div className="flex items-center justify-between mb-4">
                    <div>
                      <p className="text-sm font-medium text-foreground">Views Over Time</p>
                      <p className="text-[11px] text-muted-foreground mt-0.5">Last 30 days</p>
                    </div>
                    <div className="flex items-center gap-2">
                      {["7d", "30d", "90d"].map((r) => (
                        <span
                          key={r}
                          className={`px-2.5 py-1 text-[11px] rounded-md font-medium transition-colors ${
                            r === "30d"
                              ? "bg-primary/20 text-primary"
                              : "bg-muted/20 text-muted-foreground hover:bg-muted/30"
                          }`}
                        >
                          {r}
                        </span>
                      ))}
                    </div>
                  </div>
                  <div className="flex h-40 items-end gap-1">
                    {[
                      30, 42, 28, 55, 38, 62, 45, 70, 48, 75, 52, 80,
                      58, 85, 62, 72, 68, 88, 65, 82, 70, 92, 75, 85,
                      72, 78, 68, 88, 82, 95,
                    ].map((h, i) => (
                      <div
                        key={i}
                        className="flex-1 rounded-sm bg-gradient-to-t from-primary/25 to-primary/50 hover:from-primary/40 hover:to-primary/70 transition-all duration-300"
                        style={{ height: `${h}%` }}
                      />
                    ))}
                  </div>
                </div>

                <div className="rounded-xl border border-border/30 bg-gradient-to-br from-background/40 to-background/20 p-5">
                  <p className="text-sm font-medium text-foreground mb-4">Top Videos</p>
                  <div className="space-y-3">
                    {[
                      { title: "How We Built Our Engine", views: "124K", likes: "8.2K" },
                      { title: "Complete Guide to Analytics", views: "89K", likes: "5.1K" },
                      { title: "Why Creators Need Data", views: "67K", likes: "4.3K" },
                      { title: "YouTube Algorithm 2026", views: "52K", likes: "3.8K" },
                    ].map((video) => (
                      <div
                        key={video.title}
                        className="flex items-center gap-3 group cursor-pointer"
                      >
                        <div className="h-8 w-12 rounded-md bg-gradient-to-br from-primary/10 to-secondary/10 flex items-center justify-center flex-shrink-0">
                          <BarChart3 className="h-3.5 w-3.5 text-primary/30" />
                        </div>
                        <div className="min-w-0 flex-1">
                          <p className="text-xs font-medium text-foreground truncate group-hover:text-primary transition-colors">
                            {video.title}
                          </p>
                          <div className="flex items-center gap-2 mt-0.5">
                            <span className="text-[10px] text-muted-foreground flex items-center gap-1">
                              <Eye className="h-3 w-3" /> {video.views}
                            </span>
                            <span className="text-[10px] text-muted-foreground flex items-center gap-1">
                              <ThumbsUp className="h-3 w-3" /> {video.likes}
                            </span>
                          </div>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}

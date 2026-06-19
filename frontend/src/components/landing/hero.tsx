"use client";

import { ArrowRight, Shield, Eye, TrendingUp, Users } from "lucide-react";
import { Button } from "@/components/ui/button";
import { API_BASE } from "@/lib/constants";

export function HeroSection() {
  const handleConnect = () => {
    window.location.href = `${API_BASE}/auth/login`;
  };

  return (
    <section className="relative min-h-screen overflow-hidden flex items-center">
      <div className="absolute inset-0 bg-gradient-to-b from-primary/5 via-transparent to-background" />
      <div className="absolute left-1/2 top-0 -z-10 h-[800px] w-[800px] -translate-x-1/2 rounded-full bg-primary/5 blur-3xl" />
      <div className="absolute right-0 top-1/4 -z-10 h-[400px] w-[400px] rounded-full bg-secondary/5 blur-3xl" />

      <div className="relative mx-auto max-w-7xl px-4 pt-32 pb-20 sm:px-6 sm:pt-40 lg:px-8 lg:pt-44">
        <div className="grid gap-16 lg:grid-cols-2 lg:gap-12 items-center">
          <div className="max-w-xl">
            <div className="mb-6 inline-flex items-center gap-2 rounded-full border border-primary/20 bg-primary/5 px-4 py-1.5 text-sm text-primary backdrop-blur-sm">
              <div className="h-1.5 w-1.5 rounded-full bg-primary animate-pulse-soft" />
              Real-time YouTube analytics for creators
            </div>

            <h1 className="text-4xl font-bold tracking-tight text-foreground sm:text-5xl lg:text-6xl leading-tight">
              Understand your content.{" "}
              <span className="text-gradient-accent">
                Grow your audience.
              </span>
            </h1>

            <p className="mt-6 text-lg leading-relaxed text-muted-foreground max-w-lg">
              Track performance, discover what works, and understand
              your channel growth with a powerful analytics dashboard
              built for creators.
            </p>

            <div className="mt-10 flex flex-col gap-4 sm:flex-row sm:items-center">
              <Button
                size="lg"
                className="gap-2 px-8 h-11 bg-gradient-brand text-white border-0 hover:opacity-90 transition-all duration-300 hover:shadow-lg hover:shadow-primary/20"
                onClick={handleConnect}
              >
                Connect YouTube
                <ArrowRight className="h-4 w-4" />
              </Button>
              <Button
                size="lg"
                variant="outline"
                className="gap-2 px-8 h-11 border-border/50 hover:bg-muted/50"
                onClick={handleConnect}
              >
                Explore Dashboard
              </Button>
            </div>

            <div className="mt-8 flex flex-col gap-2 text-sm text-muted-foreground">
              <div className="flex items-center gap-2">
                <Shield className="h-3.5 w-3.5 text-secondary" />
                Secure Google OAuth authentication
              </div>
              <div className="flex items-center gap-2">
                <Shield className="h-3.5 w-3.5 text-secondary" />
                Your analytics stay private
              </div>
            </div>
          </div>

          <div className="relative lg:pl-8">
            <div className="absolute -inset-4 bg-gradient-brand/5 rounded-3xl blur-3xl" />
            <div className="relative glass-card-strong rounded-2xl overflow-hidden shadow-2xl shadow-black/40">
              <div className="flex items-center gap-2 border-b border-border/50 px-5 py-3.5">
                <div className="flex gap-1.5">
                  <div className="h-2.5 w-2.5 rounded-full bg-red-500/60" />
                  <div className="h-2.5 w-2.5 rounded-full bg-yellow-500/60" />
                  <div className="h-2.5 w-2.5 rounded-full bg-green-500/60" />
                </div>
                <div className="ml-3 h-5 flex-1 rounded-md bg-muted/30 max-w-[200px]" />
              </div>

              <div className="p-5 space-y-5">
                <div className="grid grid-cols-3 gap-3">
                  {[
                    {
                      label: "Subscribers",
                      value: "128K",
                      change: "+12%",
                      icon: Users,
                    },
                    {
                      label: "Views",
                      value: "4.8M",
                      change: "+24%",
                      icon: Eye,
                    },
                    {
                      label: "Engagement",
                      value: "8.6%",
                      change: "+3.2%",
                      icon: TrendingUp,
                    },
                  ].map((stat) => {
                    const Icon = stat.icon;
                    return (
                      <div
                        key={stat.label}
                        className="rounded-xl bg-background/40 border border-border/30 p-3.5 hover:border-primary/20 transition-colors duration-300"
                      >
                        <div className="flex items-center justify-between mb-2">
                          <p className="text-[10px] font-medium uppercase tracking-wider text-muted-foreground">
                            {stat.label}
                          </p>
                          <Icon className="h-3 w-3 text-primary/60" />
                        </div>
                        <p className="text-lg font-bold text-foreground">
                          {stat.value}
                        </p>
                        <div className="flex items-center gap-1 mt-1">
                          <span className="text-[10px] font-medium text-emerald-400 bg-emerald-500/10 px-1.5 py-0.5 rounded-full">
                            {stat.change}
                          </span>
                        </div>
                      </div>
                    );
                  })}
                </div>

                <div className="rounded-xl bg-background/40 border border-border/30 p-4">
                  <div className="flex items-center justify-between mb-3">
                    <p className="text-xs font-medium text-foreground">
                      Views Over Time
                    </p>
                    <div className="flex gap-1.5">
                      {["7d", "30d", "90d"].map((r) => (
                        <span
                          key={r}
                          className={`rounded-md px-2 py-0.5 text-[10px] font-medium ${
                            r === "30d"
                              ? "bg-primary/20 text-primary"
                              : "bg-muted/30 text-muted-foreground"
                          }`}
                        >
                          {r}
                        </span>
                      ))}
                    </div>
                  </div>
                  <div className="flex h-24 items-end gap-[3px]">
                    {[
                      35, 45, 30, 55, 42, 65, 48, 72, 50, 78, 55, 82,
                      60, 88, 65, 75, 70, 90, 68, 85, 72, 95, 78, 88,
                    ].map((h, i) => (
                      <div
                        key={i}
                        className="flex-1 rounded-sm bg-gradient-to-t from-primary/30 to-primary/60 hover:from-primary/50 hover:to-primary/80 transition-all duration-300 origin-bottom"
                        style={{ height: `${h}%` }}
                      />
                    ))}
                  </div>
                </div>

                <div className="rounded-xl bg-background/40 border border-border/30 p-4">
                  <div className="flex items-center justify-between mb-3">
                    <p className="text-xs font-medium text-foreground">
                      Top Video This Week
                    </p>
                    <span className="text-[10px] text-muted-foreground">
                      +45% vs avg
                    </span>
                  </div>
                  <div className="flex items-center gap-3">
                    <div className="h-12 w-20 rounded-lg bg-gradient-to-br from-primary/20 to-secondary/20 flex items-center justify-center flex-shrink-0">
                      <svg className="h-5 w-5 text-primary/40" fill="currentColor" viewBox="0 0 24 24">
                        <path d="M8 5v14l11-7z" />
                      </svg>
                    </div>
                    <div className="min-w-0">
                      <p className="text-sm font-medium text-foreground truncate">
                        How We Built Our Analytics Engine
                      </p>
                      <div className="flex items-center gap-3 mt-1">
                        <span className="text-[11px] text-muted-foreground">
                          124K views
                        </span>
                        <span className="text-[11px] text-emerald-400">
                          +2.4K in 24h
                        </span>
                      </div>
                    </div>
                  </div>
                </div>
              </div>
            </div>

            <div className="absolute -bottom-4 -right-4 h-20 w-20 rounded-full bg-gradient-brand/10 blur-2xl animate-float" />
            <div className="absolute -top-4 -left-4 h-16 w-16 rounded-full bg-secondary/10 blur-2xl animate-float-slow" />
          </div>
        </div>
      </div>
    </section>
  );
}

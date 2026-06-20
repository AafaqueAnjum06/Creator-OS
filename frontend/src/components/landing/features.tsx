"use client";

import { BarChart3, Video, TrendingUp, Lightbulb } from "lucide-react";

const FEATURES = [
  {
    icon: BarChart3,
    title: "Analytics Dashboard",
    description:
      "Track views, engagement, and growth trends in one place.",
    gradient: "from-primary/10 via-transparent to-transparent",
  },
  {
    icon: Video,
    title: "Video Intelligence",
    description:
      "Analyze your videos and discover what content performs best.",
    gradient: "from-secondary/10 via-transparent to-transparent",
  },
  {
    icon: TrendingUp,
    title: "Growth Tracking",
    description:
      "Understand momentum and identify opportunities.",
    gradient: "from-primary/10 via-transparent to-transparent",
  },
  {
    icon: Lightbulb,
    title: "Performance Insights",
    description:
      "Transform raw analytics into actionable insights.",
    gradient: "from-secondary/10 via-transparent to-transparent",
  },
];

export function FeaturesSection() {
  return (
    <section id="features" className="relative py-24">
      <div className="absolute inset-0 bg-gradient-to-b from-background via-primary/[0.02] to-background" />

      <div className="relative mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
        <div className="mx-auto max-w-2xl text-center">
          <h2 className="text-3xl font-bold tracking-tight text-foreground sm:text-4xl">
            Everything you need to understand your channel
          </h2>
          <p className="mt-4 text-lg text-muted-foreground">
            Powerful tools designed specifically for YouTube creators
            who want to grow.
          </p>
        </div>

        <div className="mt-16 grid gap-6 sm:grid-cols-2 lg:grid-cols-4">
          {FEATURES.map((feature) => {
            const Icon = feature.icon;
            return (
              <div
                key={feature.title}
                className="group relative overflow-hidden rounded-2xl border border-border/50 bg-gradient-to-b from-card/50 to-transparent p-6 transition-all duration-500 hover:border-primary/20 hover:shadow-lg hover:shadow-primary/5 hover:-translate-y-1"
              >
                <div
                  className={`absolute inset-0 bg-gradient-to-b ${feature.gradient} opacity-0 group-hover:opacity-100 transition-opacity duration-500`}
                />
                <div className="relative">
                  <div className="mb-4 flex h-10 w-10 items-center justify-center rounded-lg bg-gradient-brand/10 group-hover:bg-gradient-brand/20 transition-all duration-300">
                    <Icon className="h-5 w-5 text-primary" />
                  </div>
                  <h3 className="text-base font-semibold text-foreground mb-2">
                    {feature.title}
                  </h3>
                  <p className="text-sm leading-relaxed text-muted-foreground">
                    {feature.description}
                  </p>
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </section>
  );
}

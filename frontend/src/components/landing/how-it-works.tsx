"use client";

import { Plug, RefreshCw, TrendingUp } from "lucide-react";

const STEPS = [
  {
    icon: Plug,
    title: "Connect",
    description: "Securely connect your YouTube channel.",
    gradient: "from-primary/20 via-primary/5 to-transparent",
  },
  {
    icon: RefreshCw,
    title: "Sync",
    description: "Automatically analyze your content performance.",
    gradient: "from-secondary/20 via-secondary/5 to-transparent",
  },
  {
    icon: TrendingUp,
    title: "Grow",
    description: "Use insights to create better content.",
    gradient: "from-primary/20 via-secondary/5 to-transparent",
  },
];

export function HowItWorksSection() {
  return (
    <section id="analytics" className="relative py-24">
      <div className="absolute inset-0 bg-gradient-to-b from-background via-primary/[0.02] to-background" />

      <div className="relative mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
        <div className="mx-auto max-w-2xl text-center">
          <h2 className="text-3xl font-bold tracking-tight text-foreground sm:text-4xl">
            Three steps to understand your growth
          </h2>
          <p className="mt-4 text-lg text-muted-foreground">
            Getting started takes less than a minute.
          </p>
        </div>

        <div className="mt-16 relative">
          <div className="absolute left-1/2 top-0 bottom-0 w-px bg-gradient-to-b from-primary/30 via-secondary/20 to-transparent hidden lg:block" />

          <div className="grid gap-8 lg:grid-cols-3 lg:gap-12">
            {STEPS.map((step, i) => {
              const Icon = step.icon;
              return (
                <div key={step.title} className="relative flex flex-col items-center text-center">
                  <div className="relative mb-6">
                    <div className="h-16 w-16 rounded-2xl bg-gradient-to-br from-card to-card/50 border border-border/50 flex items-center justify-center relative z-10">
                      <Icon className="h-7 w-7 text-primary" />
                    </div>
                    <div className={`absolute inset-0 rounded-2xl bg-gradient-to-br ${step.gradient} blur-xl opacity-50`} />
                  </div>

                  <div className="lg:hidden flex items-center gap-2 mb-4">
                    <span className="text-xs font-medium text-muted-foreground bg-muted/30 px-2 py-0.5 rounded-full">
                      Step {i + 1}
                    </span>
                  </div>

                  <h3 className="text-xl font-semibold text-foreground mb-3">
                    {step.title}
                  </h3>
                  <p className="text-muted-foreground max-w-xs">
                    {step.description}
                  </p>
                </div>
              );
            })}
          </div>
        </div>
      </div>
    </section>
  );
}

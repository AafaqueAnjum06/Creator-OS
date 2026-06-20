"use client";

import { Search, BarChart3, TrendingUp } from "lucide-react";

const CARDS = [
  {
    icon: Search,
    title: "Understand",
    description:
      "See exactly what drives your channel performance.",
    gradient: "from-primary/20 via-primary/5 to-transparent",
  },
  {
    icon: BarChart3,
    title: "Optimize",
    description:
      "Find patterns behind your best performing videos.",
    gradient: "from-secondary/20 via-secondary/5 to-transparent",
  },
  {
    icon: TrendingUp,
    title: "Grow",
    description:
      "Make smarter decisions based on real data.",
    gradient: "from-primary/20 via-secondary/5 to-transparent",
  },
];

export function SocialProofSection() {
  return (
    <section className="relative py-24">
      <div className="absolute inset-0 bg-gradient-to-b from-background via-primary/[0.02] to-background" />

      <div className="relative mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
        <div className="mx-auto max-w-2xl text-center">
          <h2 className="text-3xl font-bold tracking-tight text-foreground sm:text-4xl">
            Built for creators who want more than vanity metrics
          </h2>
          <p className="mt-4 text-lg text-muted-foreground">
            Move beyond likes and comments. Understand what truly
            drives your channel growth.
          </p>
        </div>

        <div className="mt-16 grid gap-6 sm:grid-cols-3">
          {CARDS.map((card, i) => {
            const Icon = card.icon;
            return (
              <div
                key={card.title}
                className="group relative overflow-hidden rounded-2xl border border-border/50 bg-gradient-to-b from-card/50 to-transparent p-8 transition-all duration-500 hover:border-primary/20 hover:shadow-lg hover:shadow-primary/5"
              >
                <div
                  className={`absolute inset-0 bg-gradient-to-b ${card.gradient} opacity-0 group-hover:opacity-100 transition-opacity duration-500`}
                />
                <div className="relative">
                  <div className="mb-5 flex h-12 w-12 items-center justify-center rounded-xl bg-gradient-brand/10 group-hover:bg-gradient-brand/20 transition-all duration-300">
                    <Icon className="h-6 w-6 text-primary" />
                  </div>
                  <h3 className="text-xl font-semibold text-foreground mb-3">
                    {card.title}
                  </h3>
                  <p className="text-muted-foreground leading-relaxed">
                    {card.description}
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

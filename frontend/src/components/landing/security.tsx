"use client";

import { Shield, CheckCircle2 } from "lucide-react";

const ITEMS = [
  "Secure Google authentication",
  "Protected analytics access",
  "Private creator data",
  "No password storage",
];

export function SecuritySection() {
  return (
    <section id="about" className="relative py-24">
      <div className="absolute inset-0 bg-gradient-to-b from-background via-primary/[0.02] to-background" />

      <div className="relative mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
        <div className="grid gap-12 lg:grid-cols-2 lg:gap-16 items-center">
          <div>
            <div className="inline-flex items-center gap-2 rounded-full border border-primary/20 bg-primary/5 px-4 py-1.5 text-sm text-primary backdrop-blur-sm mb-6">
              <Shield className="h-3.5 w-3.5" />
              Privacy First
            </div>
            <h2 className="text-3xl font-bold tracking-tight text-foreground sm:text-4xl">
              Your data stays yours
            </h2>
            <p className="mt-4 text-lg text-muted-foreground max-w-lg">
              We built Creator Analytics with privacy at its core.
              Your YouTube data belongs to you, always.
            </p>
            <div className="mt-8 space-y-4">
              {ITEMS.map((item) => (
                <div key={item} className="flex items-center gap-3">
                  <div className="h-6 w-6 rounded-full bg-emerald-500/10 flex items-center justify-center flex-shrink-0">
                    <CheckCircle2 className="h-3.5 w-3.5 text-emerald-400" />
                  </div>
                  <span className="text-sm text-muted-foreground">{item}</span>
                </div>
              ))}
            </div>
          </div>

          <div className="relative">
            <div className="absolute -inset-4 bg-gradient-brand/5 rounded-3xl blur-3xl" />
            <div className="relative glass-card-strong rounded-2xl overflow-hidden p-8">
              <div className="space-y-4">
                {[
                  {
                    title: "OAuth 2.0",
                    desc: "Authenticated via Google OAuth. No password storage.",
                    status: "Active",
                  },
                  {
                    title: "Data Encryption",
                    desc: "All data encrypted in transit and at rest.",
                    status: "Secure",
                  },
                  {
                    title: "Access Control",
                    desc: "Only you can access your analytics data.",
                    status: "Private",
                  },
                  {
                    title: "No Tracking",
                    desc: "We don't sell or share your data with third parties.",
                    status: "Guaranteed",
                  },
                ].map((item) => (
                  <div
                    key={item.title}
                    className="flex items-center justify-between rounded-xl border border-border/30 bg-background/30 p-4"
                  >
                    <div>
                      <p className="text-sm font-medium text-foreground">
                        {item.title}
                      </p>
                      <p className="text-xs text-muted-foreground mt-0.5">
                        {item.desc}
                      </p>
                    </div>
                    <span className="text-[11px] font-medium text-emerald-400 bg-emerald-500/10 px-2 py-1 rounded-full whitespace-nowrap">
                      {item.status}
                    </span>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}

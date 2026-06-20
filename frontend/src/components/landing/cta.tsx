"use client";

import { ArrowRight } from "lucide-react";
import { Button } from "@/components/ui/button";
import { API_BASE } from "@/lib/constants";

export function CTASection() {
  const handleConnect = () => {
    window.location.href = `${API_BASE}/auth/login`;
  };

  return (
    <section className="relative py-24">
      <div className="absolute inset-0 bg-gradient-to-b from-background via-primary/[0.02] to-background" />

      <div className="relative mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
        <div className="relative overflow-hidden rounded-3xl border border-border/50 bg-gradient-to-br from-card/80 via-card/50 to-card/30 p-12 text-center sm:p-16 lg:p-20">
          <div className="absolute inset-0 bg-gradient-to-br from-primary/5 via-transparent to-secondary/5" />

          <div className="absolute top-0 left-1/2 -translate-x-1/2 h-px w-1/3 bg-gradient-to-r from-transparent via-primary/50 to-transparent" />

          <div className="relative max-w-2xl mx-auto">
            <h2 className="text-3xl font-bold tracking-tight text-foreground sm:text-4xl lg:text-5xl">
              Ready to understand your growth?
            </h2>
            <p className="mx-auto mt-6 max-w-xl text-lg text-muted-foreground">
              Connect your channel and start discovering what makes
              your content succeed.
            </p>
            <Button
              size="lg"
              className="mt-10 gap-2 px-8 h-12 bg-gradient-brand text-white border-0 hover:opacity-90 transition-all duration-300 hover:shadow-lg hover:shadow-primary/20"
              onClick={handleConnect}
            >
              Start Analyzing
              <ArrowRight className="h-4 w-4" />
            </Button>
          </div>
        </div>
      </div>
    </section>
  );
}

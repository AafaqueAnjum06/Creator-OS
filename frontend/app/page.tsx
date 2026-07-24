'use client';

import { ArrowRight, BarChart3, Brain, Lightbulb, Target, TrendingUp, Video, Play, CheckCircle, Loader2 } from 'lucide-react';
import { useEffect, useState } from 'react';

import { apiClient } from '@/lib/api/client';
import { AUTH_LOGIN_URL } from '@/lib/api/config';

const features = [
  {
    icon: Brain,
    title: 'AI-Powered Insights',
    description: 'Strategic recommendations backed by data, not guesses. Know exactly what to do next.',
  },
  {
    icon: BarChart3,
    title: 'Real-Time Analytics',
    description: 'Track your channel health, growth trajectory, and performance metrics in one place.',
  },
  {
    icon: Target,
    title: 'Smart Predictions',
    description: 'Forecast your growth, identify risks before they happen, and optimize your content strategy.',
  },
  {
    icon: Lightbulb,
    title: 'Content Ideas',
    description: 'AI-generated content ideas tailored to your audience and proven to perform.',
  },
  {
    icon: TrendingUp,
    title: 'Growth Intelligence',
    description: 'Understand exactly what drives your growth and double down on what works.',
  },
  {
    icon: Video,
    title: 'Deep Video Analysis',
    description: 'Every video analyzed for performance patterns, audience retention, and optimization opportunities.',
  },
];

const steps = [
  { number: '01', title: 'Connect YouTube', description: 'Securely link your channel in one click.' },
  { number: '02', title: 'AI Analyzes Everything', description: 'Your videos, analytics, audience — processed by advanced AI.' },
  { number: '03', title: 'Get Your Strategy', description: 'Clear recommendations, insights, and a personalized growth plan.' },
];

export default function LandingPage() {
  const [checkingAuth, setCheckingAuth] = useState(true);
  const [redirecting, setRedirecting] = useState(false);

  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        await apiClient.auth.me();
        if (!cancelled) {
          setRedirecting(true);
          window.location.href = '/onboarding';
        }
      } catch {
        if (!cancelled) {
          setCheckingAuth(false);
        }
      }
    })();
    return () => { cancelled = true; };
  }, []);

  if (redirecting || checkingAuth) {
    return (
      <div className="h-screen flex items-center justify-center bg-background">
        <div className="flex flex-col items-center gap-4">
          <Loader2 className="w-8 h-8 animate-spin text-muted-foreground" />
          <p className="text-sm text-muted-foreground">Loading Creator OS...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-background text-foreground">
      {/* Navigation */}
      <header className="fixed top-0 left-0 right-0 z-50 border-b border-border bg-background/80 backdrop-blur-md">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex items-center justify-between h-16">
            <div className="flex items-baseline gap-0">
              <span className="text-xl font-bold tracking-tight">Creator</span>
              <span className="text-xl font-bold tracking-tight text-sidebar-primary ml-1.5">OS</span>
            </div>
            <a
              href={AUTH_LOGIN_URL}
              className="inline-flex items-center gap-2 px-4 py-2 bg-sidebar-primary text-sidebar-primary-foreground rounded-lg text-sm font-medium hover:opacity-90 transition-all hover:shadow-lg hover:shadow-sidebar-primary/25"
            >
              Sign in with Google
            </a>
          </div>
        </div>
      </header>

      {/* Hero */}
      <section className="relative pt-32 pb-20 sm:pt-40 sm:pb-28 overflow-hidden">
        <div className="absolute inset-0 bg-gradient-to-b from-sidebar-primary/5 via-transparent to-transparent" />
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 relative">
          <div className="max-w-3xl mx-auto text-center">
            <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full border border-border bg-muted/50 text-xs font-medium text-muted-foreground mb-6">
              <Play className="w-3.5 h-3.5 text-red-500" />
              Private Beta — Limited Access
            </div>
            <h1 className="text-4xl sm:text-5xl lg:text-6xl font-bold tracking-tight mb-6">
              The AI operating system for{' '}
              <span className="text-sidebar-primary">content creators</span>
            </h1>
            <p className="text-lg sm:text-xl text-muted-foreground mb-8 max-w-2xl mx-auto">
              Stop guessing what works. Creator OS connects your YouTube channel, analyzes every video with AI, and gives you a clear growth strategy — so you can focus on making great content.
            </p>
            <div className="flex flex-col sm:flex-row items-center justify-center gap-4">
              <a
                href={AUTH_LOGIN_URL}
                className="inline-flex items-center gap-2 px-6 py-3 bg-sidebar-primary text-sidebar-primary-foreground rounded-lg text-base font-medium hover:opacity-90 transition-all hover:shadow-lg hover:shadow-sidebar-primary/25 w-full sm:w-auto justify-center"
              >
                Get Beta Access <ArrowRight className="w-4 h-4" />
              </a>
              <a
                href="#features"
                className="inline-flex items-center gap-2 px-6 py-3 rounded-lg text-base font-medium border border-border hover:bg-muted transition-colors w-full sm:w-auto justify-center"
              >
                See Features
              </a>
            </div>
          </div>
        </div>
      </section>

      {/* Social Proof / Stats */}
      <section className="py-16 border-y border-border">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="grid grid-cols-2 md:grid-cols-4 gap-8 text-center">
            {[
              { number: 'AI-Powered', label: 'Intelligence Engine' },
              { number: 'Real-time', label: 'Channel Analytics' },
              { number: 'Smart', label: 'Recommendations' },
              { number: 'Private Beta', label: 'Join the Waitlist' },
            ].map((stat) => (
              <div key={stat.label}>
                <div className="text-sm font-semibold text-sidebar-primary mb-1">{stat.number}</div>
                <div className="text-xs text-muted-foreground">{stat.label}</div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Features */}
      <section id="features" className="py-20">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="text-center mb-16">
            <h2 className="text-3xl sm:text-4xl font-bold mb-4">Everything you need to grow</h2>
            <p className="text-lg text-muted-foreground max-w-2xl mx-auto">
              One platform. Infinite possibilities. Creator OS brings together analytics, AI, and strategy in a single command center.
            </p>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-8">
            {features.map((feature) => {
              const Icon = feature.icon;
              return (
                <div
                  key={feature.title}
                  className="group relative p-6 rounded-xl border border-border bg-card hover:border-sidebar-primary/30 hover:shadow-md hover:shadow-sidebar-primary/5 transition-all"
                >
                  <div className="w-10 h-10 rounded-lg bg-sidebar-primary/10 flex items-center justify-center mb-4 group-hover:bg-sidebar-primary/20 transition-colors">
                    <Icon className="w-5 h-5 text-sidebar-primary" />
                  </div>
                  <h3 className="font-semibold mb-2">{feature.title}</h3>
                  <p className="text-sm text-muted-foreground">{feature.description}</p>
                </div>
              );
            })}
          </div>
        </div>
      </section>

      {/* How It Works */}
      <section className="py-20 bg-muted/30">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="text-center mb-16">
            <h2 className="text-3xl sm:text-4xl font-bold mb-4">Three steps to clarity</h2>
            <p className="text-lg text-muted-foreground max-w-2xl mx-auto">
              Get from zero to strategic insights in under 5 minutes.
            </p>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-8 max-w-4xl mx-auto">
            {steps.map((step, i) => (
              <div key={step.title} className="text-center">
                <div className="w-14 h-14 rounded-full bg-sidebar-primary/10 flex items-center justify-center mx-auto mb-4">
                  <span className="text-lg font-bold text-sidebar-primary">{step.number}</span>
                </div>
                <h3 className="font-semibold mb-2">{step.title}</h3>
                <p className="text-sm text-muted-foreground">{step.description}</p>
                {i < steps.length - 1 && (
                  <div className="hidden md:block absolute top-7 left-[60%] w-[40%] h-px border-t border-dashed border-border" />
                )}
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* CTA */}
      <section className="py-20">
        <div className="max-w-3xl mx-auto px-4 sm:px-6 lg:px-8 text-center">
          <div className="p-8 sm:p-12 rounded-2xl border border-border bg-gradient-to-br from-sidebar-primary/5 via-transparent to-transparent">
            <h2 className="text-3xl sm:text-4xl font-bold mb-4">Ready to transform your channel?</h2>
            <p className="text-lg text-muted-foreground mb-8">
              Join the private beta and get early access to the AI command center built for creators.
            </p>
            <div className="flex flex-col sm:flex-row items-center justify-center gap-4">
              <a
                href={AUTH_LOGIN_URL}
                className="inline-flex items-center gap-2 px-6 py-3 bg-sidebar-primary text-sidebar-primary-foreground rounded-lg text-base font-medium hover:opacity-90 transition-all hover:shadow-lg hover:shadow-sidebar-primary/25 w-full sm:w-auto justify-center"
              >
                Get Beta Access <ArrowRight className="w-4 h-4" />
              </a>
            </div>
            <div className="mt-6 flex items-center justify-center gap-2 text-xs text-muted-foreground">
              <CheckCircle className="w-3.5 h-3.5 text-green-500" />
              <span>Free during beta — no credit card required</span>
            </div>
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="border-t border-border py-8">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex flex-col sm:flex-row items-center justify-between gap-4">
            <div className="flex items-baseline gap-0">
              <span className="text-sm font-bold tracking-tight">Creator</span>
              <span className="text-sm font-bold tracking-tight text-sidebar-primary ml-1.5">OS</span>
            </div>
            <p className="text-xs text-muted-foreground">
              &copy; {new Date().getFullYear()} Creator OS. All rights reserved.
            </p>
          </div>
        </div>
      </footer>
    </div>
  );
}

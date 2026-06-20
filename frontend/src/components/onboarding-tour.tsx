"use client";

import { useState, useEffect } from "react";
import {
  Dialog,
  DialogContent,
  DialogTitle,
  DialogDescription,
  DialogFooter,
} from "@/components/ui/dialog";
import { Button } from "@/components/ui/button";
import { BarChart3, LayoutDashboard, RefreshCw, CheckCircle2 } from "lucide-react";

const ONBOARDING_KEY = "ca-onboarding-done";

const steps = [
  {
    title: "Welcome to Creator Analytics",
    description:
      "Track your YouTube channel performance in real time. Monitor views, likes, subscriber growth, and more — all in one place.",
    icon: BarChart3,
  },
  {
    title: "Navigate Your Dashboard",
    description:
      "Use the sidebar to switch between Dashboard, Analytics, Videos, Growth, Top Videos, and Settings. Each section gives you a different view of your data.",
    icon: LayoutDashboard,
  },
  {
    title: "Keep Data Fresh",
    description:
      "Click the Sync Now button in the top bar to pull the latest data from YouTube. Regular syncing ensures your metrics are always up to date.",
    icon: RefreshCw,
  },
  {
    title: "You're All Set",
    description:
      "Explore your dashboard to discover insights about your content. You can always restart this tour from Settings.",
    icon: CheckCircle2,
  },
];

export function OnboardingTour() {
  const [open, setOpen] = useState(false);
  const [step, setStep] = useState(0);

  useEffect(() => {
    const done = localStorage.getItem(ONBOARDING_KEY);
    if (!done) {
      const id = requestAnimationFrame(() => setOpen(true));
      return () => cancelAnimationFrame(id);
    }
  }, []);

  function handleNext() {
    if (step < steps.length - 1) {
      setStep((s) => s + 1);
    } else {
      localStorage.setItem(ONBOARDING_KEY, "true");
      setOpen(false);
    }
  }

  function handleSkip() {
    localStorage.setItem(ONBOARDING_KEY, "true");
    setOpen(false);
  }

  const current = steps[step];
  const Icon = current.icon;

  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogContent showCloseButton={false} className="sm:max-w-md">
        <div className="flex flex-col items-center py-4 text-center">
          <div className="mb-4 flex h-16 w-16 items-center justify-center rounded-2xl bg-primary/10">
            <Icon className="h-8 w-8 text-primary" />
          </div>
          <DialogTitle className="text-xl">{current.title}</DialogTitle>
          <DialogDescription className="mt-2 max-w-sm text-base leading-relaxed">
            {current.description}
          </DialogDescription>
        </div>

        <div className="flex justify-center gap-1.5">
          {steps.map((_, i) => (
            <div
              key={i}
              className={`h-1.5 w-6 rounded-full transition-colors ${
                i === step ? "bg-primary" : "bg-muted"
              }`}
            />
          ))}
        </div>

        <DialogFooter showCloseButton={false}>
          <Button variant="ghost" size="sm" onClick={handleSkip}>
            Skip
          </Button>
          <Button size="sm" onClick={handleNext}>
            {step < steps.length - 1 ? "Next" : "Get Started"}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}

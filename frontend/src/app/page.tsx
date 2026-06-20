"use client";

import { useAuth } from "@/hooks/use-auth";
import { useRouter } from "next/navigation";
import { useEffect } from "react";
import { Loader2 } from "lucide-react";
import { Navbar } from "@/components/landing/navbar";
import { HeroSection } from "@/components/landing/hero";
import { SocialProofSection } from "@/components/landing/social-proof";
import { FeaturesSection } from "@/components/landing/features";
import { HowItWorksSection } from "@/components/landing/how-it-works";
import { ShowcaseSection } from "@/components/landing/showcase";
import { SecuritySection } from "@/components/landing/security";
import { CTASection } from "@/components/landing/cta";
import { FooterSection } from "@/components/landing/footer";
import { SectionWrapper } from "@/components/landing/section-wrapper";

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
      <div className="flex min-h-screen items-center justify-center bg-background">
        <Loader2 className="h-6 w-6 animate-spin text-muted-foreground" />
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-background">
      <Navbar />

      <SectionWrapper delay={0}>
        <HeroSection />
      </SectionWrapper>

      <SectionWrapper delay={100}>
        <SocialProofSection />
      </SectionWrapper>

      <SectionWrapper delay={100}>
        <FeaturesSection />
      </SectionWrapper>

      <SectionWrapper delay={100}>
        <HowItWorksSection />
      </SectionWrapper>

      <SectionWrapper delay={100}>
        <ShowcaseSection />
      </SectionWrapper>

      <SectionWrapper delay={100}>
        <SecuritySection />
      </SectionWrapper>

      <SectionWrapper delay={100}>
        <CTASection />
      </SectionWrapper>

      <FooterSection />
    </div>
  );
}

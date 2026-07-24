'use client';

import { ArrowRight, Loader2, CheckCircle, Play, VideoIcon, AlertCircle } from 'lucide-react';
import { useRouter } from 'next/navigation';
import { useState, useEffect, useCallback, useMemo } from 'react';

import { Button } from '@/components/ui/button';
import { captureEvent } from '@/lib/analytics';
import { apiClient } from '@/lib/api/client';
import { useJobStatus, useMyChannels } from '@/lib/hooks/useCreatorData';
import { useAppStore } from '@/lib/store/useAppStore';

type OnboardingStep = 'welcome' | 'youtube' | 'syncing' | 'analyzing' | 'complete' | 'error';

export default function OnboardingPage() {
  const router = useRouter();
  const [step, setStep] = useState<OnboardingStep>('welcome');
  const [isConnecting, setIsConnecting] = useState(false);
  const [syncJobId, setSyncJobId] = useState<number | null>(null);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  const { data: jobStatus } = useJobStatus(syncJobId ?? 0, syncJobId !== null);
  const { data: channels, isLoading: channelsLoading } = useMyChannels();
  const { completeOnboarding } = useAppStore();

  const displayStep = useMemo<OnboardingStep>(() => {
    if (step === 'syncing' && jobStatus) {
      if (jobStatus.status === 'completed') { return 'analyzing'; }
      if (jobStatus.status === 'failed') { return 'error'; }
    }
    return step;
  }, [step, jobStatus]);

  const displayError = useMemo(() => {
    if (step === 'syncing' && jobStatus?.status === 'failed') {
      return jobStatus.error ?? 'Sync failed';
    }
    return errorMessage;
  }, [step, jobStatus, errorMessage]);

  const handleYouTubeConnect = useCallback(async () => {
    setIsConnecting(true);
    setErrorMessage(null);

    try {
      const connectResult = await apiClient.youtube.connect();
      captureEvent('channel_connected', { channel_id: connectResult.data.id, channel_title: connectResult.data.title });
      setIsConnecting(false);
      setStep('syncing');

      const syncResult = await apiClient.youtube.syncFull();
      captureEvent('sync_started', { job_id: syncResult.data.job_id });
      setSyncJobId(syncResult.data.job_id);
    } catch (err) {
      setIsConnecting(false);
      setErrorMessage(err instanceof Error ? err.message : 'Connection failed');
      setStep('error');
    }
  }, []);

  useEffect(() => {
    if (displayStep !== 'analyzing') {return;}
    const timer = setTimeout(() => {
      captureEvent('sync_completed');
      setStep('complete');
    }, 2000);
    return () => clearTimeout(timer);
  }, [displayStep]);

  useEffect(() => {
    if (displayStep === 'error') {
      captureEvent('sync_failed', { error: displayError });
    }
  }, [displayStep, displayError]);

  const handleComplete = () => {
    completeOnboarding();
    captureEvent('onboarding_completed', { skipped: false });
    router.push('/dashboard');
  };

  useEffect(() => {
    if (!channelsLoading && channels && channels.length > 0 && step === 'welcome') {
      completeOnboarding();
      captureEvent('onboarding_completed', { skipped: true });
      router.push('/dashboard');
    }
  }, [channels, channelsLoading, step, completeOnboarding, router]);

  useEffect(() => {
    if (displayStep !== 'welcome') {
      captureEvent('onboarding_started');
    }
  }, [displayStep]);

  useEffect(() => {
    if (step !== 'welcome') {
      captureEvent('onboarding_step_reached', { step: displayStep });
    }
  }, [step, displayStep]);

  const syncProgress = jobStatus?.progress ?? 0;

  return (
    <div className="min-h-screen bg-gradient-to-br from-background to-muted flex items-center justify-center p-4">
      <div className="w-full max-w-md space-y-8">
        {/* Logo/Header */}
        <div className="text-center space-y-2">
          <div className="inline-flex items-center justify-center w-12 h-12 rounded-lg bg-primary text-primary-foreground">
            <span className="text-xl font-bold">OS</span>
          </div>
          <h1 className="text-3xl font-bold">Creator OS</h1>
          <p className="text-muted-foreground">AI-powered command center for content creators</p>
        </div>

        {/* Progress Indicator */}
        {displayStep !== 'error' && (
          <div className="flex items-center justify-between">
            {['welcome', 'youtube', 'syncing', 'analyzing', 'complete'].map((s) => {
              const stepOrder = ['welcome', 'youtube', 'syncing', 'analyzing', 'complete'];
              const currentIdx = stepOrder.indexOf(displayStep);
              const sIdx = stepOrder.indexOf(s);
              const isActive = currentIdx >= sIdx;

              return (
                <div key={s} className="flex items-center">
                  <div
                    className={`w-8 h-8 rounded-full flex items-center justify-center text-sm font-semibold transition-colors ${
                      isActive ? 'bg-primary text-primary-foreground' : 'bg-muted text-muted-foreground'
                    }`}
                  >
                    {sIdx + 1}
                  </div>
                  {sIdx < stepOrder.length - 1 && (
                    <div
                      className={`flex-1 h-1 mx-2 transition-colors ${
                        currentIdx > sIdx ? 'bg-primary' : 'bg-muted'
                      }`}
                    />
                  )}
                </div>
              );
            })}
          </div>
        )}

        {/* Welcome Step */}
        {displayStep === 'welcome' && (
          <div data-testid="onboarding-step" data-step="welcome" className="space-y-6 text-center">
            <div className="space-y-3">
              <h2 className="text-2xl font-bold">Welcome to Creator OS</h2>
              <p className="text-muted-foreground">
                Let&apos;s set up your AI-powered creator command center. Connect your YouTube
                channel to get started.
              </p>
            </div>

            <div className="bg-card border border-border rounded-lg p-6 space-y-3 text-left">
              <h3 className="font-semibold">What you&apos;ll get:</h3>
              <ul className="space-y-2 text-sm">
                {[
                  'Real-time health score for your channel',
                  'AI-powered strategic insights',
                  'Content performance analytics',
                  'Smart content ideas',
                  'Growth tracking & trends',
                ].map((feature, i) => (
                  <li key={i} className="flex items-start gap-2">
                    <CheckCircle className="w-4 h-4 text-green-500 flex-shrink-0 mt-0.5" />
                    <span>{feature}</span>
                  </li>
                ))}
              </ul>
            </div>

            <Button onClick={() => setStep('youtube')} className="w-full gap-2">
              Continue <ArrowRight className="w-4 h-4" />
            </Button>
          </div>
        )}

        {/* YouTube Connect Step */}
        {displayStep === 'youtube' && (
          <div data-testid="onboarding-step" data-step="youtube" className="space-y-6 text-center">
            <div className="space-y-3">
              <h2 className="text-2xl font-bold">Connect Your YouTube Channel</h2>
              <p className="text-muted-foreground">
                Securely authorize Creator OS to access your channel data.
              </p>
            </div>

            <div className="bg-red-50 border border-red-200 rounded-lg p-6">
              <VideoIcon className="w-16 h-16 text-red-500 mx-auto mb-3" />
              <p className="text-sm text-muted-foreground mb-4">
                Click below to link your YouTube channel.
              </p>
            </div>

            <div className="space-y-3">
              <Button
                onClick={handleYouTubeConnect}
                disabled={isConnecting}
                className="w-full gap-2"
              >
                {isConnecting ? (
                  <>
                    <Loader2 className="w-4 h-4 animate-spin" />
                    Connecting...
                  </>
                ) : (
                  <>
                    <Play className="w-4 h-4" />
                    Connect YouTube
                  </>
                )}
              </Button>
              <Button
                variant="outline"
                onClick={() => setStep('welcome')}
                disabled={isConnecting}
                className="w-full"
              >
                Back
              </Button>
            </div>
          </div>
        )}

        {/* Syncing Step */}
        {displayStep === 'syncing' && (
          <div data-testid="onboarding-step" data-step="syncing" className="space-y-6 text-center">
            <div className="space-y-3">
              <h2 className="text-2xl font-bold">Syncing Your Channel</h2>
              <p className="text-muted-foreground">
                Fetching your videos and analytics...
              </p>
            </div>

            <div className="flex justify-center py-8">
              <Loader2 className="w-16 h-16 text-primary animate-spin" />
            </div>

            <div className="w-full bg-muted rounded-full h-2.5">
              <div
                className="bg-primary h-2.5 rounded-full transition-all duration-500"
                style={{ width: `${Math.max(5, syncProgress)}%` }}
              />
            </div>

            <p className="text-sm text-muted-foreground">{Math.round(syncProgress)}% complete</p>
          </div>
        )}

        {/* Analyzing Step */}
        {displayStep === 'analyzing' && (
          <div data-testid="onboarding-step" data-step="analyzing" className="space-y-6 text-center">
            <div className="space-y-3">
              <h2 className="text-2xl font-bold">Analyzing Your Channel</h2>
              <p className="text-muted-foreground">
                Generating AI insights and recommendations...
              </p>
            </div>

            <div className="flex justify-center py-8">
              <Loader2 className="w-16 h-16 text-primary animate-spin" />
            </div>

            <div className="space-y-2 text-sm text-muted-foreground">
              <p>✓ Channel statistics fetched</p>
              <p>✓ Video performance analyzed</p>
              <p>• Generating AI insights</p>
            </div>
          </div>
        )}

        {/* Complete Step */}
        {displayStep === 'complete' && (
          <div data-testid="onboarding-step" data-step="complete" className="space-y-6 text-center">
            <div className="space-y-3">
              <div className="flex justify-center">
                <CheckCircle className="w-16 h-16 text-green-500" />
              </div>
              <h2 className="text-2xl font-bold">You&apos;re All Set!</h2>
              <p className="text-muted-foreground">
                Your Creator OS is ready. Let&apos;s explore your insights.
              </p>
            </div>

            <div className="bg-green-50 border border-green-200 rounded-lg p-4">
              <p className="text-sm font-medium text-green-900">
                ✓ YouTube channel connected
              </p>
              <p className="text-sm text-green-800 mt-1">
                Initial analysis complete
              </p>
            </div>

            <Button onClick={handleComplete} className="w-full gap-2">
              Go to Dashboard <ArrowRight className="w-4 h-4" />
            </Button>
          </div>
        )}

        {/* Error Step */}
        {displayStep === 'error' && (
          <div data-testid="onboarding-step" data-step="error" className="space-y-6 text-center">
            <div className="space-y-3">
              <div className="flex justify-center">
                <AlertCircle className="w-16 h-16 text-red-500" />
              </div>
              <h2 className="text-2xl font-bold">Something Went Wrong</h2>
              <p className="text-muted-foreground">
                {displayError || 'An unexpected error occurred. Please try again.'}
              </p>
            </div>

            <div className="space-y-3">
              <Button onClick={() => { setStep('youtube'); setErrorMessage(null); }} className="w-full gap-2">
                Try Again
              </Button>
              <Button variant="outline" onClick={() => router.push('/dashboard')} className="w-full">
                Skip to Dashboard
              </Button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

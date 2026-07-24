'use client';

import { useQueryClient } from '@tanstack/react-query';
import { Loader2, Brain, WifiOff } from 'lucide-react';
import { usePathname, useRouter } from 'next/navigation';
import { useCallback, useEffect, useRef, useState } from 'react';

import { FeedbackButton } from '@/components/feedback/FeedbackButton';
import ChannelSwitcher from '@/components/layout/ChannelSwitcher';
import Sidebar from '@/components/layout/Sidebar';
import { apiClient } from '@/lib/api/client';
import { AUTH_LOGIN_URL } from '@/lib/api/config';
import { useAppStore } from '@/lib/store/useAppStore';
import { useToastStore } from '@/lib/store/useToastStore';


export default function AppLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  const queryClient = useQueryClient();
  const router = useRouter();
  const [checkingAuth, setCheckingAuth] = useState(true);
  const [backendUnavailable, setBackendUnavailable] = useState(false);
  const pathname = usePathname();
const { isAuthenticated, setAuthenticated, setUser, user, currentChannelId, hasCompletedOnboarding } = useAppStore();
  const addToast = useToastStore((s) => s.addToast);
  const hasShownOfflineToast = useRef(false);
  const prevChannelId = useRef<number | null>(currentChannelId);
  const authCheckAttempted = useRef(false);

  useEffect(() => {
    if (currentChannelId !== prevChannelId.current && prevChannelId.current !== null) {
      queryClient.invalidateQueries({ queryKey: ['dashboard'] });
      queryClient.invalidateQueries({ queryKey: ['creator-brain'] });
      queryClient.invalidateQueries({ queryKey: ['creator-scores'] });
    }
    prevChannelId.current = currentChannelId;
  }, [currentChannelId, queryClient]);

  const redirectToLogin = useCallback(() => {
    window.location.href = AUTH_LOGIN_URL;
  }, []);

  useEffect(() => {
    if (authCheckAttempted.current) {return;}
    authCheckAttempted.current = true;

    let cancelled = false;

    if (isAuthenticated && user) {
      setCheckingAuth(false); // eslint-disable-line react-hooks/set-state-in-effect
      return;
    }

    (async () => {
      try {
        const res = await apiClient.auth.me();
        if (!cancelled) {
          setUser(res.data);
          setAuthenticated(true);
          setBackendUnavailable(false);
        }
      } catch (err) {
        if (cancelled) {return;}
        const error = err as { status?: number };
        if (error.status === 401) {
          setAuthenticated(false);
          redirectToLogin();
          return;
        }

        setBackendUnavailable(true);
        if (!hasShownOfflineToast.current) {
          addToast({
            type: 'warning',
            title: 'Backend temporarily unavailable',
            message: 'Some features may be limited. Retrying automatically...',
          });
          hasShownOfflineToast.current = true;
        }
        setTimeout(() => {
          authCheckAttempted.current = false;
          window.location.reload();
        }, 10000);
      } finally {
        if (!cancelled) {
          setCheckingAuth(false);
        }
      }
    })();

    return () => { cancelled = true; };
  }, [isAuthenticated, user, setUser, setAuthenticated, addToast, redirectToLogin, setCheckingAuth, setBackendUnavailable]);

  if (checkingAuth) {
    return (
      <div className="h-screen flex items-center justify-center bg-background">
        <div className="flex flex-col items-center gap-4">
          <div className="relative">
            <Loader2 className="w-8 h-8 animate-spin text-muted-foreground" />
            <div className="absolute inset-0 flex items-center justify-center">
              <Brain className="w-3.5 h-3.5 text-muted-foreground/40" />
            </div>
          </div>
          <p className="text-sm text-muted-foreground">Loading Creator OS...</p>
        </div>
      </div>
    );
  }

  if (!isAuthenticated) {
    return null;
  }

  if (!hasCompletedOnboarding && pathname !== '/onboarding') {
    router.push('/onboarding');
    return null;
  }

  return (
    <div className="flex h-dvh bg-background overflow-hidden">
      {backendUnavailable && (
        <div className="fixed top-0 left-0 right-0 z-50 bg-amber-500/10 border-b border-amber-500/20 backdrop-blur-sm">
          <div className="flex items-center justify-center gap-2 px-4 py-2 text-sm text-amber-600 dark:text-amber-400">
            <WifiOff className="w-4 h-4" />
            <span>Backend is unavailable — some features may be limited. Retrying connection...</span>
          </div>
        </div>
      )}
      <Sidebar />
      <div className="flex-1 flex flex-col min-w-0 overflow-hidden">
        <header className="flex items-center justify-between px-4 md:px-6 py-2 border-b border-border bg-background/95 backdrop-blur supports-[backdrop-filter]:bg-background/60">
          <ChannelSwitcher />
        </header>
        <main className="flex-1 overflow-y-auto p-4 md:p-6" role="region">
          {children}
        </main>
      </div>
      <FeedbackButton />
    </div>
  );
}

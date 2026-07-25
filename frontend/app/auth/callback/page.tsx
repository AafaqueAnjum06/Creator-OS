'use client';

import { Loader2 } from 'lucide-react';
import { useRouter } from 'next/navigation';
import { useEffect, useState } from 'react';

import { captureEvent, identifyUser } from '@/lib/analytics';
import { apiClient } from '@/lib/api/client';
import { API_BASE_URL, AUTH_LOGIN_URL } from '@/lib/api/config';
import { setAccessToken } from '@/lib/api/token';
import { useAppStore } from '@/lib/store/useAppStore';


export default function AuthCallbackPage() {
  const router = useRouter();
  const { setUser, setAuthenticated } = useAppStore();
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    async function handleCallback() {
      try {
        let token: string | null = null;
        const params = new URLSearchParams(window.location.search);
        token = params.get('access_token');
        if (token) {
          window.history.replaceState({}, '', window.location.pathname);
        }

        if (token) {
          setAccessToken(token);
        }

        console.log('[auth] Token present:', !!token);
        console.log('[auth] API_BASE_URL:', API_BASE_URL);
        let res;
        if (token) {
          const url = `${API_BASE_URL}/auth/me`;
          console.log('[auth] Fetching:', url);
          const response = await fetch(url, {
            credentials: 'include',
            headers: { Authorization: `Bearer ${token}` },
          });
          console.log('[auth] Response status:', response.status);
          if (!response.ok) {
            const text = await response.text();
            console.log('[auth] Error body:', text);
            throw new Error('Authentication failed');
          }
          res = await response.json();
          console.log('[auth] User data:', res);
        } else {
          res = await apiClient.auth.me();
        }

        setUser(res.data);
        setAuthenticated(true);
        identifyUser(res.data.id, { email: res.data.email, name: res.data.name });
        captureEvent('signin_completed', { user_id: res.data.id });
        router.replace('/onboarding');
      } catch (err) {
        setError(err instanceof Error ? err.message : 'Authentication failed');
        setTimeout(() => {
          router.replace('/');
        }, 3000);
      }
    }
    handleCallback();
  }, [router, setUser, setAuthenticated]);

  if (error) {
    return (
      <div data-testid="error-card" className="min-h-screen flex items-center justify-center bg-background">
        <div className="text-center space-y-4">
          <div className="text-destructive text-lg font-semibold">Authentication failed</div>
          <p className="text-muted-foreground text-sm">{error}</p>
          <p className="text-muted-foreground text-xs">Redirecting...</p>
          <button
            onClick={() => {
              setError(null);
              window.location.href = AUTH_LOGIN_URL;
            }}
            className="px-4 py-2 bg-sidebar-primary text-sidebar-primary-foreground rounded-md text-sm font-medium hover:opacity-90 transition-opacity"
          >
            Try again
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen flex items-center justify-center bg-background">
      <div data-testid="loading" className="text-center space-y-4">
        <Loader2 className="w-8 h-8 animate-spin text-primary mx-auto" />
        <p className="text-muted-foreground">Completing sign in...</p>
      </div>
    </div>
  );
}

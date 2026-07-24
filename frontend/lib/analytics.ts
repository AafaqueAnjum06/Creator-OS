import posthog from 'posthog-js';

const POSTHOG_KEY = process.env.NEXT_PUBLIC_POSTHOG_KEY;
const POSTHOG_HOST = process.env.NEXT_PUBLIC_POSTHOG_HOST || 'https://app.posthog.com';

export type EventName =
  | 'page_viewed'
  | 'signup_completed'
  | 'signin_completed'
  | 'onboarding_started'
  | 'onboarding_step_reached'
  | 'onboarding_completed'
  | 'channel_connected'
  | 'sync_started'
  | 'sync_completed'
  | 'sync_failed'
  | 'dashboard_viewed'
  | 'insight_viewed'
  | 'recommendation_viewed'
  | 'recommendation_feedback'
  | 'creator_brain_viewed'
  | 'videos_viewed'
  | 'growth_viewed'
  | 'ideas_viewed'
  | 'experiments_viewed'
  | 'settings_viewed'
  | 'ai_assistant_opened'
  | 'ai_assistant_message_sent'
  | 'subscription_started'
  | 'subscription_cancelled'
  | 'pricing_viewed'
  | 'error_encountered'
  | 'feedback_submitted'
  | 'video_detail_viewed';

export function initAnalytics(): void {
  if (typeof window === 'undefined') {return;}
  if (!POSTHOG_KEY) {return;}

  posthog.init(POSTHOG_KEY, {
    api_host: POSTHOG_HOST,
    capture_pageview: false,
    persistence: 'localStorage',
    loaded: (ph) => {
      if (process.env.NODE_ENV !== 'production') {
        ph.opt_out_capturing();
      }
    },
  });
}

export function identifyUser(userId: number, traits?: Record<string, unknown>): void {
  if (!POSTHOG_KEY) {return;}
  posthog.identify(String(userId), traits);
}

export function captureEvent(event: EventName, properties?: Record<string, unknown>): void {
  if (!POSTHOG_KEY) {return;}
  posthog.capture(event, properties);
}

export function capturePageView(): void {
  if (!POSTHOG_KEY) {return;}
  posthog.capture('page_viewed', {
    path: window.location.pathname,
    title: document.title,
  });
}

export function resetAnalytics(): void {
  if (!POSTHOG_KEY) {return;}
  posthog.reset();
}

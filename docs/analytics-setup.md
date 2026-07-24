# PostHog Analytics Setup

## Step 1 — Create PostHog Project

1. Go to https://app.posthog.com/signup
2. Create free account (1M events/month free tier)
3. Create a new project: "Creator OS"
4. Copy the Project API Key (phc_xxx)

## Step 2 — Configure Environment

Add to `.env.production`:
```
NEXT_PUBLIC_POSTHOG_KEY=phc_your_project_key
NEXT_PUBLIC_POSTHOG_HOST=https://app.posthog.com
```

## Step 3 — Verify Events

After deployment, verify events appear in PostHog:

1. Go to PostHog → "Live Events"
2. Complete the onboarding flow as a test user
3. Verify these events appear:

| Event | Trigger | Expected |
|-------|---------|----------|
| `page_viewed` | Any navigation | ✓ |
| `signin_completed` | OAuth callback | ✓ |
| `onboarding_started` | Click "Continue" on welcome step | ✓ |
| `onboarding_step_reached` | Step change during onboarding | ✓ |
| `channel_connected` | YouTube channel connected | ✓ |
| `sync_started` | Background sync dispatched | ✓ |
| `sync_completed` | Sync job finished | ✓ |
| `dashboard_viewed` | Dashboard page loaded | ✓ |
| `creator_brain_viewed` | Creator Brain page loaded | ✓ |
| `insight_viewed` | Insights section rendered | ✓ |
| `recommendation_viewed` | Recommendations section rendered | ✓ |
| `recommendation_feedback` | Feedback button clicked | ✓ |
| `onboarding_completed` | Click "Go to Dashboard" | ✓ |

## Step 4 — Create Funnel

In PostHog → Funnels:

**Activation Funnel:**
1. `signin_completed`
2. `channel_connected`
3. `sync_completed`
4. `dashboard_viewed`

**Retention:**
- Track users who return within 7 days of first `dashboard_viewed`

## Step 5 — Create Dashboard

In PostHog → Dashboards → New Dashboard:

**Widgets to add:**
- Active Users (DAU/WAU/MAU)
- Activation Funnel (steps above)
- Onboarding Completion Rate
- Page View Trends
- Top Pages
- Weekly Retention
- Recommendation Feedback (helpful vs not)

## Step 6 — User Identification

PostHog automatically identifies users via `identifyUser()` called in:
- Providers (on user state change)
- Auth callback (after successful login)

User properties captured:
- `email`
- `name`

## Event Taxonomy

| Event | Properties | Business Question |
|-------|-----------|-------------------|
| `page_viewed` | path, title | What pages do users visit? |
| `signin_completed` | user_id | Are users able to sign in? |
| `onboarding_started` | — | Do users start onboarding? |
| `onboarding_step_reached` | step | Where do users drop off? |
| `channel_connected` | channel_id, channel_title | Do users connect channels? |
| `sync_started` | job_id, source | Is sync initiated? |
| `sync_completed` | — | Does sync complete? |
| `sync_failed` | error | Are there sync failures? |
| `dashboard_viewed` | — | Do users reach the dashboard? |
| `creator_brain_viewed` | — | Do users explore insights? |
| `insight_viewed` | count | Are insights being consumed? |
| `recommendation_viewed` | count | Are recommendations consumed? |
| `recommendation_feedback` | recommendation_id, feedback_type | Is feedback helpful? |
| `feedback_submitted` | feedback_type, content | What feedback do users give? |
| `settings_viewed` | — | Do users check settings? |
| `onboarding_completed` | skipped | Do users complete onboarding? |
| `videos_viewed` / `growth_viewed` / `ideas_viewed` / `experiments_viewed` | — | Do users explore other pages? |

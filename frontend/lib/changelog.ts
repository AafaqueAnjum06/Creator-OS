export interface ChangelogEntry {
  version: string;
  date: string;
  title: string;
  items: string[];
}

export const changelog: ChangelogEntry[] = [
  {
    version: 'v2.0',
    date: 'Jul 2026',
    title: 'Smarter Dashboard & AI Everywhere',
    items: [
      'Restructured dashboard into Channel Pulse, What To Do, and Deep Dive sections',
      'Added AI-powered growth narrative summarizing period-over-period changes',
      'Multi-channel switching directly from the sidebar',
      'Idea re-ranking — used and saved ideas float to the top',
      '"I used this" tracking on ideas with undo support',
      'Creator Brain insight timestamps in the sidebar',
      'Deep Dive filter chips to focus on Predictions, Opportunity, Experiments, or Upload',
      'Goal setting for weekly subscribers, views, and monthly uploads',
      'Notification preferences for digest, insights, milestones, and content decay',
    ],
  },
  {
    version: 'v1.5',
    date: 'Jun 2026',
    title: 'Video Analytics & AI Insights',
    items: [
      'New video detail page with AI performance breakdown',
      'Engagement rate, views-per-day, and progress bars on videos',
      'Insight read/unread tracking with sidebar badge',
      'Pagination on Videos page (20 per page with Previous/Next)',
      'Insight categorization chips (All, Audience, Content, Growth, Risk)',
      'Persisted saved ideas across sessions',
    ],
  },
  {
    version: 'v1.0',
    date: 'May 2026',
    title: 'Launch',
    items: [
      'YouTube channel connection and management',
      'Executive Dashboard with health score and momentum',
      'Creator Intelligence with AI insights and recommendations',
      'Growth analytics with forecasts and scenario simulator',
      'AI Assistant with channel-aware Q&A',
      'Dark mode and theme support',
    ],
  },
];

export const CURRENT_VERSION = changelog[0].version;

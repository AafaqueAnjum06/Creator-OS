import { create } from 'zustand';
import { persist } from 'zustand/middleware';

import { apiClient } from '@/lib/api/client';
import { AUTH_LOGIN_URL } from '@/lib/api/config';
import { setAccessToken } from '@/lib/api/token';

interface User {
  id: number;
  email: string;
  name: string;
  picture: string | null;
}

interface AppState {
  user: User | null;
  isAuthenticated: boolean;
  isLoading: boolean;
  error: string | null;
  accessToken: string | null;

  sidebarOpen: boolean;
  mobileSidebarOpen: boolean;
  chatOpen: boolean;
  currentPage: string;

  hasCompletedOnboarding: boolean;
  onboardingStep: 'youtube' | 'analysis' | 'complete' | null;

  currentChannelId: number | null;
  theme: 'system' | 'light' | 'dark';
  growthPeriod: number;
  lastDashboardVisit: number | null;
  lastInsightCount: number;
  readInsightIds: number[];
  savedIdeaIds: number[];
  usedIdeaIds: number[];
  videosPage: number;

  weeklySubscriberGoal: number | null;
  weeklyViewsGoal: number | null;
  monthlyUploadGoal: number | null;
  weeklyDigestEnabled: boolean;
  notifyInsightsReady: boolean;
  notifyMilestoneReached: boolean;
  notifyContentDecay: boolean;
  seenChangelogVersion: string | null;

  setUser: (user: User | null) => void;
  setAuthenticated: (isAuth: boolean) => void;
  setLoading: (isLoading: boolean) => void;
  setError: (error: string | null) => void;
  setAccessToken: (token: string | null) => void;

  setSidebarOpen: (open: boolean) => void;
  setMobileSidebarOpen: (open: boolean) => void;
  setChatOpen: (open: boolean) => void;
  setCurrentPage: (page: string) => void;

  setOnboardingStep: (step: 'youtube' | 'analysis' | 'complete' | null) => void;
  completeOnboarding: () => void;
  setCurrentChannelId: (channelId: number | null) => void;
  setTheme: (theme: 'system' | 'light' | 'dark') => void;
  setGrowthPeriod: (period: number) => void;
  setLastDashboardVisit: () => void;
  setLastInsightCount: (count: number) => void;
  markInsightRead: (id: number) => void;
  toggleSavedIdea: (id: number) => void;
  toggleUsedIdea: (id: number) => void;
  setVideosPage: (page: number) => void;

  setWeeklySubscriberGoal: (goal: number | null) => void;
  setWeeklyViewsGoal: (goal: number | null) => void;
  setMonthlyUploadGoal: (goal: number | null) => void;
  setWeeklyDigestEnabled: (enabled: boolean) => void;
  setNotifyInsightsReady: (enabled: boolean) => void;
  setNotifyMilestoneReached: (enabled: boolean) => void;
  setNotifyContentDecay: (enabled: boolean) => void;
  setSeenChangelogVersion: (version: string) => void;

  logout: () => void;
}

export const useAppStore = create<AppState>()(
  persist(
    (set) => ({
      user: null,
      isAuthenticated: false,
      isLoading: false,
      error: null,
      accessToken: null,

      sidebarOpen: true,
      mobileSidebarOpen: false,
      chatOpen: false,
      currentPage: 'dashboard',

      hasCompletedOnboarding: false,
      onboardingStep: null,

      currentChannelId: null,
      theme: 'system',
      growthPeriod: 7,
      lastDashboardVisit: null,
      lastInsightCount: 0,
      readInsightIds: [],
      savedIdeaIds: [],
      usedIdeaIds: [],
      videosPage: 1,

      weeklySubscriberGoal: null,
      weeklyViewsGoal: null,
      monthlyUploadGoal: null,
      weeklyDigestEnabled: true,
      notifyInsightsReady: true,
      notifyMilestoneReached: true,
      notifyContentDecay: true,
      seenChangelogVersion: null,

      setUser: (user) => set({ user }),
      setAuthenticated: (isAuth) => set({ isAuthenticated: isAuth }),
      setLoading: (isLoading) => set({ isLoading }),
      setError: (error) => set({ error }),
      setAccessToken: (token) => set({ accessToken: token }),

      setSidebarOpen: (open) => set({ sidebarOpen: open }),
      setMobileSidebarOpen: (open) => set({ mobileSidebarOpen: open }),
      setChatOpen: (open) => set({ chatOpen: open }),
      setCurrentPage: (page) => set({ currentPage: page }),

      setOnboardingStep: (step) => set({ onboardingStep: step }),
      completeOnboarding: () =>
        set({ hasCompletedOnboarding: true, onboardingStep: null }),
      setCurrentChannelId: (channelId) => set({ currentChannelId: channelId }),
      setTheme: (theme) => set({ theme }),
      setGrowthPeriod: (period) => set({ growthPeriod: period }),
      setLastDashboardVisit: () => set({ lastDashboardVisit: Date.now() }),
      setLastInsightCount: (count) => set({ lastInsightCount: count }),
      markInsightRead: (id) => set((state) => ({
        readInsightIds: state.readInsightIds.includes(id) ? state.readInsightIds : [...state.readInsightIds, id],
      })),
      toggleSavedIdea: (id) => set((state) => ({
        savedIdeaIds: state.savedIdeaIds.includes(id)
          ? state.savedIdeaIds.filter((i) => i !== id)
          : [...state.savedIdeaIds, id],
      })),
      toggleUsedIdea: (id) => set((state) => ({
        usedIdeaIds: state.usedIdeaIds.includes(id)
          ? state.usedIdeaIds.filter((i) => i !== id)
          : [...state.usedIdeaIds, id],
      })),
      setVideosPage: (page) => set({ videosPage: page }),

      setWeeklySubscriberGoal: (goal) => set({ weeklySubscriberGoal: goal }),
      setWeeklyViewsGoal: (goal) => set({ weeklyViewsGoal: goal }),
      setMonthlyUploadGoal: (goal) => set({ monthlyUploadGoal: goal }),
      setWeeklyDigestEnabled: (enabled) => set({ weeklyDigestEnabled: enabled }),
      setNotifyInsightsReady: (enabled) => set({ notifyInsightsReady: enabled }),
      setNotifyMilestoneReached: (enabled) => set({ notifyMilestoneReached: enabled }),
      setNotifyContentDecay: (enabled) => set({ notifyContentDecay: enabled }),
      setSeenChangelogVersion: (version) => set({ seenChangelogVersion: version }),

      logout: () => {
        setAccessToken(null);
        apiClient.auth.logout().catch(() => {});
        set({
          user: null,
          isAuthenticated: false,
          accessToken: null,
          hasCompletedOnboarding: false,
          onboardingStep: null,
        });
        localStorage.removeItem('creator-os-store');
        window.location.href = AUTH_LOGIN_URL;
      },
    }),
    {
      name: 'creator-os-store',
      partialize: (state) => ({
        hasCompletedOnboarding: state.hasCompletedOnboarding,
        sidebarOpen: state.sidebarOpen,
        currentChannelId: state.currentChannelId,
        theme: state.theme,
        growthPeriod: state.growthPeriod,
        lastDashboardVisit: state.lastDashboardVisit,
        lastInsightCount: state.lastInsightCount,
        readInsightIds: state.readInsightIds,
        savedIdeaIds: state.savedIdeaIds,
        usedIdeaIds: state.usedIdeaIds,
        videosPage: state.videosPage,
        weeklySubscriberGoal: state.weeklySubscriberGoal,
        weeklyViewsGoal: state.weeklyViewsGoal,
        monthlyUploadGoal: state.monthlyUploadGoal,
        weeklyDigestEnabled: state.weeklyDigestEnabled,
        notifyInsightsReady: state.notifyInsightsReady,
        notifyMilestoneReached: state.notifyMilestoneReached,
        notifyContentDecay: state.notifyContentDecay,
        seenChangelogVersion: state.seenChangelogVersion,
      }),
    }
  )
);

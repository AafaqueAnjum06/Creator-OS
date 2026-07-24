'use client';

import { useEffect } from 'react';

import ExecutiveDashboard from '@/components/dashboard/ExecutiveDashboard';
import { captureEvent } from '@/lib/analytics';
import { useAppStore } from '@/lib/store/useAppStore';

export default function DashboardPage() {
  const { setCurrentPage } = useAppStore();
  useEffect(() => {
    setCurrentPage('dashboard');
    captureEvent('dashboard_viewed');
  }, [setCurrentPage]);
  return <ExecutiveDashboard />;
}

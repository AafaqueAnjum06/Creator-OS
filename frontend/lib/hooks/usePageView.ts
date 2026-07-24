import { useEffect } from 'react';

import { captureEvent, type EventName } from '@/lib/analytics';

export function usePageView(eventName: EventName, properties?: Record<string, unknown>): void {
  useEffect(() => {
    captureEvent(eventName, properties);
  }, []); // eslint-disable-line react-hooks/exhaustive-deps
}

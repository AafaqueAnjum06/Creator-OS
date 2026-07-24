'use client';

import { MessageSquare, Bug, Lightbulb, X, Send, Loader2 } from 'lucide-react';
import { useState } from 'react';

import { captureEvent } from '@/lib/analytics';
import { API_BASE_URL } from '@/lib/api/config';

type FeedbackType = 'bug' | 'feature' | 'general';

const feedbackTypeConfig: Record<FeedbackType, { icon: typeof Bug; label: string; placeholder: string }> = {
  bug: { icon: Bug, label: 'Bug Report', placeholder: 'What went wrong? Include steps to reproduce...' },
  feature: { icon: Lightbulb, label: 'Feature Request', placeholder: 'What would make Creator OS better?' },
  general: { icon: MessageSquare, label: 'General Feedback', placeholder: 'Share your thoughts...' },
};

export function FeedbackButton() {
  const [isOpen, setIsOpen] = useState(false);
  const [feedbackType, setFeedbackType] = useState<FeedbackType>('general');
  const [feedbackText, setFeedbackText] = useState('');
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [submitted, setSubmitted] = useState(false);

  const handleSubmit = async () => {
    if (!feedbackText.trim()) {return;}
    setIsSubmitting(true);
    captureEvent('feedback_submitted', {
      feedback_type: feedbackType,
      content: feedbackText.trim(),
      url: window.location.href,
    });
    try {
      await fetch(`${API_BASE_URL}/feedback`, {
        method: 'POST',
        credentials: 'include',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          feedback_type: feedbackType,
          content: feedbackText.trim(),
          url: window.location.href,
        }),
      });
    } catch {
      // feedback submission is best-effort
    }
    setSubmitted(true);
    setIsSubmitting(false);
    setTimeout(() => {
      setIsOpen(false);
      setSubmitted(false);
      setFeedbackText('');
    }, 2000);
  };

  if (!isOpen) {
    return (
      <button
        onClick={() => setIsOpen(true)}
        className="fixed bottom-4 right-4 z-40 w-12 h-12 rounded-full bg-sidebar-primary text-sidebar-primary-foreground shadow-lg hover:shadow-xl hover:opacity-90 transition-all flex items-center justify-center"
        aria-label="Give feedback"
        title="Give feedback"
      >
        <MessageSquare className="w-5 h-5" />
      </button>
    );
  }

  return (
    <div className="fixed bottom-4 right-4 z-50 w-80">
      <div className="bg-card border border-border rounded-xl shadow-2xl overflow-hidden">
        {/* Header */}
        <div className="flex items-center justify-between px-4 py-3 border-b border-border bg-muted/30">
          <h3 className="text-sm font-semibold">Feedback</h3>
          <button
            onClick={() => setIsOpen(false)}
            className="p-1 hover:bg-muted rounded-md transition-colors"
            aria-label="Close feedback"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        {submitted ? (
          <div className="p-8 text-center">
            <div className="w-12 h-12 rounded-full bg-green-500/10 flex items-center justify-center mx-auto mb-3">
              <MessageSquare className="w-6 h-6 text-green-600" />
            </div>
            <p className="text-sm font-medium text-foreground mb-1">Thank you!</p>
            <p className="text-xs text-muted-foreground">Your feedback helps make Creator OS better.</p>
          </div>
        ) : (
          <>
            {/* Type selector */}
            <div className="flex border-b border-border">
              {(Object.entries(feedbackTypeConfig) as [FeedbackType, typeof feedbackTypeConfig['general']][]).map(
                ([key, config]) => {
                  const Icon = config.icon;
                  const isActive = key === feedbackType;
                  return (
                    <button
                      key={key}
                      onClick={() => { setFeedbackType(key); setSubmitted(false); }}
                      className={`flex-1 flex items-center justify-center gap-1.5 px-3 py-2.5 text-xs font-medium transition-colors ${
                        isActive
                          ? 'text-sidebar-primary border-b-2 border-sidebar-primary bg-sidebar-primary/5'
                          : 'text-muted-foreground hover:text-foreground hover:bg-muted/50'
                      }`}
                    >
                      <Icon className="w-3.5 h-3.5" />
                      {config.label}
                    </button>
                  );
                },
              )}
            </div>

            {/* Body */}
            <div className="p-4">
              <textarea
                value={feedbackText}
                onChange={(e) => setFeedbackText(e.target.value)}
                placeholder={feedbackTypeConfig[feedbackType].placeholder}
                className="w-full h-24 px-3 py-2 text-sm rounded-lg border border-border bg-background resize-none focus:outline-none focus:ring-2 focus:ring-sidebar-primary/30 focus:border-sidebar-primary"
                maxLength={2000}
              />
              <div className="flex items-center justify-between mt-3">
                <span className="text-xs text-muted-foreground">{feedbackText.length}/2000</span>
                <button
                  onClick={handleSubmit}
                  disabled={!feedbackText.trim() || isSubmitting}
                  className="inline-flex items-center gap-1.5 px-4 py-2 bg-sidebar-primary text-sidebar-primary-foreground rounded-lg text-xs font-medium hover:opacity-90 transition-opacity disabled:opacity-50 disabled:cursor-not-allowed"
                >
                  {isSubmitting ? (
                    <Loader2 className="w-3.5 h-3.5 animate-spin" />
                  ) : (
                    <Send className="w-3.5 h-3.5" />
                  )}
                  Send
                </button>
              </div>
            </div>
          </>
        )}
      </div>
    </div>
  );
}

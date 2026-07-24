'use client';

import { Loader2, Lightbulb, AlertCircle, Save, Sparkles, CheckCircle2, Undo2, X } from 'lucide-react';
import { useRef, useState } from 'react';

import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { useCreatorBrainAnalyze, useCreatorBrainRecommendations } from '@/lib/hooks/useCreatorData';
import { usePageView } from '@/lib/hooks/usePageView';
import { useAppStore } from '@/lib/store/useAppStore';

type UndoAction = {
  ideaId: number;
  type: 'saved' | 'used';
  was: boolean;
};

function formatTimeAgo(dateStr: string): string {
  const diffMs = Date.now() - new Date(dateStr).getTime();
  const mins = Math.floor(diffMs / 60000);
  if (mins < 1) {return 'just now';}
  if (mins < 60) {return `${mins}m ago`;}
  const hours = Math.floor(mins / 60);
  if (hours < 24) {return `${hours}h ago`;}
  const days = Math.floor(hours / 24);
  if (days < 30) {return `${days}d ago`;}
  return new Date(dateStr).toLocaleDateString('en-GB', { day: 'numeric', month: 'short' });
}

export default function IdeasPage() {
  usePageView('ideas_viewed');
  const { savedIdeaIds, toggleSavedIdea, usedIdeaIds, toggleUsedIdea } = useAppStore();
  const { data: recommendations, isLoading: loading, error } = useCreatorBrainRecommendations();
  const analyzeMutation = useCreatorBrainAnalyze();
  const [undo, setUndo] = useState<UndoAction | null>(null);
  const undoTimeout = useRef<ReturnType<typeof setTimeout> | null>(null);

  function showUndo(ideaId: number, type: UndoAction['type'], was: boolean) {
    if (undoTimeout.current) {clearTimeout(undoTimeout.current);}
    setUndo({ ideaId, type, was });
    undoTimeout.current = setTimeout(() => setUndo(null), 4000);
  }

  function handleUndo() {
    if (!undo) {return;}
    if (undoTimeout.current) {clearTimeout(undoTimeout.current);}
    if (undo.type === 'saved') {toggleSavedIdea(undo.ideaId);}
    else {toggleUsedIdea(undo.ideaId);}
    setUndo(null);
  }

  if (error) {
    return (
      <div data-testid="error-card" className="space-y-6">
        <div className="flex items-center gap-3">
          <Lightbulb aria-hidden="true" className="w-8 h-8 text-primary" />
          <h1 className="text-3xl font-bold">Ideas</h1>
        </div>
        <div className="bg-destructive/10 border border-destructive/20 rounded-lg p-6 flex items-start gap-4">
          <AlertCircle aria-hidden="true" className="w-5 h-5 text-destructive flex-shrink-0 mt-1" />
          <div>
            <h3 className="font-semibold text-destructive">Failed to load ideas</h3>
            <p className="text-sm text-muted-foreground mt-1">{error instanceof Error ? error.message : 'Please try again'}</p>
          </div>
        </div>
      </div>
    );
  }

  const ranked = (!loading && recommendations)
    ? [...recommendations].sort((a, b) => {
        const aUsed = usedIdeaIds.includes(a.id) ? 2 : 0;
        const bUsed = usedIdeaIds.includes(b.id) ? 2 : 0;
        const aSaved = savedIdeaIds.includes(a.id) ? 1 : 0;
        const bSaved = savedIdeaIds.includes(b.id) ? 1 : 0;
        return (bUsed + bSaved) - (aUsed + aSaved);
      })
    : recommendations;

  const isEmpty = !loading && (!recommendations || recommendations.length === 0);

  return (
    <div className="space-y-6">
      <div className="flex items-center gap-3">
        <Lightbulb aria-hidden="true" className="w-8 h-8 text-primary" />
        <h1 className="text-3xl font-bold">Ideas</h1>
      </div>
      <p className="text-muted-foreground">AI-generated content ideas based on your channel&apos;s performance and trends.</p>

      <div className="flex items-center gap-2">
        <Button
          size="sm"
          className="gap-1.5"
          onClick={() => analyzeMutation.mutate()}
          disabled={analyzeMutation.isPending}
        >
          {analyzeMutation.isPending ? (
            <Loader2 className="w-4 h-4 animate-spin" />
          ) : (
            <Sparkles className="w-4 h-4" />
          )}
          {analyzeMutation.isPending ? 'Generating...' : 'Generate New Ideas'}
        </Button>
      </div>

      {isEmpty ? (
        <div data-testid="empty-state" className="bg-muted/30 border border-dashed border-muted-foreground/20 rounded-lg p-12 text-center">
          <Lightbulb aria-hidden="true" className="w-12 h-12 text-muted-foreground/40 mx-auto mb-4" />
          <h3 className="font-semibold text-lg mb-2">No ideas generated yet</h3>
          <p className="text-sm text-muted-foreground">Click Generate New Ideas below to get AI-powered content suggestions based on your channel data.</p>
        </div>
      ) : (
        <div className="grid gap-4">
          {loading && (
            <div data-testid="loading" className="flex items-center justify-center py-12 gap-3">
              <Loader2 aria-hidden="true" className="w-5 h-5 animate-spin text-muted-foreground" />
              <span className="text-muted-foreground">Loading ideas...</span>
            </div>
          )}

          {!loading && ranked?.map((rec) => (
            <div key={rec.id} data-testid="idea-card" className="bg-card border border-border rounded-lg p-6">
              <div className="flex items-start justify-between gap-4 mb-4">
                <div className="flex-1">
                  <div className="flex items-center gap-2 mb-2">
                    <span className="text-xs font-medium text-muted-foreground uppercase">{rec.recommendation_type}</span>
                    <Badge variant="secondary">{Math.round(rec.confidence * 100)}% confidence</Badge>
                  </div>
                  <p className="text-sm text-foreground">{rec.content}</p>
                </div>
                <div className="flex items-center gap-2 flex-shrink-0">
                  <Button
                    size="sm"
                    variant={usedIdeaIds.includes(rec.id) ? 'default' : 'outline'}
                    onClick={() => { const was = usedIdeaIds.includes(rec.id); toggleUsedIdea(rec.id); showUndo(rec.id, 'used', was); }}
                    className={`gap-1.5 ${usedIdeaIds.includes(rec.id) ? 'bg-green-600 hover:bg-green-700 text-white' : ''}`}
                    aria-label={usedIdeaIds.includes(rec.id) ? 'Mark as unused' : 'Mark as used'}
                  >
                    <CheckCircle2 aria-hidden="true" className="w-4 h-4" />
                    <span className="text-xs">{usedIdeaIds.includes(rec.id) ? 'Used' : 'I used this'}</span>
                  </Button>
                  <Button data-testid="idea-save" variant={savedIdeaIds.includes(rec.id) ? 'default' : 'outline'} size="sm" onClick={() => { const was = savedIdeaIds.includes(rec.id); toggleSavedIdea(rec.id); showUndo(rec.id, 'saved', was); }} aria-pressed={savedIdeaIds.includes(rec.id)} aria-label={savedIdeaIds.includes(rec.id) ? 'Unsave idea' : 'Save idea'}>
                    <Save aria-hidden="true" className="w-4 h-4" />
                  </Button>
                </div>
              </div>
              <p className="text-xs text-muted-foreground">{formatTimeAgo(rec.created_at)}</p>
            </div>
          ))}
        </div>
      )}

      {/* Undo toast */}
      {undo && (
        <div className="fixed bottom-6 left-1/2 -translate-x-1/2 z-50 animate-in fade-in slide-in-from-bottom-2 duration-200">
          <div className="flex items-center gap-3 bg-foreground text-background px-4 py-3 rounded-lg shadow-xl text-sm">
            <span>{undo.type === 'saved' ? 'Idea saved' : 'Marked as used'}</span>
            <button
              onClick={handleUndo}
              className="flex items-center gap-1.5 font-semibold hover:opacity-80 transition-opacity"
            >
              <Undo2 className="w-3.5 h-3.5" />
              Undo
            </button>
            <button
              onClick={() => setUndo(null)}
              className="text-background/50 hover:text-background/80 ml-2"
              aria-label="Dismiss"
            >
              <X className="w-4 h-4" />
            </button>
          </div>
        </div>
      )}
    </div>
  );
}

'use client';

import {
  MessageCircle,
  X,
  Send,
  Loader,
} from 'lucide-react';
import { useState, useRef, useEffect } from 'react';

import { useMyChannels } from '@/lib/hooks/useCreatorData';
import { useAppStore } from '@/lib/store/useAppStore';

interface Message {
  id: string;
  type: 'user' | 'assistant';
  content: string;
  timestamp: Date;
}

export default function AIAssistant() {
  const { chatOpen, setChatOpen, user } = useAppStore();
  const { data: channels } = useMyChannels();
  const activeChannel = channels?.[0];

  const welcomeMessage = activeChannel
    ? `Hi ${user?.name?.split(' ')[0] || 'there'}! I'm your Creator OS AI Assistant. I've analyzed **${activeChannel.title}** (${activeChannel.subscribers?.toLocaleString() || '0'} subscribers). Ask me about your video performance, content strategy, or growth opportunities.`
    : `Hi ${user?.name?.split(' ')[0] || 'there'}! I'm your Creator OS AI Assistant. Ask me anything about your channel performance, content strategy, or growth opportunities.`;

  const [messages, setMessages] = useState<Message[]>([
    {
      id: '1',
      type: 'assistant',
      content: welcomeMessage,
      timestamp: new Date(),
    },
  ]);
  const [input, setInput] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const messagesEndRef = useRef<HTMLDivElement>(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  const handleSendMessage = (e: React.FormEvent) => {
    e.preventDefault();
    if (!input.trim()) {return;}

    // Add user message
    const userMessage: Message = {
      id: Date.now().toString(),
      type: 'user',
      content: input,
      timestamp: new Date(),
    };

    setMessages((prev) => [...prev, userMessage]);
    setInput('');
    setIsLoading(true);

    // Simulate AI response delay
    // In production, this will call the actual API endpoint
    setTimeout(() => {
      const assistantMessage: Message = {
        id: (Date.now() + 1).toString(),
        type: 'assistant',
        content:
          'This is a placeholder response. The AI assistant backend integration will be implemented once the backend provides the chat endpoint.',
        timestamp: new Date(),
      };
      setMessages((prev) => [...prev, assistantMessage]);
      setIsLoading(false);
    }, 1000);
  };

  return (
    <>
      {/* Chat toggle button (mobile/desktop) */}
      {!chatOpen && (
        <button
          onClick={() => setChatOpen(true)}
          className="fixed bottom-6 right-6 md:bottom-8 md:right-8 p-3 md:p-4 bg-sidebar-primary text-sidebar-primary-foreground rounded-full shadow-lg hover:shadow-xl transition-shadow z-40"
          aria-label="Open AI Assistant"
        >
          <MessageCircle className="w-6 h-6" />
        </button>
      )}

      {/* Chat panel */}
      {chatOpen && (
        <div data-testid="chat-panel" className="fixed inset-y-0 right-0 md:relative w-full md:w-96 bg-background border-l border-border flex flex-col shadow-lg md:shadow-none z-50 md:z-0">
          {/* Header */}
          <div className="flex items-center justify-between h-16 px-4 border-b border-border bg-card">
            <h2 className="font-semibold text-foreground">Creator Assistant</h2>
            <button
              onClick={() => setChatOpen(false)}
              className="p-1.5 hover:bg-secondary rounded-md transition-colors"
              aria-label="Close chat"
            >
              <X className="w-5 h-5 text-foreground" />
            </button>
          </div>

          {/* Messages */}
          <div className="flex-1 overflow-y-auto p-4 space-y-4">
            {messages.map((message) => (
              <div
                key={message.id}
                data-testid="chat-message"
                data-message-type={message.type}
                className={`flex ${
                  message.type === 'user' ? 'justify-end' : 'justify-start'
                }`}
              >
                <div
                  className={`max-w-xs px-4 py-2 rounded-lg ${
                    message.type === 'user'
                      ? 'bg-sidebar-primary text-sidebar-primary-foreground'
                      : 'bg-secondary text-secondary-foreground'
                  }`}
                >
                  <p className="text-sm">{message.content}</p>
                  <p className="text-xs opacity-70 mt-1">
                    {message.timestamp.toLocaleTimeString([], {
                      hour: '2-digit',
                      minute: '2-digit',
                    })}
                  </p>
                </div>
              </div>
            ))}
            {isLoading && (
              <div data-testid="chat-loading" className="flex justify-start">
                <div className="bg-secondary text-secondary-foreground px-4 py-2 rounded-lg flex items-center gap-2">
                  <Loader className="w-4 h-4 animate-spin" />
                  <span className="text-sm">Thinking...</span>
                </div>
              </div>
            )}
            <div ref={messagesEndRef} />
          </div>

          {/* Suggested questions */}
          {messages.length === 1 && !isLoading && (
            <div className="px-4 pb-2">
              <p className="text-[10px] text-muted-foreground mb-1.5 uppercase tracking-wider font-semibold">Try asking</p>
              <div className="flex flex-wrap gap-1.5">
                {[
                  'How are my videos performing?',
                  'What should I upload next?',
                  'Any risks I should know?',
                ].map((q) => (
                  <button
                    key={q}
                    onClick={() => {
                      setInput(q);
                    }}
                    className="text-xs px-2 py-1 rounded-md border border-border bg-muted/30 text-muted-foreground hover:bg-muted hover:text-foreground transition-colors"
                  >
                    {q}
                  </button>
                ))}
              </div>
            </div>
          )}

          {/* Input */}
          <form
            onSubmit={handleSendMessage}
            className="border-t border-border p-4 bg-card"
          >
            <div className="flex gap-2">
              <input
                data-testid="chat-input"
                type="text"
                value={input}
                onChange={(e) => setInput(e.target.value)}
                placeholder="Ask me about your channel..."
                className="flex-1 px-3 py-2 rounded-md border border-input bg-background text-foreground placeholder-muted-foreground focus:outline-none focus:ring-2 focus:ring-ring text-sm"
                disabled={isLoading}
              />
              <button
                data-testid="chat-send"
                type="submit"
                disabled={!input.trim() || isLoading}
                className="p-2.5 rounded-md bg-sidebar-primary text-sidebar-primary-foreground hover:opacity-90 disabled:opacity-50 transition-opacity"
                aria-label="Send message"
              >
                <Send className="w-4 h-4" />
              </button>
            </div>
          </form>
        </div>
      )}
    </>
  );
}

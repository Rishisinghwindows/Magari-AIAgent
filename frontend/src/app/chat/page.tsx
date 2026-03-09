'use client';

import { useState, useRef, useEffect, useCallback } from 'react';
import Link from 'next/link';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { chatApi, apiSourcesApi } from '@/lib/api';
import { useAuthStore } from '@/store/auth';
import { ChatMessage, ChatResponse } from '@/types/chat';
import { Citation, ApiSource } from '@/types';
import {
  Send,
  Brain,
  Loader2,
  ArrowLeft,
  MessageSquare,
  Sparkles,
  BookOpen,
  Palette,
  Cpu,
  Shield,
  GraduationCap,
  Layers,
  LogIn,
  Paperclip,
  Gem,
  Armchair,
  Heart,
  Ruler,
  Globe,
} from 'lucide-react';
import CitationCard from '@/components/chat/CitationCard';
import ConfidenceIndicator from '@/components/chat/ConfidenceIndicator';
import ImageLightbox from '@/components/chat/ImageLightbox';

const BRAIN_OPTIONS = [
  { key: undefined, label: 'Auto', icon: Sparkles, desc: 'Let AI choose the best brain' },
  { key: 'product', label: 'Product', icon: BookOpen, desc: 'Furniture collections & specs' },
  { key: 'materials', label: 'Materials', icon: Palette, desc: 'Fabrics, woods & care' },
  { key: 'ergonomics', label: 'Ergonomics', icon: Cpu, desc: 'Comfort & wellness' },
  { key: 'design', label: 'Design', icon: Layers, desc: 'Style & space planning' },
  { key: 'sops', label: 'SOPs', icon: Shield, desc: 'Procedures & standards' },
  { key: 'training', label: 'Training', icon: GraduationCap, desc: 'Learning materials' },
];

const SUGGESTION_CHIPS = [
  { text: "What materials are used in the Roma collection?", icon: Gem },
  { text: "Best sofa for compact apartments?", icon: Armchair },
  { text: "Care guide for Italian leather", icon: Heart },
  { text: "Ergonomic office chair recommendations", icon: Ruler },
];

export default function PublicChatPage() {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [selectedBrain, setSelectedBrain] = useState<string | undefined>();
  const [conversationId, setConversationId] = useState<string | undefined>();
  const [showBrainPicker, setShowBrainPicker] = useState(false);
  const [lightboxImage, setLightboxImage] = useState<{ url: string; alt: string } | null>(null);
  const [revealedContent, setRevealedContent] = useState<string>('');
  const [isRevealing, setIsRevealing] = useState(false);
  const [revealingMessageId, setRevealingMessageId] = useState<string | null>(null);
  const revealIntervalRef = useRef<NodeJS.Timeout | null>(null);
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLTextAreaElement>(null);
  const { isAuthenticated, user } = useAuthStore();
  const [hydrated, setHydrated] = useState(false);
  const [apiSources, setApiSources] = useState<ApiSource[]>([]);

  useEffect(() => {
    setHydrated(true);
  }, []);

  // Fetch registered API sources for the brain selector
  useEffect(() => {
    apiSourcesApi.list(true)
      .then((res) => setApiSources(res.data))
      .catch(() => {});  // Silently fail — API sources are optional
  }, []);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages, revealedContent]);

  useEffect(() => {
    inputRef.current?.focus();
  }, []);

  // Cleanup reveal interval on unmount
  useEffect(() => {
    return () => {
      if (revealIntervalRef.current) clearInterval(revealIntervalRef.current);
    };
  }, []);

  const startReveal = useCallback((content: string, messageId: string) => {
    const words = content.split(/(\s+)/);
    let currentIndex = 0;
    const wordsPerTick = words.length > 400 ? 6 : words.length > 200 ? 3 : 1;

    setIsRevealing(true);
    setRevealingMessageId(messageId);
    setRevealedContent('');

    if (revealIntervalRef.current) clearInterval(revealIntervalRef.current);

    revealIntervalRef.current = setInterval(() => {
      currentIndex += wordsPerTick;
      if (currentIndex >= words.length) {
        setRevealedContent(content);
        setIsRevealing(false);
        setRevealingMessageId(null);
        if (revealIntervalRef.current) clearInterval(revealIntervalRef.current);
        revealIntervalRef.current = null;
      } else {
        setRevealedContent(words.slice(0, currentIndex).join(''));
      }
    }, 20);
  }, []);

  const sendMessage = async (text?: string) => {
    const messageText = text || input.trim();
    if (!messageText || isLoading) return;

    const userMessage: ChatMessage = {
      id: Date.now().toString(),
      role: 'user',
      content: messageText,
      createdAt: new Date().toISOString(),
    };

    setMessages((prev) => [...prev, userMessage]);
    setInput('');
    setIsLoading(true);

    try {
      const response = await chatApi.send({
        message: messageText,
        conversation_id: conversationId,
        brain: selectedBrain,
        include_citations: true,
      });

      const data: ChatResponse = response.data;

      if (!conversationId) {
        setConversationId(data.conversation_id);
      }

      const assistantMessage: ChatMessage = {
        id: data.message_id,
        role: 'assistant',
        content: data.content,
        createdAt: new Date().toISOString(),
        citations: data.citations,
        brainUsed: data.brain_used,
        confidence: data.confidence,
        processingTimeMs: data.processing_time_ms,
      };

      setMessages((prev) => [...prev, assistantMessage]);

      // Start reveal animation for the new message
      startReveal(data.content, data.message_id);
    } catch (error: any) {
      const errorMessage: ChatMessage = {
        id: Date.now().toString(),
        role: 'assistant',
        content: 'Sorry, I encountered an error processing your request. Please try again.',
        createdAt: new Date().toISOString(),
      };
      setMessages((prev) => [...prev, errorMessage]);
    } finally {
      setIsLoading(false);
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      sendMessage();
    }
  };

  const handleImageClick = (url: string, alt: string) => {
    setLightboxImage({ url, alt });
  };

  const activeApiSource = selectedBrain?.startsWith('api:')
    ? apiSources.find((s) => `api:${s.slug}` === selectedBrain)
    : null;
  const activeBrain = activeApiSource
    ? { key: selectedBrain, label: activeApiSource.name, icon: Globe, desc: activeApiSource.description || '' }
    : BRAIN_OPTIONS.find((b) => b.key === selectedBrain) || BRAIN_OPTIONS[0];
  const ActiveBrainIcon = activeBrain.icon;

  const isLastAssistantMessage = (messageId: string) => {
    for (let i = messages.length - 1; i >= 0; i--) {
      if (messages[i].role === 'assistant') {
        return messages[i].id === messageId;
      }
    }
    return false;
  };

  const getDisplayContent = (message: ChatMessage) => {
    if (message.role === 'assistant' && isRevealing && revealingMessageId === message.id) {
      return revealedContent;
    }
    return message.content;
  };

  return (
    <div className="flex flex-col h-screen bg-charcoal-dark">
      {/* Header */}
      <header className="flex items-center justify-between px-4 md:px-6 py-3 border-b border-white/[0.06] bg-charcoal/80 backdrop-blur-sm">
        <div className="flex items-center gap-3">
          <Link
            href="/"
            className="flex items-center gap-2 text-white/50 hover:text-white transition-colors"
          >
            <ArrowLeft className="w-4 h-4" />
          </Link>
          <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-gold to-gold-dark flex items-center justify-center">
            <Brain className="w-4.5 h-4.5 text-charcoal-dark" />
          </div>
          <div>
            <h1 className="text-sm font-semibold text-white leading-tight">Magari AiGENT</h1>
            <p className="text-[11px] text-white/40">Private Knowledge Assistant</p>
          </div>
        </div>

        <div className="flex items-center gap-2">
          {/* Brain selector */}
          <div className="relative">
            <button
              onClick={() => setShowBrainPicker(!showBrainPicker)}
              className="flex items-center gap-2 px-3 py-1.5 text-xs rounded-lg border border-white/10 text-white/70 hover:text-white hover:border-white/20 transition-all"
            >
              <ActiveBrainIcon className="w-3.5 h-3.5 text-gold" />
              {activeBrain.label}
            </button>
            {showBrainPicker && (
              <>
                <div className="fixed inset-0 z-40" onClick={() => setShowBrainPicker(false)} />
                <div className="brain-picker-enter absolute right-0 top-full mt-2 w-56 bg-graphite border border-white/10 rounded-xl shadow-2xl z-50 py-1.5 overflow-hidden max-h-80 overflow-y-auto">
                  {BRAIN_OPTIONS.map((brain) => {
                    const Icon = brain.icon;
                    const isActive = brain.key === selectedBrain;
                    return (
                      <button
                        key={brain.label}
                        onClick={() => {
                          setSelectedBrain(brain.key);
                          setShowBrainPicker(false);
                        }}
                        className={`w-full flex items-center gap-3 px-3 py-2.5 text-left hover:bg-white/5 transition-colors ${
                          isActive ? 'bg-gold/10' : ''
                        }`}
                      >
                        <Icon className={`w-4 h-4 ${isActive ? 'text-gold' : 'text-white/40'}`} />
                        <div>
                          <div className={`text-xs font-medium ${isActive ? 'text-gold' : 'text-white/80'}`}>
                            {brain.label}
                          </div>
                          <div className="text-[10px] text-white/30">{brain.desc}</div>
                        </div>
                      </button>
                    );
                  })}

                  {/* API Sources */}
                  {apiSources.length > 0 && (
                    <>
                      <div className="border-t border-white/[0.06] my-1" />
                      <div className="px-3 py-1.5">
                        <span className="text-[10px] text-white/25 font-medium uppercase tracking-wider">
                          API Sources
                        </span>
                      </div>
                      {apiSources.map((src) => {
                        const apiKey = `api:${src.slug}`;
                        const isActive = apiKey === selectedBrain;
                        return (
                          <button
                            key={src.id}
                            onClick={() => {
                              setSelectedBrain(apiKey);
                              setShowBrainPicker(false);
                            }}
                            className={`w-full flex items-center gap-3 px-3 py-2.5 text-left hover:bg-white/5 transition-colors ${
                              isActive ? 'bg-gold/10' : ''
                            }`}
                          >
                            <Globe className={`w-4 h-4 ${isActive ? 'text-gold' : 'text-white/40'}`} />
                            <div>
                              <div className={`text-xs font-medium ${isActive ? 'text-gold' : 'text-white/80'}`}>
                                {src.name}
                              </div>
                              <div className="text-[10px] text-white/30">{src.description || src.base_url}</div>
                            </div>
                          </button>
                        );
                      })}
                    </>
                  )}
                </div>
              </>
            )}
          </div>

          <Link
            href="/auth/login"
            className="flex items-center gap-1.5 px-3 py-1.5 text-xs bg-gold text-charcoal-dark font-medium rounded-lg hover:bg-gold-light transition-colors"
          >
            <LogIn className="w-3.5 h-3.5" />
            Sign In
          </Link>
        </div>
      </header>

      {/* Chat area */}
      <div className="flex-1 overflow-y-auto">
        {messages.length === 0 ? (
          /* Enhanced Empty State */
          <div className="relative flex flex-col items-center justify-center h-full px-4 text-center overflow-hidden">
            {/* Floating orbs background */}
            <div className="absolute inset-0 pointer-events-none overflow-hidden">
              <div className="animate-float-slow absolute top-1/4 left-1/4 w-64 h-64 rounded-full bg-gold/[0.04] blur-3xl" />
              <div className="animate-float-slow-reverse absolute bottom-1/4 right-1/4 w-80 h-80 rounded-full bg-gold/[0.03] blur-3xl" />
              <div className="animate-pulse-gentle absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-96 h-96 rounded-full bg-gold/[0.02] blur-3xl" />
            </div>

            {/* Logo with ping ring */}
            <div className="relative mb-6">
              <div className="absolute inset-0 w-20 h-20 rounded-2xl bg-gold/20 animate-ping-slow" />
              <div className="relative w-20 h-20 rounded-2xl bg-gradient-to-br from-gold/20 to-gold/5 border border-gold/20 flex items-center justify-center">
                <MessageSquare className="w-10 h-10 text-gold" />
              </div>
            </div>

            {/* Gradient title */}
            <h2 className="text-3xl font-bold text-white mb-2 relative">
              Ask Magari{' '}
              <span className="bg-gradient-to-r from-gold via-gold-light to-gold bg-clip-text text-transparent">
                AiGENT
              </span>
            </h2>
            <p className="text-sm text-white/40 mb-10 max-w-md leading-relaxed relative">
              Your private knowledge assistant for Magari&apos;s premium furniture.
              Ask about products, materials, design guidelines, and more.
            </p>

            {/* Suggestion chips with icons */}
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 max-w-lg w-full relative">
              {SUGGESTION_CHIPS.map((chip) => {
                const ChipIcon = chip.icon;
                return (
                  <button
                    key={chip.text}
                    onClick={() => sendMessage(chip.text)}
                    className="group flex items-start gap-3 text-left px-4 py-3 rounded-xl border border-white/[0.06] bg-white/[0.02] hover:border-gold/20 hover:bg-gold/5 transition-all"
                  >
                    <div className="w-8 h-8 rounded-lg bg-gold/10 flex items-center justify-center flex-shrink-0 group-hover:bg-gold/20 transition-colors">
                      <ChipIcon className="w-4 h-4 text-gold" />
                    </div>
                    <span className="text-sm text-white/60 group-hover:text-white transition-colors leading-snug pt-1">
                      {chip.text}
                    </span>
                  </button>
                );
              })}
            </div>
          </div>
        ) : (
          /* Messages */
          <div className="max-w-3xl mx-auto px-4 py-6 space-y-6">
            {messages.map((message) => (
              <div
                key={message.id}
                className={`flex ${
                  message.role === 'user' ? 'justify-end' : 'justify-start'
                } ${
                  message.role === 'user' ? 'animate-slide-in-user' : 'animate-slide-in-assistant'
                }`}
              >
                <div className={`max-w-[85%] ${message.role === 'user' ? '' : 'w-full max-w-[85%]'}`}>
                  {message.role === 'assistant' && (
                    <div className="flex items-center gap-2 mb-1.5">
                      <div className="w-5 h-5 rounded bg-gold/20 flex items-center justify-center">
                        <Brain className="w-3 h-3 text-gold" />
                      </div>
                      <span className="text-[11px] text-white/30 font-medium">AiGENT</span>
                    </div>
                  )}

                  <div
                    className={
                      message.role === 'user'
                        ? 'bg-gold/15 text-white rounded-2xl rounded-br-md px-4 py-3'
                        : 'bg-white/[0.04] text-white/90 rounded-2xl rounded-bl-md px-4 py-3 border border-white/[0.06]'
                    }
                  >
                    {message.role === 'user' ? (
                      <div className="whitespace-pre-wrap text-sm leading-relaxed">
                        {message.content}
                      </div>
                    ) : (
                      <div className={`magari-prose ${isRevealing && revealingMessageId === message.id ? 'reveal-cursor' : ''}`}>
                        <ReactMarkdown remarkPlugins={[remarkGfm]}>
                          {getDisplayContent(message)}
                        </ReactMarkdown>
                      </div>
                    )}
                  </div>

                  {/* Citations — horizontal scroll, images first */}
                  {message.citations && message.citations.length > 0 && (() => {
                    const withImages = message.citations.filter(c => c.image_urls && c.image_urls.length > 0);
                    const textOnly = message.citations.filter(c => !c.image_urls || c.image_urls.length === 0);
                    return (
                      <div className="mt-3">
                        {/* Image citations shown prominently */}
                        {withImages.length > 0 && (
                          <>
                            <span className="text-[11px] text-white/30 font-medium ml-1 mb-2 block">
                              Products ({withImages.length})
                            </span>
                            <div className="flex gap-3 overflow-x-auto citation-scroll pb-2">
                              {withImages.map((citation, i) => (
                                <CitationCard
                                  key={`img-${i}`}
                                  citation={citation}
                                  onImageClick={handleImageClick}
                                />
                              ))}
                            </div>
                          </>
                        )}

                        {/* Text-only citations */}
                        {textOnly.length > 0 && (
                          <div className={withImages.length > 0 ? 'mt-2' : ''}>
                            <span className="text-[11px] text-white/30 font-medium ml-1 mb-2 block">
                              {withImages.length > 0 ? `More Sources (${textOnly.length})` : `Sources (${textOnly.length})`}
                            </span>
                            <div className="flex gap-3 overflow-x-auto citation-scroll pb-2">
                              {textOnly.map((citation, i) => (
                                <CitationCard
                                  key={`txt-${i}`}
                                  citation={citation}
                                  onImageClick={handleImageClick}
                                />
                              ))}
                            </div>
                          </div>
                        )}
                      </div>
                    );
                  })()}

                  {/* Metadata */}
                  {message.role === 'assistant' && (message.brainUsed || message.confidence !== undefined) && (
                    <div className="flex items-center gap-3 mt-1.5 px-1">
                      {message.brainUsed && message.brainUsed !== 'null' && (
                        <span className="text-[11px] text-white/30 capitalize">
                          {message.brainUsed} brain
                        </span>
                      )}
                      {message.confidence !== undefined && (
                        <ConfidenceIndicator confidence={message.confidence} />
                      )}
                      {message.processingTimeMs !== undefined && message.processingTimeMs > 0 && (
                        <span className="text-[11px] text-white/30">
                          {message.processingTimeMs}ms
                        </span>
                      )}
                    </div>
                  )}
                </div>
              </div>
            ))}

            {isLoading && (
              <div className="flex justify-start animate-slide-in-assistant">
                <div>
                  <div className="flex items-center gap-2 mb-1.5">
                    <div className="w-5 h-5 rounded bg-gold/20 flex items-center justify-center">
                      <Brain className="w-3 h-3 text-gold" />
                    </div>
                    <span className="text-[11px] text-white/30 font-medium">AiGENT</span>
                  </div>
                  <div className="bg-white/[0.04] rounded-2xl rounded-bl-md px-4 py-3 border border-white/[0.06]">
                    <div className="flex gap-1.5 py-1">
                      <div className="typing-dot" />
                      <div className="typing-dot" />
                      <div className="typing-dot" />
                    </div>
                  </div>
                </div>
              </div>
            )}

            <div ref={messagesEndRef} />
          </div>
        )}
      </div>

      {/* Floating Pill Input Bar */}
      <div className="relative px-4 pb-4 pt-2">
        {/* Gradient fade from transparent to background */}
        <div className="absolute inset-x-0 -top-8 h-8 bg-gradient-to-t from-charcoal-dark to-transparent pointer-events-none" />

        <div className="max-w-3xl mx-auto">
          <div className="flex items-end gap-2 rounded-2xl bg-white/[0.04] border border-white/[0.08] backdrop-blur-sm p-2 focus-within:border-gold/30 transition-all">
            {/* Attachment icon (disabled, future use) */}
            <button
              disabled
              className="flex-shrink-0 w-9 h-9 rounded-xl flex items-center justify-center text-white/20 cursor-not-allowed"
              title="Attachments coming soon"
            >
              <Paperclip className="w-4.5 h-4.5" />
            </button>

            {/* Text input */}
            <div className="flex-1 relative">
              <textarea
                ref={inputRef}
                value={input}
                onChange={(e) => setInput(e.target.value)}
                onKeyDown={handleKeyDown}
                placeholder="Ask about Magari products, materials, design..."
                rows={1}
                className="w-full px-2 py-2 bg-transparent text-sm text-white placeholder:text-white/30 focus:outline-none resize-none min-h-[36px] max-h-[120px]"
                style={{ height: 'auto', overflow: 'hidden' }}
                onInput={(e) => {
                  const target = e.target as HTMLTextAreaElement;
                  target.style.height = 'auto';
                  target.style.height = Math.min(target.scrollHeight, 120) + 'px';
                }}
              />
            </div>

            {/* Character count */}
            {input.length > 0 && (
              <span className={`flex-shrink-0 text-[10px] mr-1 self-center ${input.length > 500 ? 'text-amber-400' : 'text-white/20'}`}>
                {input.length}
              </span>
            )}

            {/* Send button */}
            <button
              onClick={() => sendMessage()}
              disabled={!input.trim() || isLoading}
              className={`flex-shrink-0 w-9 h-9 rounded-xl flex items-center justify-center transition-all ${
                input.trim() && !isLoading
                  ? 'bg-gold text-charcoal-dark hover:bg-gold-light send-pulse'
                  : 'bg-white/[0.06] text-white/20 cursor-not-allowed'
              }`}
            >
              {isLoading ? (
                <Loader2 className="w-4.5 h-4.5 animate-spin" />
              ) : (
                <Send className="w-4.5 h-4.5" />
              )}
            </button>
          </div>

          <p className="text-center text-[10px] text-white/15 mt-2">
            Magari AiGENT v1.0 — Private On-Premises AI
          </p>
        </div>
      </div>

      {/* Image Lightbox */}
      <ImageLightbox
        image={lightboxImage}
        onClose={() => setLightboxImage(null)}
      />
    </div>
  );
}

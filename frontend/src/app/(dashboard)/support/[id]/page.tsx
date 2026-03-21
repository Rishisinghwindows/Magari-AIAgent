'use client';

import { useState, useEffect } from 'react';
import { useParams, useRouter } from 'next/navigation';
import { supportApi } from '@/lib/api';
import { useAuthStore } from '@/store/auth';
import {
  ArrowLeft,
  Send,
  Sparkles,
  AlertTriangle,
  UserPlus,
  CheckCircle,
  Clock,
  MessageSquare,
} from 'lucide-react';

const statusColors: Record<string, string> = {
  open: 'bg-green-500/20 text-green-400',
  in_progress: 'bg-blue-500/20 text-blue-400',
  waiting_customer: 'bg-yellow-500/20 text-yellow-400',
  escalated: 'bg-red-500/20 text-red-400',
  resolved: 'bg-emerald-500/20 text-emerald-400',
  closed: 'bg-gray-500/20 text-gray-400',
};

const priorityColors: Record<string, string> = {
  low: 'bg-gray-500/20 text-gray-400',
  medium: 'bg-blue-500/20 text-blue-400',
  high: 'bg-orange-500/20 text-orange-400',
  urgent: 'bg-red-500/20 text-red-400',
};

export default function TicketDetailPage() {
  const params = useParams();
  const router = useRouter();
  const { user } = useAuthStore();
  const [ticket, setTicket] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [replyContent, setReplyContent] = useState('');
  const [isInternal, setIsInternal] = useState(false);
  const [sending, setSending] = useState(false);
  const [aiSuggesting, setAiSuggesting] = useState(false);
  const [aiSuggestion, setAiSuggestion] = useState<any>(null);

  const fetchTicket = async () => {
    try {
      const res = await supportApi.getTicket(params.id as string);
      setTicket(res.data);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchTicket();
  }, [params.id]);

  const handleReply = async () => {
    if (!replyContent.trim()) return;
    setSending(true);
    try {
      await supportApi.addReply(params.id as string, {
        content: replyContent,
        is_internal_note: isInternal,
      });
      setReplyContent('');
      setAiSuggestion(null);
      fetchTicket();
    } catch (e) {
      console.error(e);
    } finally {
      setSending(false);
    }
  };

  const handleAiSuggest = async () => {
    setAiSuggesting(true);
    try {
      const res = await supportApi.aiSuggest(params.id as string);
      setAiSuggestion(res.data);
      if (res.data.suggestion) {
        setReplyContent(res.data.suggestion);
      }
    } catch (e) {
      console.error(e);
    } finally {
      setAiSuggesting(false);
    }
  };

  const handleEscalate = async () => {
    const reason = prompt('Escalation reason:');
    if (!reason) return;
    try {
      await supportApi.escalate(params.id as string, reason);
      fetchTicket();
    } catch (e) {
      console.error(e);
    }
  };

  const handleStatusChange = async (newStatus: string) => {
    try {
      await supportApi.updateTicket(params.id as string, { status: newStatus });
      fetchTicket();
    } catch (e) {
      console.error(e);
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-full">
        <div className="w-10 h-10 border-2 border-gold border-t-transparent rounded-full animate-spin" />
      </div>
    );
  }

  if (!ticket) {
    return (
      <div className="p-6 text-center text-white/50">Ticket not found</div>
    );
  }

  return (
    <div className="p-6 max-w-4xl mx-auto space-y-6 animate-fade-in-up">
      {/* Header */}
      <div className="flex items-center gap-3">
        <button onClick={() => router.push('/support')} className="p-2 hover:bg-white/5 rounded-lg transition-colors">
          <ArrowLeft className="w-5 h-5 text-white/60" />
        </button>
        <div className="flex-1">
          <div className="flex items-center gap-2 mb-1">
            <span className="text-xs text-white/40 font-mono">{ticket.ticket_number}</span>
            <span className={`px-2 py-0.5 rounded text-xs ${statusColors[ticket.status] || ''}`}>
              {ticket.status.replace('_', ' ')}
            </span>
            <span className={`px-2 py-0.5 rounded text-xs ${priorityColors[ticket.priority] || ''}`}>
              {ticket.priority}
            </span>
          </div>
          <h1 className="text-xl font-bold text-white">{ticket.subject}</h1>
        </div>
      </div>

      {/* Ticket Info */}
      <div className="magari-card p-4">
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-sm">
          <div>
            <span className="text-white/40 text-xs">Customer</span>
            <p className="text-white">{ticket.customer_name}</p>
          </div>
          <div>
            <span className="text-white/40 text-xs">Category</span>
            <p className="text-white capitalize">{ticket.category.replace('_', ' ')}</p>
          </div>
          <div>
            <span className="text-white/40 text-xs">Product</span>
            <p className="text-white">{ticket.product_name || '—'}</p>
          </div>
          <div>
            <span className="text-white/40 text-xs">Created</span>
            <p className="text-white">{new Date(ticket.created_at).toLocaleDateString()}</p>
          </div>
        </div>
        <div className="mt-3 pt-3 border-t border-white/10">
          <p className="text-sm text-white/70">{ticket.description}</p>
        </div>
      </div>

      {/* Actions */}
      <div className="flex flex-wrap gap-2">
        {ticket.status !== 'resolved' && ticket.status !== 'closed' && (
          <>
            <button
              onClick={() => handleStatusChange('resolved')}
              className="flex items-center gap-1.5 px-3 py-1.5 bg-emerald-500/20 text-emerald-400 rounded-lg text-sm hover:bg-emerald-500/30 transition-colors"
            >
              <CheckCircle className="w-4 h-4" /> Resolve
            </button>
            {ticket.status !== 'escalated' && (
              <button
                onClick={handleEscalate}
                className="flex items-center gap-1.5 px-3 py-1.5 bg-red-500/20 text-red-400 rounded-lg text-sm hover:bg-red-500/30 transition-colors"
              >
                <AlertTriangle className="w-4 h-4" /> Escalate
              </button>
            )}
          </>
        )}
        {ticket.status === 'resolved' && (
          <button
            onClick={() => handleStatusChange('closed')}
            className="flex items-center gap-1.5 px-3 py-1.5 bg-gray-500/20 text-gray-400 rounded-lg text-sm hover:bg-gray-500/30 transition-colors"
          >
            Close Ticket
          </button>
        )}
      </div>

      {/* Replies */}
      <div className="space-y-3">
        <h2 className="text-sm font-medium text-white/60 flex items-center gap-2">
          <MessageSquare className="w-4 h-4" />
          Replies ({ticket.replies?.length || 0})
        </h2>

        {ticket.replies?.map((reply: any) => (
          <div
            key={reply.id}
            className={`magari-card p-4 ${reply.is_internal_note ? 'border-yellow-500/30' : ''} ${reply.is_ai_generated ? 'border-gold/30' : ''}`}
          >
            <div className="flex items-center gap-2 mb-2">
              <span className="text-sm font-medium text-white">{reply.user_name || 'System'}</span>
              {reply.is_ai_generated && (
                <span className="px-1.5 py-0.5 bg-gold/20 text-gold text-xs rounded">AI</span>
              )}
              {reply.is_internal_note && (
                <span className="px-1.5 py-0.5 bg-yellow-500/20 text-yellow-400 text-xs rounded">Internal</span>
              )}
              <span className="text-xs text-white/30 ml-auto">
                {new Date(reply.created_at).toLocaleString()}
              </span>
            </div>
            <p className="text-sm text-white/80 whitespace-pre-wrap">{reply.content}</p>
          </div>
        ))}
      </div>

      {/* Reply Form */}
      {ticket.status !== 'closed' && (
        <div className="magari-card p-4 space-y-3">
          <div className="flex items-center gap-3">
            <button
              onClick={handleAiSuggest}
              disabled={aiSuggesting}
              className="flex items-center gap-1.5 px-3 py-1.5 bg-gold/20 text-gold rounded-lg text-sm hover:bg-gold/30 transition-colors disabled:opacity-50"
            >
              <Sparkles className="w-4 h-4" />
              {aiSuggesting ? 'Thinking...' : 'AI Suggest'}
            </button>
            <label className="flex items-center gap-2 text-sm text-white/50">
              <input
                type="checkbox"
                checked={isInternal}
                onChange={(e) => setIsInternal(e.target.checked)}
                className="rounded border-white/20"
              />
              Internal note
            </label>
          </div>

          {aiSuggestion?.citations?.length > 0 && (
            <div className="text-xs text-white/40 bg-white/5 rounded-lg p-2">
              Sources: {aiSuggestion.citations.map((c: any) => c.document_title).join(', ')}
            </div>
          )}

          <textarea
            rows={4}
            value={replyContent}
            onChange={(e) => setReplyContent(e.target.value)}
            placeholder="Type your reply..."
            className="w-full px-3 py-2 bg-white/5 border border-white/10 rounded-lg text-sm text-white placeholder:text-white/30 focus:outline-none focus:border-gold/50 resize-none"
          />
          <button
            onClick={handleReply}
            disabled={sending || !replyContent.trim()}
            className="flex items-center gap-2 px-4 py-2 bg-gold text-charcoal rounded-lg font-medium hover:bg-gold-light transition-colors disabled:opacity-50"
          >
            <Send className="w-4 h-4" />
            {sending ? 'Sending...' : 'Send Reply'}
          </button>
        </div>
      )}
    </div>
  );
}

'use client';

import { useState, useEffect } from 'react';
import { useParams, useRouter } from 'next/navigation';
import { leadsApi } from '@/lib/api';
import { useAuthStore } from '@/store/auth';
import {
  ArrowLeft,
  Send,
  Sparkles,
  UserPlus,
  ArrowRightLeft,
  Phone,
  Mail,
  MessageSquare,
  FileText,
} from 'lucide-react';

const statusColors: Record<string, string> = {
  new: 'bg-blue-500/20 text-blue-400',
  qualified: 'bg-cyan-500/20 text-cyan-400',
  contacted: 'bg-purple-500/20 text-purple-400',
  proposal_sent: 'bg-orange-500/20 text-orange-400',
  negotiation: 'bg-yellow-500/20 text-yellow-400',
  converted: 'bg-emerald-500/20 text-emerald-400',
  lost: 'bg-red-500/20 text-red-400',
};

const interactionIcons: Record<string, any> = {
  chat_message: MessageSquare,
  email: Mail,
  call: Phone,
  meeting: UserPlus,
  note: FileText,
  status_change: ArrowRightLeft,
  ai_scored: Sparkles,
};

export default function LeadDetailPage() {
  const params = useParams();
  const router = useRouter();
  const { user } = useAuthStore();
  const [lead, setLead] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [scoring, setScoring] = useState(false);
  const [converting, setConverting] = useState(false);
  const [interactionForm, setInteractionForm] = useState({ type: 'note', content: '' });
  const [addingInteraction, setAddingInteraction] = useState(false);

  const fetchLead = async () => {
    try {
      const res = await leadsApi.get(params.id as string);
      setLead(res.data);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchLead();
  }, [params.id]);

  const handleScore = async () => {
    setScoring(true);
    try {
      await leadsApi.score(params.id as string);
      fetchLead();
    } catch (e) {
      console.error(e);
    } finally {
      setScoring(false);
    }
  };

  const handleConvert = async () => {
    setConverting(true);
    try {
      const res = await leadsApi.convert(params.id as string);
      if (res.data.quote_id) {
        router.push(`/quotes/${res.data.quote_id}`);
      }
    } catch (e) {
      console.error(e);
    } finally {
      setConverting(false);
    }
  };

  const handleStatusChange = async (newStatus: string) => {
    try {
      await leadsApi.update(params.id as string, { status: newStatus });
      fetchLead();
    } catch (e) {
      console.error(e);
    }
  };

  const handleAddInteraction = async () => {
    if (!interactionForm.content.trim()) return;
    setAddingInteraction(true);
    try {
      await leadsApi.addInteraction(params.id as string, {
        interaction_type: interactionForm.type,
        content: interactionForm.content,
      });
      setInteractionForm({ type: 'note', content: '' });
      fetchLead();
    } catch (e) {
      console.error(e);
    } finally {
      setAddingInteraction(false);
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-full">
        <div className="w-10 h-10 border-2 border-gold border-t-transparent rounded-full animate-spin" />
      </div>
    );
  }

  if (!lead) return <div className="p-6 text-center text-white/50">Lead not found</div>;

  const scoreColor = lead.score >= 70 ? 'text-emerald-400' : lead.score >= 40 ? 'text-yellow-400' : 'text-gray-400';

  return (
    <div className="p-6 max-w-4xl mx-auto space-y-6 animate-fade-in-up">
      {/* Header */}
      <div className="flex items-center gap-3">
        <button onClick={() => router.push('/leads')} className="p-2 hover:bg-white/5 rounded-lg transition-colors">
          <ArrowLeft className="w-5 h-5 text-white/60" />
        </button>
        <div className="flex-1">
          <div className="flex items-center gap-2 mb-1">
            <span className="text-xs text-white/40 font-mono">{lead.lead_number}</span>
            <span className={`px-2 py-0.5 rounded text-xs ${statusColors[lead.status] || ''}`}>
              {lead.status.replace('_', ' ')}
            </span>
          </div>
          <h1 className="text-xl font-bold text-white">{lead.name}</h1>
        </div>
        <div className={`text-3xl font-bold ${scoreColor}`}>{lead.score}</div>
      </div>

      {/* Lead Info */}
      <div className="magari-card p-4">
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-sm">
          <div>
            <span className="text-white/40 text-xs">Email</span>
            <p className="text-white">{lead.email || '—'}</p>
          </div>
          <div>
            <span className="text-white/40 text-xs">Phone</span>
            <p className="text-white">{lead.phone || '—'}</p>
          </div>
          <div>
            <span className="text-white/40 text-xs">Company</span>
            <p className="text-white">{lead.company || '—'}</p>
          </div>
          <div>
            <span className="text-white/40 text-xs">Source</span>
            <p className="text-white capitalize">{lead.source}</p>
          </div>
          <div>
            <span className="text-white/40 text-xs">Budget</span>
            <p className="text-white">{lead.budget_range || '—'}</p>
          </div>
          <div>
            <span className="text-white/40 text-xs">Assigned To</span>
            <p className="text-white">{lead.assigned_to_name || 'Unassigned'}</p>
          </div>
          <div>
            <span className="text-white/40 text-xs">Created</span>
            <p className="text-white">{new Date(lead.created_at).toLocaleDateString()}</p>
          </div>
          <div>
            <span className="text-white/40 text-xs">Last Contact</span>
            <p className="text-white">{lead.last_contacted_at ? new Date(lead.last_contacted_at).toLocaleDateString() : '—'}</p>
          </div>
        </div>
        {lead.notes && (
          <div className="mt-3 pt-3 border-t border-white/10">
            <p className="text-sm text-white/70">{lead.notes}</p>
          </div>
        )}
      </div>

      {/* Score Breakdown */}
      {lead.score_breakdown && Object.keys(lead.score_breakdown).length > 0 && (
        <div className="magari-card p-4">
          <h2 className="text-xs text-white/40 uppercase mb-3">Score Breakdown</h2>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
            {Object.entries(lead.score_breakdown).map(([key, val]: [string, any]) => (
              <div key={key} className="text-center">
                <p className="text-lg font-bold text-gold">{val}/25</p>
                <p className="text-xs text-white/40 capitalize">{key.replace('_', ' ')}</p>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Actions */}
      <div className="flex flex-wrap gap-2">
        <button onClick={handleScore} disabled={scoring} className="flex items-center gap-1.5 px-3 py-1.5 bg-gold/20 text-gold rounded-lg text-sm hover:bg-gold/30 transition-colors disabled:opacity-50">
          <Sparkles className="w-4 h-4" /> {scoring ? 'Scoring...' : 'AI Re-Score'}
        </button>
        {lead.status !== 'converted' && lead.status !== 'lost' && (
          <>
            <select
              onChange={(e) => e.target.value && handleStatusChange(e.target.value)}
              defaultValue=""
              className="px-3 py-1.5 bg-white/5 border border-white/10 rounded-lg text-sm text-white focus:outline-none focus:border-gold/50"
            >
              <option value="" className="bg-charcoal">Move to...</option>
              <option value="qualified" className="bg-charcoal">Qualified</option>
              <option value="contacted" className="bg-charcoal">Contacted</option>
              <option value="proposal_sent" className="bg-charcoal">Proposal Sent</option>
              <option value="negotiation" className="bg-charcoal">Negotiation</option>
              <option value="lost" className="bg-charcoal">Lost</option>
            </select>
            <button onClick={handleConvert} disabled={converting} className="flex items-center gap-1.5 px-3 py-1.5 bg-emerald-500/20 text-emerald-400 rounded-lg text-sm hover:bg-emerald-500/30 transition-colors disabled:opacity-50">
              <ArrowRightLeft className="w-4 h-4" /> {converting ? 'Converting...' : 'Convert to Quote'}
            </button>
          </>
        )}
      </div>

      {/* Interactions */}
      <div className="space-y-3">
        <h2 className="text-sm font-medium text-white/60">Interactions ({lead.interactions?.length || 0})</h2>

        {/* Add Interaction */}
        <div className="magari-card p-4 space-y-3">
          <div className="flex gap-2">
            <select
              value={interactionForm.type}
              onChange={(e) => setInteractionForm({ ...interactionForm, type: e.target.value })}
              className="px-3 py-2 bg-white/5 border border-white/10 rounded-lg text-sm text-white focus:outline-none focus:border-gold/50"
            >
              <option value="note" className="bg-charcoal">Note</option>
              <option value="call" className="bg-charcoal">Call</option>
              <option value="email" className="bg-charcoal">Email</option>
              <option value="meeting" className="bg-charcoal">Meeting</option>
            </select>
            <input
              value={interactionForm.content}
              onChange={(e) => setInteractionForm({ ...interactionForm, content: e.target.value })}
              placeholder="Add a note..."
              className="flex-1 px-3 py-2 bg-white/5 border border-white/10 rounded-lg text-sm text-white placeholder:text-white/30 focus:outline-none focus:border-gold/50"
              onKeyDown={(e) => e.key === 'Enter' && handleAddInteraction()}
            />
            <button onClick={handleAddInteraction} disabled={addingInteraction || !interactionForm.content.trim()} className="px-3 py-2 bg-gold text-charcoal rounded-lg hover:bg-gold-light transition-colors disabled:opacity-50">
              <Send className="w-4 h-4" />
            </button>
          </div>
        </div>

        {/* Timeline */}
        {lead.interactions?.map((interaction: any) => {
          const Icon = interactionIcons[interaction.interaction_type] || FileText;
          return (
            <div key={interaction.id} className="magari-card p-4 flex gap-3">
              <div className="w-8 h-8 rounded-full bg-white/5 flex items-center justify-center shrink-0">
                <Icon className="w-4 h-4 text-white/40" />
              </div>
              <div className="flex-1 min-w-0">
                <div className="flex items-center gap-2 mb-1">
                  <span className="text-xs text-white/40 capitalize">{interaction.interaction_type.replace('_', ' ')}</span>
                  {interaction.performed_by_name && (
                    <span className="text-xs text-white/30">by {interaction.performed_by_name}</span>
                  )}
                  <span className="text-xs text-white/20 ml-auto">{new Date(interaction.created_at).toLocaleString()}</span>
                </div>
                <p className="text-sm text-white/80">{interaction.content}</p>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}

'use client';

import { useState, useEffect } from 'react';
import { useRouter } from 'next/navigation';
import { leadsApi } from '@/lib/api';
import {
  Users,
  Plus,
  Search,
  BarChart3,
  ChevronRight,
  X,
  TrendingUp,
} from 'lucide-react';

const statusTabs = [
  { key: '', label: 'All' },
  { key: 'new', label: 'New' },
  { key: 'qualified', label: 'Qualified' },
  { key: 'contacted', label: 'Contacted' },
  { key: 'proposal_sent', label: 'Proposal' },
  { key: 'negotiation', label: 'Negotiation' },
  { key: 'converted', label: 'Converted' },
  { key: 'lost', label: 'Lost' },
];

const statusColors: Record<string, string> = {
  new: 'bg-blue-500/20 text-blue-400',
  qualified: 'bg-cyan-500/20 text-cyan-400',
  contacted: 'bg-purple-500/20 text-purple-400',
  proposal_sent: 'bg-orange-500/20 text-orange-400',
  negotiation: 'bg-yellow-500/20 text-yellow-400',
  converted: 'bg-emerald-500/20 text-emerald-400',
  lost: 'bg-red-500/20 text-red-400',
};

const sourceLabels: Record<string, string> = {
  chat: 'Chat',
  manual: 'Manual',
  website: 'Website',
  referral: 'Referral',
  event: 'Event',
};

function ScoreBadge({ score }: { score: number }) {
  const color = score >= 70 ? 'text-emerald-400 bg-emerald-500/20' : score >= 40 ? 'text-yellow-400 bg-yellow-500/20' : 'text-gray-400 bg-gray-500/20';
  return (
    <span className={`px-2 py-0.5 rounded text-xs font-medium ${color}`}>{score}</span>
  );
}

export default function LeadsPage() {
  const router = useRouter();
  const [leads, setLeads] = useState<any[]>([]);
  const [stats, setStats] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [activeTab, setActiveTab] = useState('');
  const [search, setSearch] = useState('');
  const [showCreate, setShowCreate] = useState(false);
  const [creating, setCreating] = useState(false);
  const [form, setForm] = useState({
    name: '',
    email: '',
    phone: '',
    company: '',
    source: 'manual',
    budget_range: '',
    notes: '',
  });

  const fetchLeads = async () => {
    try {
      const params: any = { limit: 50 };
      if (activeTab) params.status = activeTab;
      if (search) params.search = search;
      const res = await leadsApi.list(params);
      setLeads(res.data.items);
    } catch (e) {
      console.error(e);
    }
  };

  const fetchStats = async () => {
    try {
      const res = await leadsApi.getStats();
      setStats(res.data);
    } catch (e) {
      console.error(e);
    }
  };

  useEffect(() => {
    Promise.all([fetchLeads(), fetchStats()]).finally(() => setLoading(false));
  }, [activeTab]);

  useEffect(() => {
    const timer = setTimeout(() => fetchLeads(), 300);
    return () => clearTimeout(timer);
  }, [search]);

  const handleCreate = async () => {
    setCreating(true);
    try {
      const res = await leadsApi.create(form);
      router.push(`/leads/${res.data.id}`);
    } catch (e) {
      console.error(e);
    } finally {
      setCreating(false);
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-full">
        <div className="w-10 h-10 border-2 border-gold border-t-transparent rounded-full animate-spin" />
      </div>
    );
  }

  return (
    <div className="p-6 max-w-7xl mx-auto space-y-6 animate-fade-in-up">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-white flex items-center gap-3">
            <Users className="w-7 h-7 text-gold" />
            Lead Pipeline
          </h1>
          <p className="text-sm text-white/50 mt-1">Track and manage sales leads</p>
        </div>
        <button onClick={() => setShowCreate(true)} className="flex items-center gap-2 px-4 py-2 bg-gold text-charcoal rounded-lg font-medium hover:bg-gold-light transition-colors">
          <Plus className="w-4 h-4" />
          New Lead
        </button>
      </div>

      {/* Stats */}
      {stats && (
        <div className="grid grid-cols-2 md:grid-cols-5 gap-4">
          <div className="magari-card p-4">
            <p className="text-xs text-white/50 uppercase">Total</p>
            <p className="text-2xl font-bold text-white mt-1">{stats.total_leads}</p>
          </div>
          <div className="magari-card p-4">
            <p className="text-xs text-white/50 uppercase">New</p>
            <p className="text-2xl font-bold text-blue-400 mt-1">{stats.new_leads}</p>
          </div>
          <div className="magari-card p-4">
            <p className="text-xs text-white/50 uppercase">Qualified</p>
            <p className="text-2xl font-bold text-cyan-400 mt-1">{stats.qualified_leads}</p>
          </div>
          <div className="magari-card p-4">
            <p className="text-xs text-white/50 uppercase">Converted</p>
            <p className="text-2xl font-bold text-emerald-400 mt-1">{stats.converted_leads}</p>
          </div>
          <div className="magari-card p-4">
            <p className="text-xs text-white/50 uppercase">Conversion Rate</p>
            <p className="text-2xl font-bold text-gold mt-1">{stats.conversion_rate}%</p>
          </div>
        </div>
      )}

      {/* Filters */}
      <div className="flex flex-col sm:flex-row gap-4">
        <div className="flex gap-2 overflow-x-auto">
          {statusTabs.map((tab) => (
            <button
              key={tab.key}
              onClick={() => setActiveTab(tab.key)}
              className={`px-3 py-1.5 rounded-lg text-sm whitespace-nowrap transition-colors ${
                activeTab === tab.key ? 'bg-gold/20 text-gold' : 'bg-white/5 text-white/60 hover:bg-white/10'
              }`}
            >
              {tab.label}
            </button>
          ))}
        </div>
        <div className="relative flex-1 max-w-xs">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-white/40" />
          <input
            type="text"
            placeholder="Search leads..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="w-full pl-10 pr-4 py-2 bg-white/5 border border-white/10 rounded-lg text-sm text-white placeholder:text-white/30 focus:outline-none focus:border-gold/50"
          />
        </div>
      </div>

      {/* Lead List */}
      <div className="space-y-3">
        {leads.length === 0 ? (
          <div className="magari-card p-12 text-center">
            <Users className="w-12 h-12 text-white/20 mx-auto mb-3" />
            <p className="text-white/50">No leads found</p>
          </div>
        ) : (
          leads.map((lead) => (
            <div
              key={lead.id}
              onClick={() => router.push(`/leads/${lead.id}`)}
              className="magari-card p-4 cursor-pointer hover:border-gold/30 transition-all group"
            >
              <div className="flex items-center justify-between gap-4">
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2 mb-1">
                    <span className="text-xs text-white/40 font-mono">{lead.lead_number}</span>
                    <span className={`px-2 py-0.5 rounded text-xs ${statusColors[lead.status] || ''}`}>
                      {lead.status.replace('_', ' ')}
                    </span>
                    <ScoreBadge score={lead.score} />
                  </div>
                  <h3 className="text-sm font-medium text-white">{lead.name}</h3>
                  <div className="flex items-center gap-3 mt-1 text-xs text-white/40">
                    {lead.company && <span>{lead.company}</span>}
                    <span>{sourceLabels[lead.source] || lead.source}</span>
                    {lead.budget_range && <span>{lead.budget_range}</span>}
                    <span>{lead.interaction_count} interactions</span>
                  </div>
                </div>
                {lead.assigned_to_name && (
                  <span className="text-xs text-white/30 shrink-0">{lead.assigned_to_name}</span>
                )}
                <ChevronRight className="w-5 h-5 text-white/20 group-hover:text-gold transition-colors shrink-0" />
              </div>
            </div>
          ))
        )}
      </div>

      {/* Create Modal */}
      {showCreate && (
        <div className="fixed inset-0 bg-black/60 backdrop-blur-sm z-50 flex items-center justify-center p-4">
          <div className="magari-card w-full max-w-lg max-h-[90vh] overflow-y-auto p-6">
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-lg font-semibold text-white">New Lead</h2>
              <button onClick={() => setShowCreate(false)} className="text-white/40 hover:text-white"><X className="w-5 h-5" /></button>
            </div>
            <div className="space-y-4">
              <div>
                <label className="text-xs text-white/50 block mb-1">Name *</label>
                <input value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} className="w-full px-3 py-2 bg-white/5 border border-white/10 rounded-lg text-sm text-white focus:outline-none focus:border-gold/50" />
              </div>
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="text-xs text-white/50 block mb-1">Email</label>
                  <input value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} className="w-full px-3 py-2 bg-white/5 border border-white/10 rounded-lg text-sm text-white focus:outline-none focus:border-gold/50" />
                </div>
                <div>
                  <label className="text-xs text-white/50 block mb-1">Phone</label>
                  <input value={form.phone} onChange={(e) => setForm({ ...form, phone: e.target.value })} className="w-full px-3 py-2 bg-white/5 border border-white/10 rounded-lg text-sm text-white focus:outline-none focus:border-gold/50" />
                </div>
              </div>
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="text-xs text-white/50 block mb-1">Company</label>
                  <input value={form.company} onChange={(e) => setForm({ ...form, company: e.target.value })} className="w-full px-3 py-2 bg-white/5 border border-white/10 rounded-lg text-sm text-white focus:outline-none focus:border-gold/50" />
                </div>
                <div>
                  <label className="text-xs text-white/50 block mb-1">Source</label>
                  <select value={form.source} onChange={(e) => setForm({ ...form, source: e.target.value })} className="w-full px-3 py-2 bg-white/5 border border-white/10 rounded-lg text-sm text-white focus:outline-none focus:border-gold/50">
                    {Object.entries(sourceLabels).map(([k, v]) => (
                      <option key={k} value={k} className="bg-charcoal">{v}</option>
                    ))}
                  </select>
                </div>
              </div>
              <div>
                <label className="text-xs text-white/50 block mb-1">Budget Range</label>
                <input value={form.budget_range} onChange={(e) => setForm({ ...form, budget_range: e.target.value })} placeholder="e.g., 5-10 lakhs" className="w-full px-3 py-2 bg-white/5 border border-white/10 rounded-lg text-sm text-white placeholder:text-white/30 focus:outline-none focus:border-gold/50" />
              </div>
              <div>
                <label className="text-xs text-white/50 block mb-1">Notes</label>
                <textarea rows={2} value={form.notes} onChange={(e) => setForm({ ...form, notes: e.target.value })} className="w-full px-3 py-2 bg-white/5 border border-white/10 rounded-lg text-sm text-white focus:outline-none focus:border-gold/50 resize-none" />
              </div>
              <button onClick={handleCreate} disabled={creating || !form.name} className="w-full py-2.5 bg-gold text-charcoal rounded-lg font-medium hover:bg-gold-light transition-colors disabled:opacity-50">
                {creating ? 'Creating...' : 'Create Lead'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

'use client';

import { useState, useEffect } from 'react';
import { useRouter } from 'next/navigation';
import { quotesApi } from '@/lib/api';
import {
  FileText,
  Plus,
  Search,
  Copy,
  Send,
  Sparkles,
  ChevronRight,
  X,
} from 'lucide-react';

const statusTabs = [
  { key: '', label: 'All' },
  { key: 'draft', label: 'Draft' },
  { key: 'sent', label: 'Sent' },
  { key: 'accepted', label: 'Accepted' },
  { key: 'rejected', label: 'Rejected' },
  { key: 'expired', label: 'Expired' },
];

const statusColors: Record<string, string> = {
  draft: 'bg-gray-500/20 text-gray-400',
  sent: 'bg-blue-500/20 text-blue-400',
  accepted: 'bg-emerald-500/20 text-emerald-400',
  rejected: 'bg-red-500/20 text-red-400',
  expired: 'bg-yellow-500/20 text-yellow-400',
};

export default function QuotesPage() {
  const router = useRouter();
  const [quotes, setQuotes] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [activeTab, setActiveTab] = useState('');
  const [search, setSearch] = useState('');
  const [showCreate, setShowCreate] = useState(false);
  const [showAiBuild, setShowAiBuild] = useState(false);
  const [creating, setCreating] = useState(false);
  const [form, setForm] = useState({
    title: '',
    customer_name: '',
    customer_email: '',
    customer_phone: '',
    notes: '',
  });
  const [aiForm, setAiForm] = useState({ description: '', customer_name: '', budget_hint: '' });

  const fetchQuotes = async () => {
    try {
      const params: any = { limit: 50 };
      if (activeTab) params.status = activeTab;
      if (search) params.search = search;
      const res = await quotesApi.list(params);
      setQuotes(res.data.items);
    } catch (e) {
      console.error(e);
    }
  };

  useEffect(() => {
    fetchQuotes().finally(() => setLoading(false));
  }, [activeTab]);

  useEffect(() => {
    const timer = setTimeout(() => fetchQuotes(), 300);
    return () => clearTimeout(timer);
  }, [search]);

  const handleCreate = async () => {
    setCreating(true);
    try {
      const res = await quotesApi.create({ ...form, line_items: [] });
      router.push(`/quotes/${res.data.id}`);
    } catch (e) {
      console.error(e);
    } finally {
      setCreating(false);
    }
  };

  const handleAiBuild = async () => {
    setCreating(true);
    try {
      const res = await quotesApi.aiBuild(aiForm);
      router.push(`/quotes/${res.data.id}`);
    } catch (e) {
      console.error(e);
    } finally {
      setCreating(false);
    }
  };

  const formatCurrency = (n: number) => {
    return new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR', maximumFractionDigits: 0 }).format(n);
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
            <FileText className="w-7 h-7 text-gold" />
            Quotes & BOQ
          </h1>
          <p className="text-sm text-white/50 mt-1">Manage quotations and bills of quantities</p>
        </div>
        <div className="flex gap-2">
          <button
            onClick={() => setShowAiBuild(true)}
            className="flex items-center gap-2 px-4 py-2 bg-gold/20 text-gold border border-gold/30 rounded-lg font-medium hover:bg-gold/30 transition-colors"
          >
            <Sparkles className="w-4 h-4" />
            AI Build
          </button>
          <button
            onClick={() => setShowCreate(true)}
            className="flex items-center gap-2 px-4 py-2 bg-gold text-charcoal rounded-lg font-medium hover:bg-gold-light transition-colors"
          >
            <Plus className="w-4 h-4" />
            New Quote
          </button>
        </div>
      </div>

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
            placeholder="Search quotes..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="w-full pl-10 pr-4 py-2 bg-white/5 border border-white/10 rounded-lg text-sm text-white placeholder:text-white/30 focus:outline-none focus:border-gold/50"
          />
        </div>
      </div>

      {/* Quote List */}
      <div className="space-y-3">
        {quotes.length === 0 ? (
          <div className="magari-card p-12 text-center">
            <FileText className="w-12 h-12 text-white/20 mx-auto mb-3" />
            <p className="text-white/50">No quotes found</p>
          </div>
        ) : (
          quotes.map((quote) => (
            <div
              key={quote.id}
              onClick={() => router.push(`/quotes/${quote.id}`)}
              className="magari-card p-4 cursor-pointer hover:border-gold/30 transition-all group"
            >
              <div className="flex items-center justify-between gap-4">
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2 mb-1">
                    <span className="text-xs text-white/40 font-mono">{quote.quote_number}</span>
                    <span className={`px-2 py-0.5 rounded text-xs ${statusColors[quote.status] || ''}`}>
                      {quote.status}
                    </span>
                  </div>
                  <h3 className="text-sm font-medium text-white truncate">{quote.title}</h3>
                  <div className="flex items-center gap-3 mt-1 text-xs text-white/40">
                    <span>{quote.customer_name}</span>
                    <span>{quote.item_count} items</span>
                    <span>{new Date(quote.created_at).toLocaleDateString()}</span>
                  </div>
                </div>
                <div className="text-right shrink-0">
                  <p className="text-lg font-semibold text-gold">{formatCurrency(quote.total_amount)}</p>
                  <p className="text-xs text-white/30">inc. {quote.tax_percent}% GST</p>
                </div>
                <ChevronRight className="w-5 h-5 text-white/20 group-hover:text-gold transition-colors shrink-0" />
              </div>
            </div>
          ))
        )}
      </div>

      {/* Create Modal */}
      {showCreate && (
        <div className="fixed inset-0 bg-black/60 backdrop-blur-sm z-50 flex items-center justify-center p-4">
          <div className="magari-card w-full max-w-lg p-6">
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-lg font-semibold text-white">New Quote</h2>
              <button onClick={() => setShowCreate(false)} className="text-white/40 hover:text-white"><X className="w-5 h-5" /></button>
            </div>
            <div className="space-y-4">
              <div>
                <label className="text-xs text-white/50 block mb-1">Title *</label>
                <input value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} className="w-full px-3 py-2 bg-white/5 border border-white/10 rounded-lg text-sm text-white focus:outline-none focus:border-gold/50" />
              </div>
              <div>
                <label className="text-xs text-white/50 block mb-1">Customer Name *</label>
                <input value={form.customer_name} onChange={(e) => setForm({ ...form, customer_name: e.target.value })} className="w-full px-3 py-2 bg-white/5 border border-white/10 rounded-lg text-sm text-white focus:outline-none focus:border-gold/50" />
              </div>
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="text-xs text-white/50 block mb-1">Email</label>
                  <input value={form.customer_email} onChange={(e) => setForm({ ...form, customer_email: e.target.value })} className="w-full px-3 py-2 bg-white/5 border border-white/10 rounded-lg text-sm text-white focus:outline-none focus:border-gold/50" />
                </div>
                <div>
                  <label className="text-xs text-white/50 block mb-1">Phone</label>
                  <input value={form.customer_phone} onChange={(e) => setForm({ ...form, customer_phone: e.target.value })} className="w-full px-3 py-2 bg-white/5 border border-white/10 rounded-lg text-sm text-white focus:outline-none focus:border-gold/50" />
                </div>
              </div>
              <div>
                <label className="text-xs text-white/50 block mb-1">Notes</label>
                <textarea rows={2} value={form.notes} onChange={(e) => setForm({ ...form, notes: e.target.value })} className="w-full px-3 py-2 bg-white/5 border border-white/10 rounded-lg text-sm text-white focus:outline-none focus:border-gold/50 resize-none" />
              </div>
              <button onClick={handleCreate} disabled={creating || !form.title || !form.customer_name} className="w-full py-2.5 bg-gold text-charcoal rounded-lg font-medium hover:bg-gold-light transition-colors disabled:opacity-50">
                {creating ? 'Creating...' : 'Create Quote'}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* AI Build Modal */}
      {showAiBuild && (
        <div className="fixed inset-0 bg-black/60 backdrop-blur-sm z-50 flex items-center justify-center p-4">
          <div className="magari-card w-full max-w-lg p-6">
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-lg font-semibold text-white flex items-center gap-2">
                <Sparkles className="w-5 h-5 text-gold" /> AI Quote Builder
              </h2>
              <button onClick={() => setShowAiBuild(false)} className="text-white/40 hover:text-white"><X className="w-5 h-5" /></button>
            </div>
            <div className="space-y-4">
              <div>
                <label className="text-xs text-white/50 block mb-1">Describe what the customer needs *</label>
                <textarea rows={4} value={aiForm.description} onChange={(e) => setAiForm({ ...aiForm, description: e.target.value })} placeholder="e.g., Modern office setup for 20 people with ergonomic chairs and collaborative tables..." className="w-full px-3 py-2 bg-white/5 border border-white/10 rounded-lg text-sm text-white placeholder:text-white/30 focus:outline-none focus:border-gold/50 resize-none" />
              </div>
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="text-xs text-white/50 block mb-1">Customer Name</label>
                  <input value={aiForm.customer_name} onChange={(e) => setAiForm({ ...aiForm, customer_name: e.target.value })} className="w-full px-3 py-2 bg-white/5 border border-white/10 rounded-lg text-sm text-white focus:outline-none focus:border-gold/50" />
                </div>
                <div>
                  <label className="text-xs text-white/50 block mb-1">Budget Hint</label>
                  <input value={aiForm.budget_hint} onChange={(e) => setAiForm({ ...aiForm, budget_hint: e.target.value })} placeholder="e.g., 5-10 lakhs" className="w-full px-3 py-2 bg-white/5 border border-white/10 rounded-lg text-sm text-white placeholder:text-white/30 focus:outline-none focus:border-gold/50" />
                </div>
              </div>
              <button onClick={handleAiBuild} disabled={creating || aiForm.description.length < 10} className="w-full py-2.5 bg-gold text-charcoal rounded-lg font-medium hover:bg-gold-light transition-colors disabled:opacity-50">
                {creating ? 'Building with AI...' : 'Generate Quote'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

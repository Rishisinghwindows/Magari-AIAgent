'use client';

import { useState, useEffect } from 'react';
import { useRouter } from 'next/navigation';
import { supportApi } from '@/lib/api';
import {
  Headphones,
  Plus,
  Search,
  AlertTriangle,
  Clock,
  CheckCircle,
  ChevronRight,
  X,
} from 'lucide-react';

const statusTabs = [
  { key: '', label: 'All' },
  { key: 'open', label: 'Open' },
  { key: 'in_progress', label: 'In Progress' },
  { key: 'escalated', label: 'Escalated' },
  { key: 'resolved', label: 'Resolved' },
  { key: 'closed', label: 'Closed' },
];

const priorityColors: Record<string, string> = {
  low: 'bg-gray-500/20 text-gray-400',
  medium: 'bg-blue-500/20 text-blue-400',
  high: 'bg-orange-500/20 text-orange-400',
  urgent: 'bg-red-500/20 text-red-400',
};

const statusColors: Record<string, string> = {
  open: 'bg-green-500/20 text-green-400',
  in_progress: 'bg-blue-500/20 text-blue-400',
  waiting_customer: 'bg-yellow-500/20 text-yellow-400',
  escalated: 'bg-red-500/20 text-red-400',
  resolved: 'bg-emerald-500/20 text-emerald-400',
  closed: 'bg-gray-500/20 text-gray-400',
};

const categoryLabels: Record<string, string> = {
  warranty: 'Warranty',
  installation: 'Installation',
  care_guidance: 'Care Guidance',
  repair: 'Repair',
  complaint: 'Complaint',
  general: 'General',
};

export default function SupportPage() {
  const router = useRouter();
  const [tickets, setTickets] = useState<any[]>([]);
  const [stats, setStats] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [activeTab, setActiveTab] = useState('');
  const [search, setSearch] = useState('');
  const [showCreate, setShowCreate] = useState(false);
  const [creating, setCreating] = useState(false);
  const [form, setForm] = useState({
    customer_name: '',
    customer_email: '',
    customer_phone: '',
    subject: '',
    description: '',
    category: 'general',
    priority: 'medium',
    product_name: '',
  });

  const fetchTickets = async () => {
    try {
      const params: any = { limit: 50 };
      if (activeTab) params.status = activeTab;
      if (search) params.search = search;
      const res = await supportApi.listTickets(params);
      setTickets(res.data.items);
    } catch (e) {
      console.error(e);
    }
  };

  const fetchStats = async () => {
    try {
      const res = await supportApi.getStats();
      setStats(res.data);
    } catch (e) {
      console.error(e);
    }
  };

  useEffect(() => {
    Promise.all([fetchTickets(), fetchStats()]).finally(() => setLoading(false));
  }, [activeTab]);

  useEffect(() => {
    const timer = setTimeout(() => fetchTickets(), 300);
    return () => clearTimeout(timer);
  }, [search]);

  const handleCreate = async () => {
    setCreating(true);
    try {
      await supportApi.createTicket(form);
      setShowCreate(false);
      setForm({ customer_name: '', customer_email: '', customer_phone: '', subject: '', description: '', category: 'general', priority: 'medium', product_name: '' });
      fetchTickets();
      fetchStats();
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
            <Headphones className="w-7 h-7 text-gold" />
            Support Tickets
          </h1>
          <p className="text-sm text-white/50 mt-1">After-sales support management</p>
        </div>
        <button
          onClick={() => setShowCreate(true)}
          className="flex items-center gap-2 px-4 py-2 bg-gold text-charcoal rounded-lg font-medium hover:bg-gold-light transition-colors"
        >
          <Plus className="w-4 h-4" />
          New Ticket
        </button>
      </div>

      {/* Stats Cards */}
      {stats && (
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          <div className="magari-card p-4">
            <p className="text-xs text-white/50 uppercase">Open</p>
            <p className="text-2xl font-bold text-green-400 mt-1">{stats.open_count}</p>
          </div>
          <div className="magari-card p-4">
            <p className="text-xs text-white/50 uppercase">In Progress</p>
            <p className="text-2xl font-bold text-blue-400 mt-1">{stats.in_progress_count}</p>
          </div>
          <div className="magari-card p-4">
            <p className="text-xs text-white/50 uppercase">Escalated</p>
            <p className="text-2xl font-bold text-red-400 mt-1">{stats.escalated_count}</p>
          </div>
          <div className="magari-card p-4">
            <p className="text-xs text-white/50 uppercase">Resolved Today</p>
            <p className="text-2xl font-bold text-emerald-400 mt-1">{stats.resolved_today}</p>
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
                activeTab === tab.key
                  ? 'bg-gold/20 text-gold'
                  : 'bg-white/5 text-white/60 hover:bg-white/10'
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
            placeholder="Search tickets..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="w-full pl-10 pr-4 py-2 bg-white/5 border border-white/10 rounded-lg text-sm text-white placeholder:text-white/30 focus:outline-none focus:border-gold/50"
          />
        </div>
      </div>

      {/* Ticket List */}
      <div className="space-y-3">
        {tickets.length === 0 ? (
          <div className="magari-card p-12 text-center">
            <Headphones className="w-12 h-12 text-white/20 mx-auto mb-3" />
            <p className="text-white/50">No tickets found</p>
          </div>
        ) : (
          tickets.map((ticket) => (
            <div
              key={ticket.id}
              onClick={() => router.push(`/support/${ticket.id}`)}
              className="magari-card p-4 cursor-pointer hover:border-gold/30 transition-all group"
            >
              <div className="flex items-start justify-between gap-4">
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2 mb-1">
                    <span className="text-xs text-white/40 font-mono">{ticket.ticket_number}</span>
                    <span className={`px-2 py-0.5 rounded text-xs ${statusColors[ticket.status] || ''}`}>
                      {ticket.status.replace('_', ' ')}
                    </span>
                    <span className={`px-2 py-0.5 rounded text-xs ${priorityColors[ticket.priority] || ''}`}>
                      {ticket.priority}
                    </span>
                  </div>
                  <h3 className="text-sm font-medium text-white truncate">{ticket.subject}</h3>
                  <div className="flex items-center gap-3 mt-1 text-xs text-white/40">
                    <span>{ticket.customer_name}</span>
                    <span>{categoryLabels[ticket.category] || ticket.category}</span>
                    {ticket.product_name && <span>{ticket.product_name}</span>}
                    <span>{ticket.reply_count} replies</span>
                  </div>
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
          <div className="magari-card w-full max-w-lg max-h-[90vh] overflow-y-auto p-6">
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-lg font-semibold text-white">New Support Ticket</h2>
              <button onClick={() => setShowCreate(false)} className="text-white/40 hover:text-white">
                <X className="w-5 h-5" />
              </button>
            </div>
            <div className="space-y-4">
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
                <label className="text-xs text-white/50 block mb-1">Subject *</label>
                <input value={form.subject} onChange={(e) => setForm({ ...form, subject: e.target.value })} className="w-full px-3 py-2 bg-white/5 border border-white/10 rounded-lg text-sm text-white focus:outline-none focus:border-gold/50" />
              </div>
              <div>
                <label className="text-xs text-white/50 block mb-1">Description *</label>
                <textarea rows={3} value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} className="w-full px-3 py-2 bg-white/5 border border-white/10 rounded-lg text-sm text-white focus:outline-none focus:border-gold/50 resize-none" />
              </div>
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="text-xs text-white/50 block mb-1">Category</label>
                  <select value={form.category} onChange={(e) => setForm({ ...form, category: e.target.value })} className="w-full px-3 py-2 bg-white/5 border border-white/10 rounded-lg text-sm text-white focus:outline-none focus:border-gold/50">
                    {Object.entries(categoryLabels).map(([k, v]) => (
                      <option key={k} value={k} className="bg-charcoal">{v}</option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="text-xs text-white/50 block mb-1">Priority</label>
                  <select value={form.priority} onChange={(e) => setForm({ ...form, priority: e.target.value })} className="w-full px-3 py-2 bg-white/5 border border-white/10 rounded-lg text-sm text-white focus:outline-none focus:border-gold/50">
                    <option value="low" className="bg-charcoal">Low</option>
                    <option value="medium" className="bg-charcoal">Medium</option>
                    <option value="high" className="bg-charcoal">High</option>
                    <option value="urgent" className="bg-charcoal">Urgent</option>
                  </select>
                </div>
              </div>
              <div>
                <label className="text-xs text-white/50 block mb-1">Product Name</label>
                <input value={form.product_name} onChange={(e) => setForm({ ...form, product_name: e.target.value })} className="w-full px-3 py-2 bg-white/5 border border-white/10 rounded-lg text-sm text-white focus:outline-none focus:border-gold/50" />
              </div>
              <button
                onClick={handleCreate}
                disabled={creating || !form.customer_name || !form.subject || !form.description}
                className="w-full py-2.5 bg-gold text-charcoal rounded-lg font-medium hover:bg-gold-light transition-colors disabled:opacity-50"
              >
                {creating ? 'Creating...' : 'Create Ticket'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

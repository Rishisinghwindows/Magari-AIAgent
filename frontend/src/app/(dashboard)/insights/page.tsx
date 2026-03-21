'use client';

import { useState, useEffect } from 'react';
import { analyticsAgentApi } from '@/lib/api';
import {
  Search,
  Sparkles,
  Pin,
  Trash2,
  Play,
  Clock,
  Table,
  BarChart3,
  Save,
  X,
} from 'lucide-react';

export default function InsightsPage() {
  const [query, setQuery] = useState('');
  const [result, setResult] = useState<any>(null);
  const [loading, setLoading] = useState(false);
  const [savedQueries, setSavedQueries] = useState<any[]>([]);
  const [loadingSaved, setLoadingSaved] = useState(true);
  const [showSave, setShowSave] = useState(false);
  const [saveForm, setSaveForm] = useState({ title: '', description: '' });
  const [activeTab, setActiveTab] = useState<'summary' | 'table' | 'chart'>('summary');

  const fetchSaved = async () => {
    try {
      const res = await analyticsAgentApi.listSaved();
      setSavedQueries(res.data.items);
    } catch (e) {
      console.error(e);
    } finally {
      setLoadingSaved(false);
    }
  };

  useEffect(() => {
    fetchSaved();
  }, []);

  const handleQuery = async () => {
    if (!query.trim()) return;
    setLoading(true);
    setResult(null);
    try {
      const res = await analyticsAgentApi.query(query);
      setResult(res.data);
      setActiveTab('summary');
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  const handleRunSaved = async (id: string) => {
    setLoading(true);
    setResult(null);
    try {
      const res = await analyticsAgentApi.runSaved(id);
      setResult(res.data);
      setActiveTab('summary');
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  const handleSave = async () => {
    if (!saveForm.title || !query) return;
    try {
      await analyticsAgentApi.save({
        title: saveForm.title,
        description: saveForm.description,
        natural_language_query: query,
        query_type: result?.query_type || 'summary',
      });
      setShowSave(false);
      setSaveForm({ title: '', description: '' });
      fetchSaved();
    } catch (e) {
      console.error(e);
    }
  };

  const handleDeleteSaved = async (id: string) => {
    try {
      await analyticsAgentApi.deleteSaved(id);
      fetchSaved();
    } catch (e) {
      console.error(e);
    }
  };

  return (
    <div className="p-6 max-w-6xl mx-auto space-y-6 animate-fade-in-up">
      {/* Header */}
      <div>
        <h1 className="text-2xl font-bold text-white flex items-center gap-3">
          <Search className="w-7 h-7 text-gold" />
          AI Insights
        </h1>
        <p className="text-sm text-white/50 mt-1">Ask questions about your data in natural language</p>
      </div>

      {/* Query Input */}
      <div className="magari-card p-4">
        <div className="flex gap-3">
          <div className="relative flex-1">
            <Sparkles className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gold" />
            <input
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              onKeyDown={(e) => e.key === 'Enter' && handleQuery()}
              placeholder="e.g., How many support tickets were opened this week?"
              className="w-full pl-10 pr-4 py-3 bg-white/5 border border-white/10 rounded-lg text-sm text-white placeholder:text-white/30 focus:outline-none focus:border-gold/50"
            />
          </div>
          <button
            onClick={handleQuery}
            disabled={loading || !query.trim()}
            className="px-6 py-3 bg-gold text-charcoal rounded-lg font-medium hover:bg-gold-light transition-colors disabled:opacity-50"
          >
            {loading ? 'Analyzing...' : 'Ask'}
          </button>
        </div>
        <div className="flex flex-wrap gap-2 mt-3">
          {['How many open tickets?', 'Top lead sources', 'Average quote value', 'Total leads this month'].map((example) => (
            <button
              key={example}
              onClick={() => { setQuery(example); }}
              className="px-2.5 py-1 bg-white/5 text-white/40 rounded text-xs hover:bg-white/10 hover:text-white/60 transition-colors"
            >
              {example}
            </button>
          ))}
        </div>
      </div>

      {/* Results */}
      {result && (
        <div className="magari-card overflow-hidden">
          {/* Tabs */}
          <div className="flex border-b border-white/10">
            <button
              onClick={() => setActiveTab('summary')}
              className={`px-4 py-3 text-sm transition-colors ${activeTab === 'summary' ? 'text-gold border-b-2 border-gold' : 'text-white/50 hover:text-white/70'}`}
            >
              Summary
            </button>
            {result.data_table && result.data_table.length > 0 && (
              <button
                onClick={() => setActiveTab('table')}
                className={`px-4 py-3 text-sm transition-colors flex items-center gap-1.5 ${activeTab === 'table' ? 'text-gold border-b-2 border-gold' : 'text-white/50 hover:text-white/70'}`}
              >
                <Table className="w-3.5 h-3.5" /> Table
              </button>
            )}
            {result.chart_config && (
              <button
                onClick={() => setActiveTab('chart')}
                className={`px-4 py-3 text-sm transition-colors flex items-center gap-1.5 ${activeTab === 'chart' ? 'text-gold border-b-2 border-gold' : 'text-white/50 hover:text-white/70'}`}
              >
                <BarChart3 className="w-3.5 h-3.5" /> Chart
              </button>
            )}
            <div className="ml-auto flex items-center gap-2 px-4">
              <span className="text-xs text-white/30">{result.processing_time_ms}ms</span>
              <button
                onClick={() => setShowSave(true)}
                className="p-1.5 text-white/30 hover:text-gold transition-colors"
                title="Save query"
              >
                <Save className="w-4 h-4" />
              </button>
            </div>
          </div>

          {/* Content */}
          <div className="p-4">
            {activeTab === 'summary' && (
              <p className="text-sm text-white/80 leading-relaxed">{result.summary}</p>
            )}

            {activeTab === 'table' && result.data_table && (
              <div className="overflow-x-auto">
                <table className="w-full text-sm">
                  <thead>
                    <tr className="border-b border-white/10">
                      {Object.keys(result.data_table[0] || {}).map((key) => (
                        <th key={key} className="text-left px-3 py-2 text-xs text-white/40 font-medium">{key}</th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {result.data_table.map((row: any, i: number) => (
                      <tr key={i} className="border-b border-white/5 hover:bg-white/5">
                        {Object.values(row).map((val: any, j: number) => (
                          <td key={j} className="px-3 py-2 text-white/70">{String(val)}</td>
                        ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}

            {activeTab === 'chart' && result.chart_config && (
              <div className="space-y-2">
                {result.chart_config.labels?.map((label: string, i: number) => {
                  const maxVal = Math.max(...(result.chart_config.values || [1]));
                  const val = result.chart_config.values?.[i] || 0;
                  const pct = maxVal > 0 ? (val / maxVal) * 100 : 0;
                  return (
                    <div key={i} className="flex items-center gap-3">
                      <span className="text-xs text-white/50 w-32 truncate text-right">{label}</span>
                      <div className="flex-1 bg-white/5 rounded-full h-6 overflow-hidden">
                        <div className="h-full bg-gold/60 rounded-full flex items-center justify-end pr-2 transition-all" style={{ width: `${Math.max(pct, 5)}%` }}>
                          <span className="text-xs text-white font-medium">{val}</span>
                        </div>
                      </div>
                    </div>
                  );
                })}
              </div>
            )}
          </div>

          {result.tables_queried?.length > 0 && (
            <div className="px-4 pb-3 text-xs text-white/20">
              Tables: {result.tables_queried.join(', ')}
            </div>
          )}
        </div>
      )}

      {/* Saved Queries */}
      <div className="space-y-3">
        <h2 className="text-sm font-medium text-white/60">Saved Queries</h2>
        {savedQueries.length === 0 ? (
          <p className="text-xs text-white/30">No saved queries yet. Run a query and save it for quick access.</p>
        ) : (
          savedQueries.map((sq) => (
            <div key={sq.id} className="magari-card p-3 flex items-center gap-3">
              {sq.is_pinned && <Pin className="w-3.5 h-3.5 text-gold shrink-0" />}
              <div className="flex-1 min-w-0">
                <p className="text-sm text-white font-medium truncate">{sq.title}</p>
                <p className="text-xs text-white/40 truncate">{sq.natural_language_query}</p>
              </div>
              <button onClick={() => { setQuery(sq.natural_language_query); handleRunSaved(sq.id); }} className="p-1.5 text-white/30 hover:text-gold transition-colors">
                <Play className="w-4 h-4" />
              </button>
              <button onClick={() => handleDeleteSaved(sq.id)} className="p-1.5 text-white/30 hover:text-red-400 transition-colors">
                <Trash2 className="w-4 h-4" />
              </button>
            </div>
          ))
        )}
      </div>

      {/* Save Modal */}
      {showSave && (
        <div className="fixed inset-0 bg-black/60 backdrop-blur-sm z-50 flex items-center justify-center p-4">
          <div className="magari-card w-full max-w-md p-6">
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-lg font-semibold text-white">Save Query</h2>
              <button onClick={() => setShowSave(false)} className="text-white/40 hover:text-white"><X className="w-5 h-5" /></button>
            </div>
            <div className="space-y-4">
              <div>
                <label className="text-xs text-white/50 block mb-1">Title *</label>
                <input value={saveForm.title} onChange={(e) => setSaveForm({ ...saveForm, title: e.target.value })} className="w-full px-3 py-2 bg-white/5 border border-white/10 rounded-lg text-sm text-white focus:outline-none focus:border-gold/50" />
              </div>
              <div>
                <label className="text-xs text-white/50 block mb-1">Description</label>
                <input value={saveForm.description} onChange={(e) => setSaveForm({ ...saveForm, description: e.target.value })} className="w-full px-3 py-2 bg-white/5 border border-white/10 rounded-lg text-sm text-white focus:outline-none focus:border-gold/50" />
              </div>
              <div className="bg-white/5 rounded-lg p-2 text-xs text-white/40">
                Query: {query}
              </div>
              <button onClick={handleSave} disabled={!saveForm.title} className="w-full py-2.5 bg-gold text-charcoal rounded-lg font-medium hover:bg-gold-light transition-colors disabled:opacity-50">
                Save
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

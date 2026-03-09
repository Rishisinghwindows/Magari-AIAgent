'use client';

import { useState, useEffect } from 'react';
import { useAuthStore } from '@/store/auth';
import { apiSourcesApi } from '@/lib/api';
import { ApiSource } from '@/types';
import { Plus, Pencil, Trash2, TestTube, Loader2, Globe, X } from 'lucide-react';

interface ApiFormData {
  name: string;
  description: string;
  base_url: string;
  method: string;
  headers: { key: string; value: string }[];
  query_template: string;
  timeout_seconds: number;
}

const emptyForm: ApiFormData = {
  name: '',
  description: '',
  base_url: '',
  method: 'GET',
  headers: [],
  query_template: '',
  timeout_seconds: 10,
};

export default function SettingsPage() {
  const { user } = useAuthStore();
  const isAdmin = user?.role === 'admin' || user?.role === 'super_admin';

  // API Sources state
  const [apiSources, setApiSources] = useState<ApiSource[]>([]);
  const [loading, setLoading] = useState(false);
  const [showForm, setShowForm] = useState(false);
  const [editingId, setEditingId] = useState<string | null>(null);
  const [form, setForm] = useState<ApiFormData>(emptyForm);
  const [saving, setSaving] = useState(false);
  const [testResult, setTestResult] = useState<{ id: string; data: any } | null>(null);
  const [testing, setTesting] = useState<string | null>(null);
  const [testQuery, setTestQuery] = useState('');
  const [deleteConfirm, setDeleteConfirm] = useState<string | null>(null);

  useEffect(() => {
    if (isAdmin) fetchApiSources();
  }, [isAdmin]);

  const fetchApiSources = async () => {
    setLoading(true);
    try {
      const res = await apiSourcesApi.list(false);
      setApiSources(res.data);
    } catch {}
    setLoading(false);
  };

  const openCreateForm = () => {
    setForm(emptyForm);
    setEditingId(null);
    setShowForm(true);
  };

  const openEditForm = (src: ApiSource) => {
    setForm({
      name: src.name,
      description: src.description || '',
      base_url: src.base_url,
      method: src.method,
      headers: src.headers
        ? Object.entries(src.headers).map(([key, value]) => ({ key, value }))
        : [],
      query_template: src.query_template || '',
      timeout_seconds: src.timeout_seconds,
    });
    setEditingId(src.id);
    setShowForm(true);
  };

  const handleSave = async () => {
    setSaving(true);
    try {
      const headersObj: Record<string, string> = {};
      form.headers.forEach((h) => {
        if (h.key.trim()) headersObj[h.key.trim()] = h.value;
      });

      const payload = {
        name: form.name,
        description: form.description || undefined,
        base_url: form.base_url,
        method: form.method,
        headers: Object.keys(headersObj).length > 0 ? headersObj : undefined,
        query_template: form.query_template || undefined,
        timeout_seconds: form.timeout_seconds,
      };

      if (editingId) {
        await apiSourcesApi.update(editingId, payload);
      } else {
        await apiSourcesApi.create(payload);
      }

      setShowForm(false);
      setEditingId(null);
      await fetchApiSources();
    } catch (err: any) {
      alert(err.response?.data?.detail || 'Failed to save API source');
    }
    setSaving(false);
  };

  const handleDelete = async (id: string) => {
    try {
      await apiSourcesApi.delete(id);
      setDeleteConfirm(null);
      await fetchApiSources();
    } catch {
      alert('Failed to delete API source');
    }
  };

  const handleTest = async (id: string) => {
    if (!testQuery.trim()) return;
    setTesting(id);
    setTestResult(null);
    try {
      const res = await apiSourcesApi.test(id, testQuery);
      setTestResult({ id, data: res.data });
    } catch (err: any) {
      setTestResult({ id, data: { success: false, error: err.message } });
    }
    setTesting(null);
  };

  const addHeader = () => {
    setForm((f) => ({ ...f, headers: [...f.headers, { key: '', value: '' }] }));
  };

  const removeHeader = (index: number) => {
    setForm((f) => ({ ...f, headers: f.headers.filter((_, i) => i !== index) }));
  };

  const updateHeader = (index: number, field: 'key' | 'value', val: string) => {
    setForm((f) => ({
      ...f,
      headers: f.headers.map((h, i) => (i === index ? { ...h, [field]: val } : h)),
    }));
  };

  return (
    <div className="p-6 max-w-3xl">
      <h1 className="text-2xl font-semibold mb-6">Settings</h1>

      {/* Profile */}
      <div className="magari-card p-6 space-y-4">
        <h2 className="font-semibold text-lg">Profile</h2>
        <div className="grid grid-cols-2 gap-4 text-sm">
          <div>
            <p className="text-muted-foreground">Name</p>
            <p className="font-medium">{user?.full_name}</p>
          </div>
          <div>
            <p className="text-muted-foreground">Email</p>
            <p className="font-medium">{user?.email}</p>
          </div>
          <div>
            <p className="text-muted-foreground">Role</p>
            <p className="font-medium capitalize">{user?.role.replace('_', ' ')}</p>
          </div>
          <div>
            <p className="text-muted-foreground">Department</p>
            <p className="font-medium">{user?.department || '-'}</p>
          </div>
        </div>
      </div>

      {user?.access_brains && (
        <div className="magari-card p-6 mt-4">
          <h2 className="font-semibold text-lg mb-3">Knowledge Access</h2>
          <div className="flex flex-wrap gap-2">
            {user.access_brains.map((brain) => (
              <span key={brain} className="px-3 py-1 rounded-full text-sm bg-gold/10 text-gold border border-gold/20 capitalize">
                {brain}
              </span>
            ))}
          </div>
        </div>
      )}

      {/* API Sources Management — Admin only */}
      {isAdmin && (
        <div className="magari-card p-6 mt-4">
          <div className="flex items-center justify-between mb-4">
            <div className="flex items-center gap-2">
              <Globe className="w-5 h-5 text-gold" />
              <h2 className="font-semibold text-lg">API Sources</h2>
            </div>
            <button
              onClick={openCreateForm}
              className="flex items-center gap-1.5 px-3 py-1.5 text-sm bg-gold text-charcoal-dark font-medium rounded-lg hover:bg-gold-light transition-colors"
            >
              <Plus className="w-4 h-4" />
              Add API
            </button>
          </div>

          {loading ? (
            <div className="flex items-center justify-center py-8">
              <Loader2 className="w-5 h-5 animate-spin text-white/40" />
            </div>
          ) : apiSources.length === 0 ? (
            <p className="text-sm text-muted-foreground text-center py-8">
              No API sources registered yet. Add one to let the agent fetch live data.
            </p>
          ) : (
            <div className="space-y-3">
              {apiSources.map((src) => (
                <div key={src.id} className="border border-white/[0.06] rounded-lg p-4">
                  <div className="flex items-start justify-between">
                    <div>
                      <div className="flex items-center gap-2">
                        <span className="font-medium text-sm">{src.name}</span>
                        <span className={`text-[10px] px-1.5 py-0.5 rounded ${src.is_active ? 'bg-green-500/10 text-green-400' : 'bg-red-500/10 text-red-400'}`}>
                          {src.is_active ? 'Active' : 'Inactive'}
                        </span>
                        <span className="text-[10px] px-1.5 py-0.5 rounded bg-white/5 text-white/40 font-mono">
                          {src.method}
                        </span>
                      </div>
                      <p className="text-xs text-muted-foreground mt-1">{src.description}</p>
                      <p className="text-[11px] text-white/30 font-mono mt-1 break-all">{src.base_url}</p>
                    </div>
                    <div className="flex items-center gap-1">
                      <button
                        onClick={() => openEditForm(src)}
                        className="p-1.5 rounded-md hover:bg-white/5 text-white/40 hover:text-white transition-colors"
                        title="Edit"
                      >
                        <Pencil className="w-3.5 h-3.5" />
                      </button>
                      <button
                        onClick={() => setDeleteConfirm(src.id)}
                        className="p-1.5 rounded-md hover:bg-red-500/10 text-white/40 hover:text-red-400 transition-colors"
                        title="Delete"
                      >
                        <Trash2 className="w-3.5 h-3.5" />
                      </button>
                    </div>
                  </div>

                  {/* Delete confirmation */}
                  {deleteConfirm === src.id && (
                    <div className="mt-3 p-3 bg-red-500/5 border border-red-500/20 rounded-lg flex items-center justify-between">
                      <span className="text-xs text-red-400">Delete this API source?</span>
                      <div className="flex gap-2">
                        <button onClick={() => setDeleteConfirm(null)} className="text-xs px-2 py-1 rounded bg-white/5 hover:bg-white/10 transition-colors">
                          Cancel
                        </button>
                        <button onClick={() => handleDelete(src.id)} className="text-xs px-2 py-1 rounded bg-red-500/20 text-red-400 hover:bg-red-500/30 transition-colors">
                          Delete
                        </button>
                      </div>
                    </div>
                  )}

                  {/* Test section */}
                  <div className="mt-3 flex items-center gap-2">
                    <input
                      type="text"
                      placeholder="Test query..."
                      value={testResult?.id === src.id ? testQuery : testQuery}
                      onChange={(e) => setTestQuery(e.target.value)}
                      onFocus={() => setTestResult(null)}
                      className="flex-1 text-xs px-3 py-1.5 rounded-md bg-white/[0.03] border border-white/[0.06] text-white placeholder:text-white/20 focus:outline-none focus:border-gold/30"
                    />
                    <button
                      onClick={() => handleTest(src.id)}
                      disabled={testing === src.id || !testQuery.trim()}
                      className="flex items-center gap-1 text-xs px-3 py-1.5 rounded-md bg-white/5 hover:bg-white/10 text-white/60 hover:text-white transition-colors disabled:opacity-50"
                    >
                      {testing === src.id ? (
                        <Loader2 className="w-3 h-3 animate-spin" />
                      ) : (
                        <TestTube className="w-3 h-3" />
                      )}
                      Test
                    </button>
                  </div>

                  {testResult?.id === src.id && (
                    <div className="mt-2 p-3 rounded-md bg-white/[0.02] border border-white/[0.06] max-h-48 overflow-auto">
                      <div className="flex items-center gap-2 mb-1">
                        <span className={`text-[10px] font-medium ${testResult.data.success ? 'text-green-400' : 'text-red-400'}`}>
                          {testResult.data.success ? 'SUCCESS' : 'FAILED'}
                        </span>
                        {testResult.data.status_code && (
                          <span className="text-[10px] text-white/30">HTTP {testResult.data.status_code}</span>
                        )}
                        {testResult.data.elapsed_ms && (
                          <span className="text-[10px] text-white/30">{testResult.data.elapsed_ms}ms</span>
                        )}
                      </div>
                      {testResult.data.error && (
                        <p className="text-xs text-red-400">{testResult.data.error}</p>
                      )}
                      {testResult.data.response_data && (
                        <pre className="text-[11px] text-white/50 whitespace-pre-wrap break-all font-mono">
                          {typeof testResult.data.response_data === 'string'
                            ? testResult.data.response_data
                            : JSON.stringify(testResult.data.response_data, null, 2)}
                        </pre>
                      )}
                    </div>
                  )}
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Add/Edit API Source Modal */}
      {showForm && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm">
          <div className="bg-graphite border border-white/10 rounded-xl shadow-2xl w-full max-w-lg mx-4 max-h-[90vh] overflow-y-auto">
            <div className="flex items-center justify-between p-4 border-b border-white/[0.06]">
              <h3 className="font-semibold">
                {editingId ? 'Edit API Source' : 'Add API Source'}
              </h3>
              <button onClick={() => setShowForm(false)} className="p-1 rounded-md hover:bg-white/5">
                <X className="w-4 h-4 text-white/40" />
              </button>
            </div>

            <div className="p-4 space-y-4">
              {/* Name */}
              <div>
                <label className="text-xs text-white/50 mb-1 block">Name *</label>
                <input
                  type="text"
                  value={form.name}
                  onChange={(e) => setForm((f) => ({ ...f, name: e.target.value }))}
                  placeholder="e.g. Order Status"
                  className="w-full text-sm px-3 py-2 rounded-lg bg-white/[0.03] border border-white/[0.08] text-white placeholder:text-white/20 focus:outline-none focus:border-gold/30"
                />
              </div>

              {/* Description */}
              <div>
                <label className="text-xs text-white/50 mb-1 block">Description</label>
                <input
                  type="text"
                  value={form.description}
                  onChange={(e) => setForm((f) => ({ ...f, description: e.target.value }))}
                  placeholder="e.g. Check order status from ERP system"
                  className="w-full text-sm px-3 py-2 rounded-lg bg-white/[0.03] border border-white/[0.08] text-white placeholder:text-white/20 focus:outline-none focus:border-gold/30"
                />
              </div>

              {/* URL + Method */}
              <div className="flex gap-3">
                <div className="flex-1">
                  <label className="text-xs text-white/50 mb-1 block">Base URL *</label>
                  <input
                    type="text"
                    value={form.base_url}
                    onChange={(e) => setForm((f) => ({ ...f, base_url: e.target.value }))}
                    placeholder="https://api.example.com/endpoint"
                    className="w-full text-sm px-3 py-2 rounded-lg bg-white/[0.03] border border-white/[0.08] text-white placeholder:text-white/20 focus:outline-none focus:border-gold/30 font-mono"
                  />
                </div>
                <div className="w-24">
                  <label className="text-xs text-white/50 mb-1 block">Method</label>
                  <select
                    value={form.method}
                    onChange={(e) => setForm((f) => ({ ...f, method: e.target.value }))}
                    className="w-full text-sm px-3 py-2 rounded-lg bg-white/[0.03] border border-white/[0.08] text-white focus:outline-none focus:border-gold/30"
                  >
                    <option value="GET">GET</option>
                    <option value="POST">POST</option>
                  </select>
                </div>
              </div>

              {/* Query Template */}
              <div>
                <label className="text-xs text-white/50 mb-1 block">
                  Query Template <span className="text-white/30">(optional, use {'{query}'} as placeholder)</span>
                </label>
                <input
                  type="text"
                  value={form.query_template}
                  onChange={(e) => setForm((f) => ({ ...f, query_template: e.target.value }))}
                  placeholder='/orders/{query} or {"search": "{query}"}'
                  className="w-full text-sm px-3 py-2 rounded-lg bg-white/[0.03] border border-white/[0.08] text-white placeholder:text-white/20 focus:outline-none focus:border-gold/30 font-mono"
                />
              </div>

              {/* Timeout */}
              <div>
                <label className="text-xs text-white/50 mb-1 block">Timeout (seconds)</label>
                <input
                  type="number"
                  min={1}
                  max={120}
                  value={form.timeout_seconds}
                  onChange={(e) => setForm((f) => ({ ...f, timeout_seconds: parseInt(e.target.value) || 10 }))}
                  className="w-24 text-sm px-3 py-2 rounded-lg bg-white/[0.03] border border-white/[0.08] text-white focus:outline-none focus:border-gold/30"
                />
              </div>

              {/* Headers */}
              <div>
                <div className="flex items-center justify-between mb-2">
                  <label className="text-xs text-white/50">Headers</label>
                  <button onClick={addHeader} className="text-xs text-gold hover:text-gold-light transition-colors">
                    + Add Header
                  </button>
                </div>
                {form.headers.map((h, i) => (
                  <div key={i} className="flex gap-2 mb-2">
                    <input
                      type="text"
                      value={h.key}
                      onChange={(e) => updateHeader(i, 'key', e.target.value)}
                      placeholder="Header name"
                      className="flex-1 text-sm px-3 py-1.5 rounded-lg bg-white/[0.03] border border-white/[0.08] text-white placeholder:text-white/20 focus:outline-none focus:border-gold/30 font-mono"
                    />
                    <input
                      type="text"
                      value={h.value}
                      onChange={(e) => updateHeader(i, 'value', e.target.value)}
                      placeholder="Value"
                      className="flex-1 text-sm px-3 py-1.5 rounded-lg bg-white/[0.03] border border-white/[0.08] text-white placeholder:text-white/20 focus:outline-none focus:border-gold/30 font-mono"
                    />
                    <button onClick={() => removeHeader(i)} className="p-1.5 text-white/30 hover:text-red-400">
                      <X className="w-3.5 h-3.5" />
                    </button>
                  </div>
                ))}
              </div>
            </div>

            {/* Actions */}
            <div className="flex items-center justify-end gap-3 p-4 border-t border-white/[0.06]">
              <button
                onClick={() => setShowForm(false)}
                className="text-sm px-4 py-2 rounded-lg bg-white/5 hover:bg-white/10 text-white/60 transition-colors"
              >
                Cancel
              </button>
              <button
                onClick={handleSave}
                disabled={saving || !form.name.trim() || !form.base_url.trim()}
                className="flex items-center gap-1.5 text-sm px-4 py-2 rounded-lg bg-gold text-charcoal-dark font-medium hover:bg-gold-light transition-colors disabled:opacity-50"
              >
                {saving && <Loader2 className="w-3.5 h-3.5 animate-spin" />}
                {editingId ? 'Update' : 'Create'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

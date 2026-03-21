'use client';

import { useState, useEffect } from 'react';
import { useParams, useRouter } from 'next/navigation';
import { quotesApi } from '@/lib/api';
import {
  ArrowLeft,
  Plus,
  Trash2,
  Send,
  Copy,
  Save,
  X,
} from 'lucide-react';

const statusColors: Record<string, string> = {
  draft: 'bg-gray-500/20 text-gray-400',
  sent: 'bg-blue-500/20 text-blue-400',
  accepted: 'bg-emerald-500/20 text-emerald-400',
  rejected: 'bg-red-500/20 text-red-400',
  expired: 'bg-yellow-500/20 text-yellow-400',
};

export default function QuoteDetailPage() {
  const params = useParams();
  const router = useRouter();
  const [quote, setQuote] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [showAddItem, setShowAddItem] = useState(false);
  const [saving, setSaving] = useState(false);
  const [itemForm, setItemForm] = useState({
    product_name: '',
    description: '',
    dimensions: '',
    material: '',
    quantity: 1,
    unit_price: 0,
  });

  const fetchQuote = async () => {
    try {
      const res = await quotesApi.get(params.id as string);
      setQuote(res.data);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchQuote();
  }, [params.id]);

  const formatCurrency = (n: number) =>
    new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR', maximumFractionDigits: 0 }).format(n);

  const handleAddItem = async () => {
    setSaving(true);
    try {
      await quotesApi.addLineItem(params.id as string, itemForm);
      setShowAddItem(false);
      setItemForm({ product_name: '', description: '', dimensions: '', material: '', quantity: 1, unit_price: 0 });
      fetchQuote();
    } catch (e) {
      console.error(e);
    } finally {
      setSaving(false);
    }
  };

  const handleRemoveItem = async (itemId: string) => {
    try {
      await quotesApi.removeLineItem(params.id as string, itemId);
      fetchQuote();
    } catch (e) {
      console.error(e);
    }
  };

  const handleSend = async () => {
    try {
      await quotesApi.send(params.id as string);
      fetchQuote();
    } catch (e) {
      console.error(e);
    }
  };

  const handleDuplicate = async () => {
    try {
      const res = await quotesApi.duplicate(params.id as string);
      router.push(`/quotes/${res.data.id}`);
    } catch (e) {
      console.error(e);
    }
  };

  const handleUpdateFinancials = async (field: string, value: number) => {
    try {
      await quotesApi.update(params.id as string, { [field]: value });
      fetchQuote();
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

  if (!quote) {
    return <div className="p-6 text-center text-white/50">Quote not found</div>;
  }

  return (
    <div className="p-6 max-w-5xl mx-auto space-y-6 animate-fade-in-up">
      {/* Header */}
      <div className="flex items-center gap-3">
        <button onClick={() => router.push('/quotes')} className="p-2 hover:bg-white/5 rounded-lg transition-colors">
          <ArrowLeft className="w-5 h-5 text-white/60" />
        </button>
        <div className="flex-1">
          <div className="flex items-center gap-2 mb-1">
            <span className="text-xs text-white/40 font-mono">{quote.quote_number}</span>
            <span className={`px-2 py-0.5 rounded text-xs ${statusColors[quote.status] || ''}`}>{quote.status}</span>
          </div>
          <h1 className="text-xl font-bold text-white">{quote.title}</h1>
        </div>
        <div className="flex gap-2">
          <button onClick={handleDuplicate} className="flex items-center gap-1.5 px-3 py-1.5 bg-white/5 text-white/60 rounded-lg text-sm hover:bg-white/10 transition-colors">
            <Copy className="w-4 h-4" /> Duplicate
          </button>
          {quote.status === 'draft' && (
            <button onClick={handleSend} className="flex items-center gap-1.5 px-3 py-1.5 bg-blue-500/20 text-blue-400 rounded-lg text-sm hover:bg-blue-500/30 transition-colors">
              <Send className="w-4 h-4" /> Mark Sent
            </button>
          )}
        </div>
      </div>

      {/* Customer Info */}
      <div className="magari-card p-4">
        <h2 className="text-xs text-white/40 uppercase mb-2">Customer</h2>
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-sm">
          <div>
            <span className="text-white/40 text-xs">Name</span>
            <p className="text-white">{quote.customer_name}</p>
          </div>
          <div>
            <span className="text-white/40 text-xs">Email</span>
            <p className="text-white">{quote.customer_email || '—'}</p>
          </div>
          <div>
            <span className="text-white/40 text-xs">Phone</span>
            <p className="text-white">{quote.customer_phone || '—'}</p>
          </div>
          <div>
            <span className="text-white/40 text-xs">Valid Until</span>
            <p className="text-white">{quote.valid_until || '—'}</p>
          </div>
        </div>
      </div>

      {/* Line Items */}
      <div className="magari-card overflow-hidden">
        <div className="flex items-center justify-between p-4 border-b border-white/10">
          <h2 className="text-sm font-medium text-white">Line Items ({quote.line_items?.length || 0})</h2>
          {quote.status === 'draft' && (
            <button onClick={() => setShowAddItem(true)} className="flex items-center gap-1.5 px-3 py-1.5 bg-gold/20 text-gold rounded-lg text-sm hover:bg-gold/30 transition-colors">
              <Plus className="w-4 h-4" /> Add Item
            </button>
          )}
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-white/10">
                <th className="text-left px-4 py-2 text-xs text-white/40 font-medium">Product</th>
                <th className="text-left px-4 py-2 text-xs text-white/40 font-medium">Details</th>
                <th className="text-right px-4 py-2 text-xs text-white/40 font-medium">Qty</th>
                <th className="text-right px-4 py-2 text-xs text-white/40 font-medium">Unit Price</th>
                <th className="text-right px-4 py-2 text-xs text-white/40 font-medium">Total</th>
                {quote.status === 'draft' && <th className="w-10" />}
              </tr>
            </thead>
            <tbody>
              {(quote.line_items || []).map((item: any) => (
                <tr key={item.id} className="border-b border-white/5 hover:bg-white/5">
                  <td className="px-4 py-3">
                    <p className="text-white font-medium">{item.product_name}</p>
                    {item.product_reference && <p className="text-xs text-white/40">{item.product_reference}</p>}
                  </td>
                  <td className="px-4 py-3 text-white/60">
                    {item.dimensions && <span className="block text-xs">{item.dimensions}</span>}
                    {item.material && <span className="block text-xs">{item.material}</span>}
                    {item.description && <span className="block text-xs text-white/40">{item.description}</span>}
                  </td>
                  <td className="px-4 py-3 text-right text-white">{item.quantity}</td>
                  <td className="px-4 py-3 text-right text-white">{formatCurrency(item.unit_price)}</td>
                  <td className="px-4 py-3 text-right text-gold font-medium">{formatCurrency(item.total_price)}</td>
                  {quote.status === 'draft' && (
                    <td className="px-2">
                      <button onClick={() => handleRemoveItem(item.id)} className="p-1 text-white/20 hover:text-red-400 transition-colors">
                        <Trash2 className="w-4 h-4" />
                      </button>
                    </td>
                  )}
                </tr>
              ))}
              {(!quote.line_items || quote.line_items.length === 0) && (
                <tr><td colSpan={6} className="px-4 py-8 text-center text-white/30">No line items yet</td></tr>
              )}
            </tbody>
          </table>
        </div>

        {/* Totals */}
        <div className="p-4 border-t border-white/10 space-y-2">
          <div className="flex justify-between text-sm">
            <span className="text-white/50">Subtotal</span>
            <span className="text-white">{formatCurrency(quote.subtotal)}</span>
          </div>
          <div className="flex justify-between text-sm items-center">
            <span className="text-white/50">Discount</span>
            <div className="flex items-center gap-2">
              {quote.status === 'draft' ? (
                <input
                  type="number"
                  min="0" max="100" step="0.5"
                  defaultValue={quote.discount_percent}
                  onBlur={(e) => handleUpdateFinancials('discount_percent', parseFloat(e.target.value) || 0)}
                  className="w-20 px-2 py-1 bg-white/5 border border-white/10 rounded text-right text-sm text-white focus:outline-none focus:border-gold/50"
                />
              ) : (
                <span className="text-white">{quote.discount_percent}</span>
              )}
              <span className="text-white/30">%</span>
            </div>
          </div>
          <div className="flex justify-between text-sm items-center">
            <span className="text-white/50">Tax (GST)</span>
            <span className="text-white">{quote.tax_percent}%</span>
          </div>
          <div className="flex justify-between text-lg font-bold pt-2 border-t border-white/10">
            <span className="text-white">Total</span>
            <span className="text-gold">{formatCurrency(quote.total_amount)}</span>
          </div>
        </div>
      </div>

      {/* Notes */}
      {quote.notes && (
        <div className="magari-card p-4">
          <h2 className="text-xs text-white/40 uppercase mb-2">Notes</h2>
          <p className="text-sm text-white/70">{quote.notes}</p>
        </div>
      )}

      {/* Add Item Modal */}
      {showAddItem && (
        <div className="fixed inset-0 bg-black/60 backdrop-blur-sm z-50 flex items-center justify-center p-4">
          <div className="magari-card w-full max-w-lg p-6">
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-lg font-semibold text-white">Add Line Item</h2>
              <button onClick={() => setShowAddItem(false)} className="text-white/40 hover:text-white"><X className="w-5 h-5" /></button>
            </div>
            <div className="space-y-4">
              <div>
                <label className="text-xs text-white/50 block mb-1">Product Name *</label>
                <input value={itemForm.product_name} onChange={(e) => setItemForm({ ...itemForm, product_name: e.target.value })} className="w-full px-3 py-2 bg-white/5 border border-white/10 rounded-lg text-sm text-white focus:outline-none focus:border-gold/50" />
              </div>
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="text-xs text-white/50 block mb-1">Dimensions</label>
                  <input value={itemForm.dimensions} onChange={(e) => setItemForm({ ...itemForm, dimensions: e.target.value })} className="w-full px-3 py-2 bg-white/5 border border-white/10 rounded-lg text-sm text-white focus:outline-none focus:border-gold/50" />
                </div>
                <div>
                  <label className="text-xs text-white/50 block mb-1">Material</label>
                  <input value={itemForm.material} onChange={(e) => setItemForm({ ...itemForm, material: e.target.value })} className="w-full px-3 py-2 bg-white/5 border border-white/10 rounded-lg text-sm text-white focus:outline-none focus:border-gold/50" />
                </div>
              </div>
              <div>
                <label className="text-xs text-white/50 block mb-1">Description</label>
                <input value={itemForm.description} onChange={(e) => setItemForm({ ...itemForm, description: e.target.value })} className="w-full px-3 py-2 bg-white/5 border border-white/10 rounded-lg text-sm text-white focus:outline-none focus:border-gold/50" />
              </div>
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="text-xs text-white/50 block mb-1">Quantity</label>
                  <input type="number" min="1" value={itemForm.quantity} onChange={(e) => setItemForm({ ...itemForm, quantity: parseInt(e.target.value) || 1 })} className="w-full px-3 py-2 bg-white/5 border border-white/10 rounded-lg text-sm text-white focus:outline-none focus:border-gold/50" />
                </div>
                <div>
                  <label className="text-xs text-white/50 block mb-1">Unit Price</label>
                  <input type="number" min="0" step="100" value={itemForm.unit_price} onChange={(e) => setItemForm({ ...itemForm, unit_price: parseFloat(e.target.value) || 0 })} className="w-full px-3 py-2 bg-white/5 border border-white/10 rounded-lg text-sm text-white focus:outline-none focus:border-gold/50" />
                </div>
              </div>
              <button onClick={handleAddItem} disabled={saving || !itemForm.product_name} className="w-full py-2.5 bg-gold text-charcoal rounded-lg font-medium hover:bg-gold-light transition-colors disabled:opacity-50">
                {saving ? 'Adding...' : 'Add Item'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

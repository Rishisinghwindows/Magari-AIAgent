'use client';

import { useState, useEffect, useCallback } from 'react';
import { knowledgeApi } from '@/lib/api';
import { KnowledgeDocument, BrainStats, DocumentChunk } from '@/types';
import {
  Upload,
  FileText,
  Loader2,
  Trash2,
  RefreshCw,
  BookOpen,
  X,
  Download,
  Eye,
  Layers,
  Calendar,
  HardDrive,
  Hash,
  FileType,
  CheckCircle2,
  AlertCircle,
} from 'lucide-react';

const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

const BRAIN_LABELS: Record<string, string> = {
  product: 'Product Catalog',
  materials: 'Materials & Care',
  ergonomics: 'Ergonomics',
  design: 'Design Guidelines',
  sops: 'SOPs',
  training: 'Training',
};

const BRAIN_COLORS: Record<string, string> = {
  product: 'bg-blue-500/10 text-blue-500 border-blue-500/20',
  materials: 'bg-amber-500/10 text-amber-500 border-amber-500/20',
  ergonomics: 'bg-green-500/10 text-green-500 border-green-500/20',
  design: 'bg-purple-500/10 text-purple-500 border-purple-500/20',
  sops: 'bg-orange-500/10 text-orange-500 border-orange-500/20',
  training: 'bg-cyan-500/10 text-cyan-500 border-cyan-500/20',
};

const PREVIEWABLE_TYPES = ['pdf'];
const TEXT_TYPES = ['txt', 'csv', 'json'];

/* ===== Processing Pipeline Steps ===== */
const PIPELINE_STEPS = [
  { key: 'uploading',  step: 1, label: 'Upload',  description: 'Uploading file...',          percent: 15 },
  { key: 'processing', step: 2, label: 'Parse',   description: 'Parsing document...',        percent: 35 },
  { key: 'chunking',   step: 3, label: 'Chunk',   description: 'Splitting into chunks...',   percent: 60 },
  { key: 'embedding',  step: 4, label: 'Embed',   description: 'Generating embeddings...',   percent: 85 },
  { key: 'ready',      step: 5, label: 'Ready',   description: 'Ready to query',             percent: 100 },
] as const;

const TOTAL_STEPS = 4; // only count processing steps, not "ready"

function getProgress(status: string) {
  const step = PIPELINE_STEPS.find(s => s.key === status);
  if (!step) return { stepNum: 0, percent: 0, label: status, description: status, isTerminal: status === 'error' || status === 'archived' };
  return {
    stepNum: step.step,
    percent: step.percent,
    label: step.label,
    description: step.description,
    isTerminal: status === 'ready' || status === 'error' || status === 'archived',
  };
}

function isProcessing(status: string) {
  return ['uploading', 'processing', 'chunking', 'embedding'].includes(status);
}

export default function KnowledgePage() {
  const [documents, setDocuments] = useState<KnowledgeDocument[]>([]);
  const [brains, setBrains] = useState<BrainStats[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [isUploading, setIsUploading] = useState(false);
  const [brainFilter, setBrainFilter] = useState('');
  const [deletingId, setDeletingId] = useState<string | null>(null);
  const [reprocessingId, setReprocessingId] = useState<string | null>(null);
  const [confirmDelete, setConfirmDelete] = useState<string | null>(null);

  // Document viewer state
  const [selectedDoc, setSelectedDoc] = useState<KnowledgeDocument | null>(null);
  const [activeTab, setActiveTab] = useState<'preview' | 'chunks'>('preview');
  const [chunks, setChunks] = useState<DocumentChunk[]>([]);
  const [chunksLoading, setChunksLoading] = useState(false);
  const [textContent, setTextContent] = useState<string | null>(null);
  const [textLoading, setTextLoading] = useState(false);

  const fetchData = async () => {
    try {
      const [docsRes, brainsRes] = await Promise.all([
        knowledgeApi.listDocuments({ limit: 100, brain: brainFilter || undefined }),
        knowledgeApi.listBrains(),
      ]);
      setDocuments(docsRes.data.items);
      setBrains(brainsRes.data.brains);
    } catch (error) {
      console.error('Failed to fetch data:', error);
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
  }, [brainFilter]);

  // Auto-poll when any document is still processing
  useEffect(() => {
    const hasProcessing = documents.some(d => isProcessing(d.status));
    if (!hasProcessing) return;
    const interval = setInterval(fetchData, 4000);
    return () => clearInterval(interval);
  }, [documents]);

  const getFileUrl = (doc: KnowledgeDocument) =>
    `${API_URL}/static/documents/${doc.id}/${doc.file_name}`;

  const openViewer = useCallback(async (doc: KnowledgeDocument) => {
    setSelectedDoc(doc);
    setActiveTab('preview');
    setChunks([]);
    setTextContent(null);

    // Pre-fetch text content for text-based files
    if (TEXT_TYPES.includes(doc.file_type)) {
      setTextLoading(true);
      try {
        const res = await fetch(getFileUrl(doc));
        if (res.ok) {
          setTextContent(await res.text());
        }
      } catch {
        setTextContent('Failed to load file content.');
      } finally {
        setTextLoading(false);
      }
    }
  }, []);

  const closeViewer = () => {
    setSelectedDoc(null);
    setChunks([]);
    setTextContent(null);
  };

  const loadChunks = useCallback(async (docId: string) => {
    if (chunks.length > 0) return;
    setChunksLoading(true);
    try {
      const res = await knowledgeApi.getDocumentChunks(docId);
      setChunks(res.data.items);
    } catch (error) {
      console.error('Failed to load chunks:', error);
    } finally {
      setChunksLoading(false);
    }
  }, [chunks.length]);

  const handleTabChange = (tab: 'preview' | 'chunks') => {
    setActiveTab(tab);
    if (tab === 'chunks' && selectedDoc) {
      loadChunks(selectedDoc.id);
    }
  };

  const handleUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;

    setIsUploading(true);
    const formData = new FormData();
    formData.append('file', file);
    formData.append('title', file.name.replace(/\.[^/.]+$/, ''));
    formData.append('brain', brainFilter || 'product');

    try {
      await knowledgeApi.uploadDocument(formData);
      await fetchData();
    } catch (error) {
      console.error('Upload failed:', error);
    } finally {
      setIsUploading(false);
      e.target.value = '';
    }
  };

  const handleDelete = async (id: string) => {
    setDeletingId(id);
    try {
      await knowledgeApi.deleteDocument(id);
      if (selectedDoc?.id === id) closeViewer();
      await fetchData();
    } catch (error) {
      console.error('Delete failed:', error);
    } finally {
      setDeletingId(null);
      setConfirmDelete(null);
    }
  };

  const handleReprocess = async (id: string) => {
    setReprocessingId(id);
    try {
      await knowledgeApi.reprocessDocument(id);
      await fetchData();
    } catch (error) {
      console.error('Reprocess failed:', error);
    } finally {
      setReprocessingId(null);
    }
  };

  const formatBytes = (bytes: number) => {
    if (bytes < 1024) return bytes + ' B';
    if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB';
    return (bytes / (1024 * 1024)).toFixed(1) + ' MB';
  };

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'ready': return 'text-green-500 bg-green-500/10';
      case 'processing': case 'chunking': case 'embedding': return 'text-amber-500 bg-amber-500/10';
      case 'error': return 'text-red-500 bg-red-500/10';
      default: return 'text-muted-foreground bg-muted';
    }
  };

  const formatDate = (dateStr: string) => {
    return new Date(dateStr).toLocaleDateString('en-US', {
      year: 'numeric', month: 'short', day: 'numeric',
    });
  };

  if (isLoading) {
    return (
      <div className="flex items-center justify-center h-full">
        <Loader2 className="w-8 h-8 animate-spin text-gold" />
      </div>
    );
  }

  return (
    <div className="p-6 space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-semibold">Knowledge Base</h1>
          <p className="text-muted-foreground mt-1">Manage documents across all intelligence brains</p>
        </div>
        <label className="flex items-center gap-2 px-4 py-2 bg-gold text-charcoal rounded-lg cursor-pointer hover:bg-gold-light transition-colors">
          {isUploading ? <Loader2 className="w-4 h-4 animate-spin" /> : <Upload className="w-4 h-4" />}
          Upload Document
          <input type="file" className="hidden" accept=".pdf,.docx,.xlsx,.csv,.txt,.json" onChange={handleUpload} />
        </label>
      </div>

      {/* Brain stats cards */}
      <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-3">
        {brains.map((brain) => (
          <button
            key={brain.brain}
            onClick={() => setBrainFilter(brainFilter === brain.brain ? '' : brain.brain)}
            className={`p-3 rounded-lg border text-left transition-all ${
              brainFilter === brain.brain
                ? 'border-gold bg-gold/5'
                : 'border-border hover:border-gold/30'
            }`}
          >
            <p className="text-sm font-medium capitalize">{BRAIN_LABELS[brain.brain] || brain.brain}</p>
            <p className="text-2xl font-bold mt-1">{brain.document_count}</p>
            <p className="text-xs text-muted-foreground">{brain.chunk_count} chunks</p>
          </button>
        ))}
      </div>

      {/* Document list */}
      <div className="space-y-2">
        {documents.map((doc) => (
          <div
            key={doc.id}
            onClick={() => openViewer(doc)}
            className="flex items-center gap-4 p-4 magari-card group cursor-pointer hover:border-gold/30 transition-colors"
          >
            <FileText className="w-10 h-10 text-muted-foreground flex-shrink-0" />
            <div className="flex-1 min-w-0">
              <p className="font-medium truncate">{doc.title}</p>
              <div className="flex items-center gap-3 mt-1 text-xs text-muted-foreground">
                <span className={`inline-flex items-center px-2 py-0.5 rounded-full border ${BRAIN_COLORS[doc.brain] || ''}`}>
                  {BRAIN_LABELS[doc.brain] || doc.brain}
                </span>
                <span>{doc.file_type.toUpperCase()}</span>
                <span>{formatBytes(doc.file_size_bytes)}</span>
                <span>{doc.chunk_count} chunks</span>
              </div>
            </div>

            <DocStatusBadge status={doc.status} />

            {/* Action buttons - stop propagation so clicks don't open viewer */}
            <div
              className="flex items-center gap-1 opacity-0 group-hover:opacity-100 transition-opacity"
              onClick={(e) => e.stopPropagation()}
            >
              <button
                onClick={() => handleReprocess(doc.id)}
                disabled={reprocessingId === doc.id}
                title="Reprocess document"
                className="p-2 rounded-lg hover:bg-amber-500/10 text-muted-foreground hover:text-amber-500 transition-colors disabled:opacity-50"
              >
                <RefreshCw className={`w-4 h-4 ${reprocessingId === doc.id ? 'animate-spin' : ''}`} />
              </button>

              {confirmDelete === doc.id ? (
                <div className="flex items-center gap-1 ml-1">
                  <button
                    onClick={() => handleDelete(doc.id)}
                    disabled={deletingId === doc.id}
                    className="px-2 py-1 text-xs bg-red-500 text-white rounded-md hover:bg-red-600 transition-colors disabled:opacity-50"
                  >
                    {deletingId === doc.id ? <Loader2 className="w-3 h-3 animate-spin" /> : 'Yes, delete'}
                  </button>
                  <button
                    onClick={() => setConfirmDelete(null)}
                    className="px-2 py-1 text-xs border border-border rounded-md hover:bg-muted transition-colors"
                  >
                    Cancel
                  </button>
                </div>
              ) : (
                <button
                  onClick={() => setConfirmDelete(doc.id)}
                  title="Delete document"
                  className="p-2 rounded-lg hover:bg-red-500/10 text-muted-foreground hover:text-red-500 transition-colors"
                >
                  <Trash2 className="w-4 h-4" />
                </button>
              )}
            </div>
          </div>
        ))}

        {documents.length === 0 && (
          <div className="text-center py-12 text-muted-foreground">
            <BookOpen className="w-12 h-12 mx-auto mb-3 opacity-30" />
            <p>No documents yet. Upload your first document to get started.</p>
          </div>
        )}
      </div>

      {/* ===== Slide-out Document Viewer ===== */}
      {selectedDoc && (
        <>
          {/* Backdrop */}
          <div
            className="fixed inset-0 bg-black/50 z-40 animate-fade-in-up"
            style={{ animation: 'overlayIn 0.2s ease-out' }}
            onClick={closeViewer}
          />

          {/* Panel */}
          <div
            className="fixed top-0 right-0 h-full w-full md:w-[55%] lg:w-[50%] bg-background border-l border-border z-50 flex flex-col shadow-2xl"
            style={{ animation: 'slideInFromRight 0.3s ease-out' }}
          >
            {/* Panel Header */}
            <div className="flex-shrink-0 border-b border-border p-5">
              <div className="flex items-start justify-between gap-4">
                <div className="min-w-0 flex-1">
                  <h2 className="text-lg font-semibold truncate">{selectedDoc.title}</h2>
                  <div className="flex items-center gap-2 mt-2 flex-wrap">
                    <span className={`inline-flex items-center px-2 py-0.5 rounded-full border text-xs ${BRAIN_COLORS[selectedDoc.brain] || ''}`}>
                      {BRAIN_LABELS[selectedDoc.brain] || selectedDoc.brain}
                    </span>
                  </div>
                </div>
                <button
                  onClick={closeViewer}
                  className="p-2 rounded-lg hover:bg-muted text-muted-foreground hover:text-foreground transition-colors flex-shrink-0"
                >
                  <X className="w-5 h-5" />
                </button>
              </div>

              {/* Metadata row */}
              <div className="flex items-center gap-4 mt-3 text-xs text-muted-foreground flex-wrap">
                <span className="inline-flex items-center gap-1">
                  <FileType className="w-3.5 h-3.5" />
                  {selectedDoc.file_type.toUpperCase()}
                </span>
                <span className="inline-flex items-center gap-1">
                  <HardDrive className="w-3.5 h-3.5" />
                  {formatBytes(selectedDoc.file_size_bytes)}
                </span>
                <span className="inline-flex items-center gap-1">
                  <Hash className="w-3.5 h-3.5" />
                  {selectedDoc.chunk_count} chunks
                </span>
                {selectedDoc.page_count && (
                  <span className="inline-flex items-center gap-1">
                    <BookOpen className="w-3.5 h-3.5" />
                    {selectedDoc.page_count} pages
                  </span>
                )}
                <span className="inline-flex items-center gap-1">
                  <Calendar className="w-3.5 h-3.5" />
                  {formatDate(selectedDoc.created_at)}
                </span>
              </div>

              {/* Processing stepper */}
              <ProcessingStepper status={selectedDoc.status} error={selectedDoc.processing_error} />

              {/* Action buttons */}
              <div className="flex items-center gap-2 mt-3">
                <button
                  onClick={() => handleReprocess(selectedDoc.id)}
                  disabled={reprocessingId === selectedDoc.id}
                  className="inline-flex items-center gap-1.5 px-3 py-1.5 text-xs rounded-md border border-border hover:bg-muted transition-colors disabled:opacity-50"
                >
                  <RefreshCw className={`w-3.5 h-3.5 ${reprocessingId === selectedDoc.id ? 'animate-spin' : ''}`} />
                  Reprocess
                </button>
                <a
                  href={getFileUrl(selectedDoc)}
                  download
                  className="inline-flex items-center gap-1.5 px-3 py-1.5 text-xs rounded-md border border-border hover:bg-muted transition-colors"
                >
                  <Download className="w-3.5 h-3.5" />
                  Download
                </a>
                {confirmDelete === selectedDoc.id ? (
                  <div className="flex items-center gap-1 ml-auto">
                    <button
                      onClick={() => handleDelete(selectedDoc.id)}
                      disabled={deletingId === selectedDoc.id}
                      className="px-3 py-1.5 text-xs bg-red-500 text-white rounded-md hover:bg-red-600 transition-colors disabled:opacity-50"
                    >
                      {deletingId === selectedDoc.id ? <Loader2 className="w-3 h-3 animate-spin" /> : 'Confirm Delete'}
                    </button>
                    <button
                      onClick={() => setConfirmDelete(null)}
                      className="px-3 py-1.5 text-xs border border-border rounded-md hover:bg-muted transition-colors"
                    >
                      Cancel
                    </button>
                  </div>
                ) : (
                  <button
                    onClick={() => setConfirmDelete(selectedDoc.id)}
                    className="inline-flex items-center gap-1.5 px-3 py-1.5 text-xs rounded-md border border-red-500/30 text-red-500 hover:bg-red-500/10 transition-colors ml-auto"
                  >
                    <Trash2 className="w-3.5 h-3.5" />
                    Delete
                  </button>
                )}
              </div>

              {/* Tabs */}
              <div className="flex gap-1 mt-4 border-b border-border -mb-5 -mx-5 px-5">
                <button
                  onClick={() => handleTabChange('preview')}
                  className={`inline-flex items-center gap-1.5 px-4 py-2.5 text-sm font-medium border-b-2 transition-colors ${
                    activeTab === 'preview'
                      ? 'border-gold text-gold'
                      : 'border-transparent text-muted-foreground hover:text-foreground'
                  }`}
                >
                  <Eye className="w-4 h-4" />
                  Preview
                </button>
                <button
                  onClick={() => handleTabChange('chunks')}
                  className={`inline-flex items-center gap-1.5 px-4 py-2.5 text-sm font-medium border-b-2 transition-colors ${
                    activeTab === 'chunks'
                      ? 'border-gold text-gold'
                      : 'border-transparent text-muted-foreground hover:text-foreground'
                  }`}
                >
                  <Layers className="w-4 h-4" />
                  Chunks
                  <span className="text-xs bg-muted px-1.5 py-0.5 rounded-full ml-1">
                    {selectedDoc.chunk_count}
                  </span>
                </button>
              </div>
            </div>

            {/* Panel Content */}
            <div className="flex-1 overflow-auto">
              {activeTab === 'preview' && (
                <PreviewTab
                  doc={selectedDoc}
                  fileUrl={getFileUrl(selectedDoc)}
                  textContent={textContent}
                  textLoading={textLoading}
                />
              )}
              {activeTab === 'chunks' && (
                <ChunksTab
                  chunks={chunks}
                  loading={chunksLoading}
                  docId={selectedDoc.id}
                />
              )}
            </div>
          </div>
        </>
      )}
    </div>
  );
}

/* ===== Document Status Badge (compact, for list rows) ===== */
function DocStatusBadge({ status }: { status: string }) {
  if (status === 'ready') {
    return (
      <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-xs text-green-500 bg-green-500/10">
        <CheckCircle2 className="w-3 h-3" />
        Ready
      </span>
    );
  }

  if (status === 'error') {
    return (
      <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-xs text-red-500 bg-red-500/10">
        <AlertCircle className="w-3 h-3" />
        Error
      </span>
    );
  }

  if (status === 'archived') {
    return (
      <span className="px-2.5 py-1 rounded-full text-xs text-muted-foreground bg-muted">
        Archived
      </span>
    );
  }

  // In-progress states — show mini progress bar
  const progress = getProgress(status);
  return (
    <div className="flex flex-col items-end gap-1 min-w-[120px]">
      <div className="flex items-center gap-1.5 text-xs text-amber-500">
        <Loader2 className="w-3 h-3 animate-spin" />
        <span className="font-medium">
          Step {progress.stepNum}/{TOTAL_STEPS}
        </span>
        <span className="text-muted-foreground">
          {progress.percent}%
        </span>
      </div>
      <div className="w-full h-1.5 bg-muted rounded-full overflow-hidden">
        <div
          className="h-full bg-amber-500 rounded-full transition-all duration-500"
          style={{ width: `${progress.percent}%` }}
        />
      </div>
      <span className="text-[10px] text-muted-foreground">{progress.description}</span>
    </div>
  );
}

/* ===== Processing Stepper (detailed, for slide-out panel) ===== */
function ProcessingStepper({ status, error }: { status: string; error?: string }) {
  const progress = getProgress(status);
  const isError = status === 'error';
  const isReady = status === 'ready';

  return (
    <div className="mt-4 p-3 rounded-lg bg-muted/30 border border-border">
      {/* Steps row */}
      <div className="flex items-center gap-1">
        {PIPELINE_STEPS.slice(0, 4).map((step, i) => {
          const isCurrent = (step.key as string) === status;
          const isComplete = progress.stepNum > step.step || isReady;
          const isFailed = isError;

          return (
            <div key={step.key} className="flex items-center flex-1">
              {/* Step dot + label */}
              <div className="flex flex-col items-center flex-1">
                <div className={`
                  w-7 h-7 rounded-full flex items-center justify-center text-xs font-semibold transition-all
                  ${isComplete && !isError
                    ? 'bg-green-500 text-white'
                    : isCurrent && !isError
                      ? 'bg-amber-500 text-white animate-pulse'
                      : isFailed
                        ? 'bg-red-500/20 text-red-500 border border-red-500/40'
                        : 'bg-muted text-muted-foreground border border-border'
                  }
                `}>
                  {isComplete && !isError ? (
                    <CheckCircle2 className="w-4 h-4" />
                  ) : isFailed ? (
                    <AlertCircle className="w-4 h-4" />
                  ) : isCurrent ? (
                    <Loader2 className="w-4 h-4 animate-spin" />
                  ) : (
                    step.step
                  )}
                </div>
                <span className={`text-[10px] mt-1 font-medium ${
                  isCurrent && !isError ? 'text-amber-500' : isComplete && !isError ? 'text-green-500' : isError ? 'text-red-500/60' : 'text-muted-foreground'
                }`}>
                  {step.label}
                </span>
              </div>

              {/* Connector line */}
              {i < 3 && (
                <div className={`h-0.5 flex-1 -mt-4 mx-0.5 rounded-full transition-all ${
                  isComplete && !isError ? 'bg-green-500' : 'bg-border'
                }`} />
              )}
            </div>
          );
        })}

        {/* Connector to final step */}
        <div className={`h-0.5 flex-1 -mt-4 mx-0.5 rounded-full transition-all ${
          isReady ? 'bg-green-500' : 'bg-border'
        }`} />

        {/* Final "Ready" step */}
        <div className="flex flex-col items-center flex-1">
          <div className={`
            w-7 h-7 rounded-full flex items-center justify-center text-xs font-semibold transition-all
            ${isReady
              ? 'bg-green-500 text-white'
              : isError
                ? 'bg-red-500/20 text-red-500 border border-red-500/40'
                : 'bg-muted text-muted-foreground border border-border'
            }
          `}>
            {isReady ? (
              <CheckCircle2 className="w-4 h-4" />
            ) : isError ? (
              <AlertCircle className="w-4 h-4" />
            ) : (
              <CheckCircle2 className="w-4 h-4" />
            )}
          </div>
          <span className={`text-[10px] mt-1 font-medium ${
            isReady ? 'text-green-500' : isError ? 'text-red-500' : 'text-muted-foreground'
          }`}>
            {isError ? 'Error' : 'Ready'}
          </span>
        </div>
      </div>

      {/* Current step description + percentage */}
      <div className="mt-3 flex items-center justify-between">
        <span className={`text-xs font-medium ${
          isReady ? 'text-green-500' : isError ? 'text-red-500' : 'text-amber-500'
        }`}>
          {isError ? 'Processing failed' : progress.description}
        </span>
        <span className={`text-xs font-bold ${
          isReady ? 'text-green-500' : isError ? 'text-red-500' : 'text-amber-500'
        }`}>
          {isError ? '!' : `${progress.percent}%`}
        </span>
      </div>

      {/* Progress bar */}
      <div className="w-full h-1.5 bg-muted rounded-full overflow-hidden mt-1.5">
        <div
          className={`h-full rounded-full transition-all duration-700 ${
            isReady ? 'bg-green-500' : isError ? 'bg-red-500' : 'bg-amber-500'
          }`}
          style={{ width: isError ? '100%' : `${progress.percent}%` }}
        />
      </div>

      {/* Error message */}
      {isError && error && (
        <p className="mt-2 text-xs text-red-400 bg-red-500/5 rounded-md p-2 border border-red-500/10">
          {error}
        </p>
      )}
    </div>
  );
}

/* ===== Preview Tab ===== */
function PreviewTab({
  doc,
  fileUrl,
  textContent,
  textLoading,
}: {
  doc: KnowledgeDocument;
  fileUrl: string;
  textContent: string | null;
  textLoading: boolean;
}) {
  if (PREVIEWABLE_TYPES.includes(doc.file_type)) {
    return (
      <iframe
        src={fileUrl}
        className="w-full h-full border-0"
        title={`Preview of ${doc.title}`}
      />
    );
  }

  if (TEXT_TYPES.includes(doc.file_type)) {
    if (textLoading) {
      return (
        <div className="flex items-center justify-center h-64">
          <Loader2 className="w-6 h-6 animate-spin text-gold" />
        </div>
      );
    }
    return (
      <div className="p-5">
        <pre className="whitespace-pre-wrap break-words text-sm font-mono bg-muted/50 border border-border rounded-lg p-4 max-h-[calc(100vh-300px)] overflow-auto">
          {textContent || 'No content available.'}
        </pre>
      </div>
    );
  }

  // Non-previewable types (docx, xlsx)
  return (
    <div className="flex flex-col items-center justify-center h-64 gap-4 text-muted-foreground">
      <FileText className="w-16 h-16 opacity-20" />
      <p className="text-sm">Preview not available for {doc.file_type.toUpperCase()} files.</p>
      <a
        href={fileUrl}
        download
        className="inline-flex items-center gap-2 px-4 py-2 bg-gold text-charcoal rounded-lg hover:bg-gold-light transition-colors text-sm font-medium"
      >
        <Download className="w-4 h-4" />
        Download to view
      </a>
    </div>
  );
}

/* ===== Chunks Tab ===== */
function ChunksTab({
  chunks,
  loading,
  docId,
}: {
  chunks: DocumentChunk[];
  loading: boolean;
  docId: string;
}) {
  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <Loader2 className="w-6 h-6 animate-spin text-gold" />
      </div>
    );
  }

  if (chunks.length === 0) {
    return (
      <div className="flex flex-col items-center justify-center h-64 text-muted-foreground">
        <Layers className="w-12 h-12 opacity-20 mb-3" />
        <p className="text-sm">No chunks found for this document.</p>
      </div>
    );
  }

  return (
    <div className="p-4 space-y-3">
      <p className="text-xs text-muted-foreground px-1">
        {chunks.length} chunk{chunks.length !== 1 ? 's' : ''} parsed from document
      </p>
      {chunks.map((chunk) => (
        <div key={chunk.id} className="magari-card p-4 space-y-2">
          {/* Chunk header */}
          <div className="flex items-center gap-3 text-xs text-muted-foreground">
            <span className="inline-flex items-center gap-1 px-2 py-0.5 bg-gold/10 text-gold rounded-full font-medium">
              #{chunk.chunk_index}
            </span>
            {chunk.page_number != null && (
              <span>Page {chunk.page_number}</span>
            )}
            {chunk.section_title && (
              <span className="truncate font-medium text-foreground/70">
                {chunk.section_title}
              </span>
            )}
            {chunk.is_table && (
              <span className="px-2 py-0.5 bg-purple-500/10 text-purple-500 rounded-full">
                Table
              </span>
            )}
            <span className="ml-auto">{chunk.token_count} tokens</span>
          </div>

          {/* Chunk content */}
          <pre className="whitespace-pre-wrap break-words text-xs font-mono bg-muted/30 rounded-md p-3 max-h-48 overflow-auto leading-relaxed">
            {chunk.content}
          </pre>

          {/* Image paths */}
          {chunk.image_paths && (chunk.image_paths as string[]).length > 0 && (
            <div className="flex gap-2 flex-wrap mt-1">
              {(chunk.image_paths as string[]).map((imgPath, i) => (
                <a
                  key={i}
                  href={`${API_URL}/static/documents/${docId}/${imgPath}`}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="block w-16 h-16 rounded-md overflow-hidden border border-border hover:border-gold/50 transition-colors"
                >
                  <img
                    src={`${API_URL}/static/documents/${docId}/${imgPath}`}
                    alt={`Chunk ${chunk.chunk_index} image ${i + 1}`}
                    className="w-full h-full object-cover"
                  />
                </a>
              ))}
            </div>
          )}
        </div>
      ))}
    </div>
  );
}

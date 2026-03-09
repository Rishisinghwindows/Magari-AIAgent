import axios from 'axios';

const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

const api = axios.create({
  baseURL: `${API_URL}/api/v1`,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Request interceptor - add auth token
api.interceptors.request.use((config) => {
  if (typeof window !== 'undefined') {
    const authData = localStorage.getItem('magari-auth');
    if (authData) {
      try {
        const parsed = JSON.parse(authData);
        const token = parsed?.state?.accessToken;
        if (token) {
          config.headers.Authorization = `Bearer ${token}`;
        }
      } catch {}
    }
  }
  return config;
});

// Response interceptor - handle 401 (only redirect for non-chat routes)
api.interceptors.response.use(
  (response) => response,
  async (error) => {
    if (error.response?.status === 401) {
      const url = error.config?.url || '';
      const isPublicRoute = url.includes('/chat/');
      if (!isPublicRoute && typeof window !== 'undefined') {
        localStorage.removeItem('magari-auth');
        window.location.href = '/auth/login';
      }
    }
    return Promise.reject(error);
  }
);

// Auth API
export const authApi = {
  login: (email: string, password: string) =>
    api.post('/auth/login', { email, password }),
};

// Knowledge API
export const knowledgeApi = {
  uploadDocument: (formData: FormData) =>
    api.post('/knowledge/documents/upload', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    }),
  listDocuments: (params?: any) =>
    api.get('/knowledge/documents', { params }),
  deleteDocument: (id: string) =>
    api.delete(`/knowledge/documents/${id}`),
  reprocessDocument: (id: string) =>
    api.post(`/knowledge/documents/${id}/reprocess`),
  getDocumentChunks: (id: string) =>
    api.get(`/knowledge/documents/${id}/chunks`),
  listBrains: () =>
    api.get('/knowledge/brains'),
};

// Chat API
export const chatApi = {
  send: (data: { message: string; conversation_id?: string; brain?: string; include_citations?: boolean }) =>
    api.post('/chat/send', data),
};

// API Sources API
export const apiSourcesApi = {
  list: (activeOnly = true) =>
    api.get('/api-sources', { params: { active_only: activeOnly } }),
  get: (id: string) =>
    api.get(`/api-sources/${id}`),
  create: (data: { name: string; description?: string; base_url: string; method?: string; headers?: Record<string, string>; query_template?: string; timeout_seconds?: number }) =>
    api.post('/api-sources', data),
  update: (id: string, data: Record<string, any>) =>
    api.put(`/api-sources/${id}`, data),
  delete: (id: string) =>
    api.delete(`/api-sources/${id}`),
  test: (id: string, query: string) =>
    api.post(`/api-sources/${id}/test`, { query }),
};

// Analytics API
export const analyticsApi = {
  usage: (days?: number) =>
    api.get('/analytics/usage', { params: { days } }),
  brains: (days?: number) =>
    api.get('/analytics/brains', { params: { days } }),
  quality: (days?: number) =>
    api.get('/analytics/quality', { params: { days } }),
};

export default api;

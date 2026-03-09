// Magari AiGENT Types

export type UserRole = "sales" | "design" | "operations" | "leadership" | "admin" | "super_admin";
export type UserStatus = "pending" | "active" | "suspended" | "inactive";

export type KnowledgeBrain = "product" | "materials" | "ergonomics" | "design" | "sops" | "training";
export type DocumentSensitivity = "public" | "internal" | "restricted" | "confidential";
export type DocumentStatus = "uploading" | "processing" | "chunking" | "embedding" | "ready" | "error" | "archived";

export interface User {
  id: string;
  email: string;
  phone_number?: string;
  full_name: string;
  role: UserRole;
  status: UserStatus;
  department?: string;
  job_title?: string;
  access_brains?: string[];
  created_at: string;
  updated_at: string;
}

export interface KnowledgeDocument {
  id: string;
  title: string;
  description?: string;
  file_name: string;
  file_type: string;
  file_size_bytes: number;
  brain: KnowledgeBrain;
  sensitivity: DocumentSensitivity;
  status: DocumentStatus;
  processing_error?: string;
  chunk_count: number;
  total_tokens: number;
  page_count?: number;
  tags?: Record<string, any>;
  uploaded_by_id?: string;
  created_at: string;
  updated_at: string;
  processed_at?: string;
}

export interface DocumentChunk {
  id: string;
  content: string;
  token_count: number;
  chunk_index: number;
  page_number?: number;
  section_title?: string;
  is_table: boolean;
  image_paths?: string[];
}

export interface Citation {
  document_id: string;
  document_title: string;
  chunk_id: string;
  content_snippet: string;
  page_number?: number;
  section_title?: string;
  relevance_score: number;
  image_urls?: string[];
}

export interface BrainStats {
  brain: string;
  document_count: number;
  chunk_count: number;
  total_tokens: number;
  query_count: number;
  avg_confidence?: number;
}

export interface ApiSource {
  id: string;
  name: string;
  slug: string;
  description?: string;
  base_url: string;
  method: "GET" | "POST";
  headers?: Record<string, string>;
  query_template?: string;
  timeout_seconds: number;
  is_active: boolean;
  created_by_id?: string;
  created_at: string;
  updated_at: string;
}

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  skip: number;
  limit: number;
}

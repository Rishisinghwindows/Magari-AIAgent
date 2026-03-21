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

// Support Tickets
export type TicketCategory = "warranty" | "installation" | "care_guidance" | "repair" | "complaint" | "general";
export type TicketPriority = "low" | "medium" | "high" | "urgent";
export type TicketStatus = "open" | "in_progress" | "waiting_customer" | "escalated" | "resolved" | "closed";
export type InstallationStatus = "pending" | "scheduled" | "in_progress" | "completed" | "na";

export interface SupportTicket {
  id: string;
  ticket_number: string;
  customer_name: string;
  customer_email?: string;
  customer_phone?: string;
  subject: string;
  description: string;
  category: TicketCategory;
  priority: TicketPriority;
  status: TicketStatus;
  product_name?: string;
  purchase_date?: string;
  warranty_expiry?: string;
  installation_status: InstallationStatus;
  installation_date?: string;
  assigned_to_id?: string;
  assigned_to_name?: string;
  escalation_reason?: string;
  resolution_notes?: string;
  resolved_at?: string;
  reply_count: number;
  created_at: string;
  updated_at: string;
}

export interface TicketReply {
  id: string;
  ticket_id: string;
  user_id?: string;
  content: string;
  is_ai_generated: boolean;
  is_internal_note: boolean;
  attachments?: Record<string, any>;
  created_at: string;
  user_name?: string;
}

// Quotes
export type QuoteStatus = "draft" | "sent" | "accepted" | "rejected" | "expired";

export interface Quote {
  id: string;
  quote_number: string;
  title: string;
  customer_name: string;
  customer_email?: string;
  customer_phone?: string;
  customer_address?: string;
  status: QuoteStatus;
  subtotal: number;
  discount_percent: number;
  tax_percent: number;
  total_amount: number;
  notes?: string;
  valid_until?: string;
  created_by_id?: string;
  created_by_name?: string;
  item_count: number;
  created_at: string;
  updated_at: string;
}

export interface QuoteLineItem {
  id: string;
  quote_id: string;
  product_name: string;
  product_reference?: string;
  description?: string;
  dimensions?: string;
  material?: string;
  quantity: number;
  unit_price: number;
  total_price: number;
  sort_order: number;
}

// Leads
export type LeadSource = "chat" | "manual" | "website" | "referral" | "event";
export type LeadStatus = "new" | "qualified" | "contacted" | "proposal_sent" | "negotiation" | "converted" | "lost";
export type InteractionType = "chat_message" | "email" | "call" | "meeting" | "note" | "status_change" | "ai_scored";

export interface Lead {
  id: string;
  lead_number: string;
  name: string;
  email?: string;
  phone?: string;
  company?: string;
  source: LeadSource;
  status: LeadStatus;
  score: number;
  score_breakdown?: Record<string, number>;
  budget_range?: string;
  product_interests?: string[];
  assigned_to_id?: string;
  assigned_to_name?: string;
  conversation_id?: string;
  notes?: string;
  lost_reason?: string;
  converted_quote_id?: string;
  last_contacted_at?: string;
  interaction_count: number;
  created_at: string;
  updated_at: string;
}

export interface LeadInteraction {
  id: string;
  lead_id: string;
  interaction_type: InteractionType;
  content: string;
  performed_by_id?: string;
  performed_by_name?: string;
  extra_data?: Record<string, any>;
  created_at: string;
}

// Analytics Agent
export type QueryType = "summary" | "table" | "chart" | "count";

export interface SavedQuery {
  id: string;
  title: string;
  description?: string;
  natural_language_query: string;
  query_type: QueryType;
  target_tables?: string[];
  result_cache?: Record<string, any>;
  cached_at?: string;
  is_pinned: boolean;
  created_by_id?: string;
  created_at: string;
  updated_at: string;
}

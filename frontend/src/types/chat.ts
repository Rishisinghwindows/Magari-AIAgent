// Magari AiGENT Chat Types

import { Citation } from './index';

export interface ChatMessage {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  createdAt: string;
  citations?: Citation[];
  brainUsed?: string;
  confidence?: number;
  processingTimeMs?: number;
}

export interface ChatResponse {
  content: string;
  conversation_id: string;
  message_id: string;
  citations: Citation[];
  brain_used?: string;
  confidence?: number;
  processing_time_ms?: number;
  model_used: string;
}

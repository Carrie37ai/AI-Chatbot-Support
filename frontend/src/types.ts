export interface SourceReference {
  document_id: string;
  filename: string;
  chunk_index: number;
  excerpt: string;
}

export interface ChatMessage {
  id: string;
  session_id: string;
  role: "user" | "assistant";
  content: string;
  sources?: SourceReference[] | null;
  created_at: string;
}

export interface ChatSession {
  id: string;
  title: string;
  created_at: string;
  updated_at: string;
}

export interface DocumentItem {
  id: string;
  filename: string;
  content_type: string;
  status: string;
  chunk_count: number;
  created_at: string;
  error_message?: string | null;
}

/** POST /api/documents response */
export interface DocumentUploadResult {
  id: string;
  filename: string;
  status: string;
  chunk_count: number;
  error_message?: string | null;
}

export interface ChatTurnResponse {
  user_message: ChatMessage;
  assistant_message: ChatMessage;
}

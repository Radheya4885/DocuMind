export interface ChatRequest {
  question: string
  top_k?: number
}

export interface SourceReference {
  reference_id: number
  chunk_id: number
  source: string
  page: number
  score: number
  text: string
  cited: boolean
}

export interface ChatResponse {
  question: string
  answer: string
  sources: SourceReference[]
  cited_references: number[]
  model: string | null
  retrieved_chunks: number
  retrieval_time: number
  generation_time: number
  response_time: number
}

export interface DocumentInfo {
  filename: string
  pages: number
  chunks: number
}

export interface SystemStats {
  total_documents: number
  total_chunks: number
  embedding_dimension: number
  embedding_model: string
  llm_model: string
  retrieval_method: string
}

export interface HealthResponse {
  status: 'healthy' | 'unhealthy'
  rag_initialized: boolean
  detail?: string
}

export interface UploadedDocumentResult {
  filename: string
  pages: number
  chunks: number
  replaced: boolean
}

export interface UploadDocumentsResponse {
  uploaded: UploadedDocumentResult[]
  total_documents: number
  total_chunks: number
}

export interface DeleteDocumentResponse {
  deleted: string
  total_documents: number
  total_chunks: number
}

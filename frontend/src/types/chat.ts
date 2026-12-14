import type { SourceReference } from './api'

export interface ChatMessage {
  id: string
  role: 'user' | 'assistant'
  content: string
  sources?: SourceReference[]
  citedReferences?: number[]
  isError?: boolean
  createdAt: number
}

export interface ChatConversation {
  id: string
  title: string
  messages: ChatMessage[]
  updatedAt: number
}

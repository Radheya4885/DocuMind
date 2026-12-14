import type {
  ChatRequest,
  ChatResponse,
  DeleteDocumentResponse,
  DocumentInfo,
  HealthResponse,
  SystemStats,
  UploadDocumentsResponse,
} from '../types/api'

const DEFAULT_API_BASE_URL = 'http://127.0.0.1:8000'
const DEFAULT_TIMEOUT_MS = 10_000
const CHAT_TIMEOUT_MS = 45_000
const UPLOAD_TIMEOUT_MS = 90_000

const configuredUrl = import.meta.env.VITE_API_BASE_URL as string | undefined

export const API_BASE_URL =
  configuredUrl?.trim().replace(/\/+$/, '') || DEFAULT_API_BASE_URL

export const SUPPORTED_FILE_ACCEPT = '.pdf,.txt,.md,.markdown,.csv,.docx'

export class ApiError extends Error {
  readonly status?: number
  readonly isNetworkError: boolean
  readonly isTimeout: boolean

  constructor(
    message: string,
    options?: {
      status?: number
      isNetworkError?: boolean
      isTimeout?: boolean
    },
  ) {
    super(message)
    this.name = 'ApiError'
    this.status = options?.status
    this.isNetworkError = Boolean(options?.isNetworkError)
    this.isTimeout = Boolean(options?.isTimeout)
  }
}

export interface RequestOptions {
  signal?: AbortSignal
  timeoutMs?: number
}

function createMergedSignal(
  externalSignal: AbortSignal | undefined,
  timeoutMs: number,
): { signal: AbortSignal; didTimeout: () => boolean; cleanup: () => void } {
  const controller = new AbortController()
  let timedOut = false

  const timeoutId = window.setTimeout(() => {
    timedOut = true
    controller.abort()
  }, timeoutMs)

  const onExternalAbort = () => {
    controller.abort()
  }

  if (externalSignal) {
    if (externalSignal.aborted) {
      controller.abort()
    } else {
      externalSignal.addEventListener('abort', onExternalAbort, { once: true })
    }
  }

  return {
    signal: controller.signal,
    didTimeout: () => timedOut,
    cleanup: () => {
      window.clearTimeout(timeoutId)
      externalSignal?.removeEventListener('abort', onExternalAbort)
    },
  }
}

async function parseJsonSafely(response: Response): Promise<unknown> {
  const contentType = response.headers.get('content-type') || ''
  if (!contentType.includes('application/json')) {
    return null
  }
  try {
    return await response.json()
  } catch {
    return null
  }
}

function extractSafeErrorMessage(payload: unknown, status: number): string {
  if (payload && typeof payload === 'object' && 'detail' in payload) {
    const detail = (payload as { detail?: unknown }).detail
    if (typeof detail === 'string' && detail.trim()) {
      return detail
    }
    if (Array.isArray(detail) && detail.length > 0) {
      const first = detail[0] as { msg?: unknown }
      if (typeof first?.msg === 'string' && first.msg.trim()) {
        return first.msg
      }
    }
  }
  return `Request failed with status ${status}.`
}

async function requestJson<T>(
  path: string,
  init: RequestInit = {},
  options: RequestOptions = {},
): Promise<T> {
  const timeoutMs = options.timeoutMs ?? DEFAULT_TIMEOUT_MS
  const { signal, didTimeout, cleanup } = createMergedSignal(options.signal, timeoutMs)

  const headers = new Headers(init.headers)
  if (init.body !== undefined && !headers.has('Content-Type')) {
    headers.set('Content-Type', 'application/json')
  }

  try {
    const response = await fetch(`${API_BASE_URL}${path}`, {
      ...init,
      headers,
      signal,
    })

    const data = await parseJsonSafely(response)

    if (!response.ok) {
      throw new ApiError(extractSafeErrorMessage(data, response.status), {
        status: response.status,
      })
    }

    if (data === null) {
      throw new ApiError('Unexpected empty response from server.', {
        status: response.status,
      })
    }

    return data as T
  } catch (error) {
    if (error instanceof ApiError) {
      throw error
    }
    if (error instanceof DOMException && error.name === 'AbortError') {
      if (didTimeout()) {
        throw new ApiError('Request timed out. Please try again.', { isTimeout: true })
      }
      throw error
    }
    throw new ApiError('Unable to reach the DocuMind server.', {
      isNetworkError: true,
    })
  } finally {
    cleanup()
  }
}

async function fileToBase64(file: File): Promise<string> {
  const buffer = await file.arrayBuffer()
  const bytes = new Uint8Array(buffer)
  const chunkSize = 0x8000
  const chunks: string[] = []
  for (let i = 0; i < bytes.length; i += chunkSize) {
    const slice = bytes.subarray(i, i + chunkSize)
    chunks.push(String.fromCharCode(...slice))
  }
  return window.btoa(chunks.join(''))
}

export async function getHealth(options?: RequestOptions): Promise<HealthResponse> {
  const timeoutMs = options?.timeoutMs ?? DEFAULT_TIMEOUT_MS
  const { signal, didTimeout, cleanup } = createMergedSignal(options?.signal, timeoutMs)

  try {
    const response = await fetch(`${API_BASE_URL}/health`, {
      method: 'GET',
      signal,
    })
    const payload = await parseJsonSafely(response)

    if (
      payload &&
      typeof payload === 'object' &&
      'status' in payload &&
      'rag_initialized' in payload
    ) {
      return payload as HealthResponse
    }

    if (!response.ok) {
      throw new ApiError(extractSafeErrorMessage(payload, response.status), {
        status: response.status,
      })
    }

    throw new ApiError('Invalid health response from server.', {
      status: response.status,
    })
  } catch (error) {
    if (error instanceof ApiError) {
      throw error
    }
    if (error instanceof DOMException && error.name === 'AbortError') {
      if (didTimeout()) {
        throw new ApiError('Server health check timed out.', { isTimeout: true })
      }
      throw error
    }
    throw new ApiError('Unable to reach the DocuMind server.', {
      isNetworkError: true,
    })
  } finally {
    cleanup()
  }
}

export async function getDocuments(options?: RequestOptions): Promise<DocumentInfo[]> {
  return requestJson<DocumentInfo[]>('/api/documents', { method: 'GET' }, options)
}

export async function getStats(options?: RequestOptions): Promise<SystemStats> {
  return requestJson<SystemStats>('/api/stats', { method: 'GET' }, options)
}

export async function sendChatMessage(
  payload: ChatRequest,
  options?: RequestOptions,
): Promise<ChatResponse> {
  return requestJson<ChatResponse>(
    '/api/chat',
    {
      method: 'POST',
      body: JSON.stringify(payload),
    },
    {
      ...options,
      timeoutMs: options?.timeoutMs ?? CHAT_TIMEOUT_MS,
    },
  )
}

export async function uploadDocuments(
  files: File[],
  options?: RequestOptions,
): Promise<UploadDocumentsResponse> {
  const encodedFiles = await Promise.all(
    files.map(async (file) => ({
      filename: file.name,
      content_base64: await fileToBase64(file),
    })),
  )

  return requestJson<UploadDocumentsResponse>(
    '/api/documents/upload',
    {
      method: 'POST',
      body: JSON.stringify({ files: encodedFiles }),
    },
    {
      ...options,
      timeoutMs: options?.timeoutMs ?? UPLOAD_TIMEOUT_MS,
    },
  )
}

export async function deleteDocument(
  filename: string,
  options?: RequestOptions,
): Promise<DeleteDocumentResponse> {
  return requestJson<DeleteDocumentResponse>(
    `/api/documents/${encodeURIComponent(filename)}`,
    { method: 'DELETE' },
    options,
  )
}

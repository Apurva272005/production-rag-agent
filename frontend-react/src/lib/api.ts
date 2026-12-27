/**
 * Typed FastAPI client for RAG Institute Assistant.
 * Base URL comes strictly from VITE_API_BASE_URL.
 */

import type { UserRole } from './access'

export const API_BASE_URL = (
  import.meta.env.VITE_API_BASE_URL ?? 'http://127.0.0.1:8000'
).replace(/\/+$/, '')

export interface UserProfile {
  id: string
  email: string | null
  role: UserRole
  department: string | null
}

export interface Citation {
  index: number
  source_id: string
  page_number: number
  ocr_used: boolean
  text: string
}

export interface AskResult {
  answer: string
  sources: string[]
  num_contexts: number
  citations: Citation[]
}

export interface UploadResult {
  status: string
  source_id: string
  chunks_ingested: number
  visibility: string
  department?: string | null
}

export class ApiError extends Error {
  status: number
  reason?: string

  constructor(message: string, status: number, reason?: string) {
    super(message)
    this.status = status
    this.reason = reason
  }
}

async function parseError(res: Response): Promise<ApiError> {
  const raw = await res.text()
  try {
    const parsed = JSON.parse(raw) as { detail?: string | { message?: string; reason?: string } }
    if (typeof parsed.detail === 'string') {
      return new ApiError(parsed.detail, res.status)
    }
    if (parsed.detail && typeof parsed.detail === 'object') {
      return new ApiError(
        parsed.detail.message || `Request failed (${res.status})`,
        res.status,
        parsed.detail.reason,
      )
    }
  } catch {
    // Non-JSON error body
  }
  return new ApiError(raw || `Request failed (${res.status})`, res.status)
}

async function apiRequest<T>(
  path: string,
  token: string,
  options: RequestInit = {},
): Promise<T> {
  const res = await fetch(`${API_BASE_URL}${path}`, {
    ...options,
    headers: {
      Authorization: `Bearer ${token}`,
      ...options.headers,
    },
  })
  if (!res.ok) {
    throw await parseError(res)
  }
  return (await res.json()) as T
}

export function fetchMe(token: string): Promise<UserProfile> {
  return apiRequest<UserProfile>('/auth/me', token)
}

export async function fetchSources(token: string): Promise<string[]> {
  const data = await apiRequest<{ sources: string[] }>('/sources', token)
  return data.sources ?? []
}

export function askQuestion(
  token: string,
  payload: { question: string; top_k?: number; source_id?: string | null },
): Promise<AskResult> {
  return apiRequest<AskResult>('/ask', token, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      question: payload.question,
      top_k: payload.top_k ?? 5,
      source_id: payload.source_id || null,
    }),
  })
}

export function uploadDocument(
  token: string,
  payload: {
    file: File
    source_id?: string
    visibility: string
    department?: string
    replace_existing?: boolean
  },
): Promise<UploadResult> {
  const form = new FormData()
  form.append('file', payload.file)
  if (payload.source_id?.trim()) form.append('source_id', payload.source_id.trim())
  form.append('visibility', payload.visibility)
  if (payload.department?.trim()) form.append('department', payload.department.trim())
  form.append('replace_existing', String(payload.replace_existing ?? true))

  return apiRequest<UploadResult>('/upload', token, {
    method: 'POST',
    body: form,
  })
}

export function deleteDocument(token: string, sourceId: string): Promise<{ status: string; source_id: string }> {
  return apiRequest<{ status: string; source_id: string }>(
    `/documents/${encodeURIComponent(sourceId)}`,
    token,
    { method: 'DELETE' },
  )
}

export async function fetchPreviewBlob(
  token: string,
  sourceId: string,
  pageNumber: number,
): Promise<Blob> {
  const res = await fetch(
    `${API_BASE_URL}/preview/${encodeURIComponent(sourceId)}/${pageNumber}`,
    { headers: { Authorization: `Bearer ${token}` } },
  )
  if (!res.ok) throw await parseError(res)
  return res.blob()
}

export async function exportAnswerPdf(
  token: string,
  payload: {
    question: string
    answer: string
    citations: Citation[]
    source_id?: string | null
  },
): Promise<Blob> {
  const res = await fetch(`${API_BASE_URL}/export`, {
    method: 'POST',
    headers: {
      Authorization: `Bearer ${token}`,
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({
      question: payload.question,
      answer: payload.answer,
      citations: payload.citations,
      source_id: payload.source_id || 'All documents',
    }),
  })
  if (!res.ok) throw await parseError(res)
  return res.blob()
}

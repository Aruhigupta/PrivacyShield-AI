import type { Analysis, Catalog, DocumentKind, DocumentProgress, PdfJob, ProfileId, Restored, Review, Sanitized, Transform } from './types'

export class LocalConnectionError extends Error {
  constructor() {
    super('The local service is unreachable. Start PrivacyShield AI and try again.')
  }
}

async function fetchApi(path: string, options?: RequestInit): Promise<Response> {
  let response: Response
  try {
    response = await fetch(`/api/${path}`, { cache: 'no-store', ...options })
  } catch (error) {
    if (options?.signal?.aborted) throw error
    throw new LocalConnectionError()
  }
  if (!response.ok) {
    const data = await response.json().catch(() => ({}))
    const message = typeof data.detail === 'string' ? data.detail : 'The local service could not complete this request.'
    throw new Error(message)
  }
  return response
}

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const response = await fetchApi(path, options)
  return response.status === 204 ? undefined as T : response.json()
}

type Extracted = { text: string; warnings: string[] }
type DocumentEvent = ({ type: 'progress' } & DocumentProgress) | ({ type: 'result' } & Extracted) | { type: 'error'; message: string }

async function extract(file: File, kind: DocumentKind, signal: AbortSignal, progress: (event: DocumentProgress) => void): Promise<Extracted> {
  const response = await fetchApi('documents/progress?kind=' + kind, {
    method: 'POST', body: file, headers: { 'Content-Type': 'application/octet-stream' }, signal,
  })
  if (!response.body) throw new Error('The local service returned an empty document response.')
  const reader = response.body.pipeThrough(new TextDecoderStream()).getReader()
  let buffer = ''
  try {
    while (true) {
      const { done, value } = await reader.read()
      if (done) break
      buffer += value
      let end = buffer.indexOf('\n')
      while (end !== -1) {
        const event: DocumentEvent = JSON.parse(buffer.slice(0, end))
        buffer = buffer.slice(end + 1)
        if (event.type === 'progress') progress(event)
        if (event.type === 'error') throw new Error(event.message)
        if (event.type === 'result') return event
        end = buffer.indexOf('\n')
      }
    }
  } finally {
    await reader.cancel().catch(() => {})
  }
  throw new Error('Document processing ended before text was returned. Try opening the file again.')
}

function post<T>(path: string, value: object, signal?: AbortSignal, session?: string) {
  const headers = new Headers({ 'Content-Type': 'application/json' })
  if (session) headers.set('X-PrivacyShield-Session', session)
  return request<T>(path, { method: 'POST', body: JSON.stringify(value), headers, signal })
}

export const api = {
  ready: () => request<{ status: 'ready'; local_processing: boolean }>('ready'),
  catalog: () => request<Catalog>('catalog'),
  analyze: (text: string, profile: ProfileId, categories: string[], threshold: number, transform: Transform, signal: AbortSignal) =>
    post<Analysis>('analyze', { text, profile, categories, threshold, default_transform: transform }, signal),
  sanitize: (text: string, profile: ProfileId, reviews: Review[], session: string, signal: AbortSignal) =>
    post<Sanitized>('sanitize', { text, profile, reviews }, signal, session),
  restore: (text: string, session: string, signal: AbortSignal) => post<Restored>('restore', { text }, signal, session),
  createSession: () => post<{ session: string }>('session', {}),
  clearSession: (session: string) => request<void>('session', { method: 'DELETE', headers: { 'X-PrivacyShield-Session': session } }),
  startPdf: (file: File, signal?: AbortSignal) => request<{ id: string }>('documents/jobs?kind=pdf', {
    method: 'POST', body: file, headers: { 'Content-Type': 'application/octet-stream' }, signal,
  }),
  pdfStatus: (id: string, signal: AbortSignal) => request<PdfJob>('documents/jobs/' + id, { signal }),
  cancelPdf: (id: string) => request<void>('documents/jobs/' + id, { method: 'DELETE' }),
  discardPdf: (id: string) => request<void>('documents/jobs/' + id + '/data', { method: 'DELETE' }),
  retryPdf: (id: string, page: number) => post<{ id: string }>('documents/jobs/' + id + '/retry?page=' + page, {}),
  extract,
}

export const errorMessage = (error: unknown) => error instanceof Error ? error.message : 'Something prevented the local operation. Try again.'


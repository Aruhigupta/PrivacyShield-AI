export type ProfileId = 'general' | 'personal' | 'financial' | 'healthcare' | 'business'
export type Transform = 'placeholder' | 'mask' | 'redact' | 'keep'
export type Page = 'overview' | 'workspace' | 'restore' | 'profiles' | 'guide' | 'settings'

export interface Category {
  id: string
  label: string
  group: string
  token: string
  weight: number
  risk: string
}

export interface Profile {
  id: ProfileId
  label: string
  description: string
  weights: Record<string, number>
  categories: string[]
  threshold: number
}

export interface Catalog {
  categories: Category[]
  profiles: Profile[]
  max_text: number
  max_restore_text: number
  max_upload: number
}

export interface Review {
  entity: string
  start: number
  end: number
  decision: 'accepted' | 'ignored'
  transform: Transform
}

export interface Detection extends Review {
  value: string
  confidence: number
  source: 'engine' | 'manual'
}

export interface Score {
  score: number
  level: 'Low' | 'Moderate' | 'High' | 'Critical'
  count: number
  high_count: number
  categories: string[]
  explanation: string
}

export interface Analysis {
  detections: Detection[]
  exposure: Score
}

export interface Sanitized {
  text: string
  before: Score
  after: Score
}

export interface Restored {
  text: string
  restored: number
  warnings: string[]
}

export const transformations: { id: Transform; label: string; description: string }[] = [
  { id: 'placeholder', label: 'Use placeholder', description: 'Replace with a readable token you can restore in this session.' },
  { id: 'mask', label: 'Mask value', description: 'Replace every character with a bullet. The length remains visible.' },
  { id: 'redact', label: 'Remove value', description: 'Delete the selected text from the shared prompt.' },
  { id: 'keep', label: 'Keep as-is', description: 'Include the original value in the shared prompt and exposure estimate.' },
]

export const keyOf = (item: Review) => `${item.start}-${item.end}`

export type DocumentKind = 'txt' | 'pdf' | 'docx' | 'csv' | 'png' | 'jpg' | 'jpeg'
export type DocumentProgress = { completed: number; total: number; phase: 'opening' | 'text' | 'ocr' | 'page' }
export type PageStatus = 'pending' | 'processing' | 'native' | 'ocr' | 'partial' | 'failed' | 'cancelled'
export type ExtractedPage = {
  page: number; status: PageStatus; method: 'native' | 'ocr' | 'unreadable' | null; issue: string | null
  readable: boolean; retryable: boolean
}
export type PdfJob = {
  id: string; status: 'queued' | 'running' | 'complete' | 'partial' | 'failed' | 'cancelled'
  phase: 'uploaded' | 'analyzing' | 'text' | 'ocr' | 'page' | 'combining' | 'complete'
  total: number; completed: number; current_page: number | null; elapsed_seconds: number
  eta_seconds: number | null; text: string; warnings: string[]; error: string | null; pages: ExtractedPage[]
}
export type DocumentImport = {
  name: string; size: number; status: 'extracting' | 'ready' | 'error'; message: string; progress?: DocumentProgress
  pdf?: PdfJob
}


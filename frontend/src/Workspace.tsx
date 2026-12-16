import {
  ArrowRight, Check, ChevronRight, Clipboard, ClipboardCheck, Copy, Download, FileText, Highlighter,
  Info, LoaderCircle, ScanLine, ShieldCheck, Upload, X,
} from 'lucide-react'
import { Fragment, useEffect, useRef, useState } from 'react'
import { PageHeading, WorkflowTrack } from './Dashboard'
import { examples } from './examples'
import type { Catalog, Detection, DocumentImport, PageStatus, Sanitized, Score, Transform } from './types'
import { keyOf, transformations } from './types'

type Selection = { start: number; end: number }

function Exposure({ before, after }: { before: Score; after: Score }) {
  return <div className="exposure">
    <div className="flex items-center justify-between gap-2"><h3>Privacy exposure</h3><span className="muted text-xs">Reviewed spans</span></div>
    <div className="exposure-grid">
      {[{ label: 'Before', item: before }, { label: 'After', item: after }].map(({ label, item }) => <div key={label} className="exposure-metric">
        <div><span>{label}</span><span className={'level ' + item.level.toLowerCase()}>{item.level}</span></div>
        <strong>{item.score}<small> / 100</small></strong>
        <meter min="0" max="100" value={item.score} aria-label={`${label} sanitization exposure`} />
        <small>{item.count} spans · {item.high_count} high sensitivity</small>
      </div>)}
    </div>
    <details><summary>How this score was assigned</summary><p><strong>Before</strong> {before.explanation}</p><p><strong>After</strong> {after.explanation} The after estimate counts values you kept.</p>
      {before.categories.length > 0 && <p>Categories: {before.categories.join(', ')}.</p>}
    </details>
    <p className="exposure-caution">Missed values and surrounding context can expose private information at any score.</p>
  </div>
}

interface WorkspaceProps {
  text: string
  setText: (value: string) => void
  catalog: Catalog | null
  detections: Detection[] | null
  selected: string
  setSelected: (key: string) => void
  update: (key: string, values: Partial<Detection>) => void
  manual: (selection: Selection, category: string) => void
  scan: () => void
  scanning: boolean
  uploading: boolean
  documentImport: DocumentImport | null
  cancelUpload: () => void
  retryPage: (page: number) => void
  upload: (file: File) => void
  load: (id: string) => void
  local: boolean
  preview: Sanitized | null
  previewError: string
  retryPreview: () => void
  copy: (text: string, message: string) => void
  proceed: () => void
}

export function Workspace(props: WorkspaceProps) {
  const textarea = useRef<HTMLTextAreaElement>(null)
  const highlighted = useRef<HTMLDivElement>(null)
  const fileInput = useRef<HTMLInputElement>(null)
  const [editing, setEditing] = useState(false)
  const [selection, setSelection] = useState<Selection | null>(null)
  const [manualCategory, setManualCategory] = useState('OTHER')
  const [filter, setFilter] = useState('')
  const [dragging, setDragging] = useState(false)
  const [inputNotice, setInputNotice] = useState('')
  const mounted = useRef(false)
  const latestText = useRef(props.text)
  latestText.current = props.text
  const active = props.detections?.find(item => keyOf(item) === props.selected)
  const points = Array.from(props.text)
  const categories = props.catalog?.categories ?? []
  const matches = props.detections ?? []
  const tally = matches.reduce<Record<string, number>>((counts, item) => ({ ...counts, [item.entity]: (counts[item.entity] ?? 0) + 1 }), {})

  useEffect(() => {
    setSelection(null)
    setFilter('')
  }, [props.text])

  useEffect(() => {
    mounted.current = true
    return () => { mounted.current = false }
  }, [])

  function range(start: number, end: number) {
    if (start < end && points.slice(start, end).join('').trim()) setSelection({ start, end })
    else setSelection(null)
  }

  function fromEditor() {
    const element = textarea.current
    if (element) range(Array.from(element.value.slice(0, element.selectionStart)).length,
      Array.from(element.value.slice(0, element.selectionEnd)).length)
  }

  function fromHighlight() {
    const current = window.getSelection()
    const node = highlighted.current
    if (!current || !node || !current.rangeCount || !current.anchorNode || !current.focusNode
      || !node.contains(current.anchorNode) || !node.contains(current.focusNode)) return
    const selected = current.getRangeAt(0)
    const prefix = document.createRange()
    prefix.selectNodeContents(node)
    prefix.setEnd(selected.startContainer, selected.startOffset)
    const start = Array.from(prefix.toString()).length
    range(start, start + Array.from(selected.toString()).length)
  }

  async function paste() {
    const initial = props.text
    const start = textarea.current?.selectionStart ?? initial.length
    const end = textarea.current?.selectionEnd ?? start
    try {
      const value = await navigator.clipboard.readText()
      if (!mounted.current || latestText.current !== initial) return
      setEditing(true)
      if (value) props.setText(initial.slice(0, start) + value + initial.slice(end))
      setInputNotice(value ? '' : 'The clipboard has no text. Type in the editor or paste from another app.')
      requestAnimationFrame(() => textarea.current?.focus())
    } catch {
      if (!mounted.current) return
      setEditing(true)
      setInputNotice('Paste directly in the text editor with Ctrl+V.')
      requestAnimationFrame(() => textarea.current?.focus())
    }
  }

  function importFile(files: FileList | null) {
    if (!files?.length) return
    if (files.length > 1) {
      setInputNotice('Import one file at a time.')
      return
    }
    setInputNotice('')
    setEditing(true)
    props.upload(files[0])
  }

  function download() {
    if (!props.preview) return
    const url = URL.createObjectURL(new Blob([props.preview.text], { type: 'text/plain;charset=utf-8' }))
    const anchor = document.createElement('a')
    anchor.href = url
    anchor.download = 'privacyshield-sanitized.txt'
    anchor.click()
    window.setTimeout(() => URL.revokeObjectURL(url), 1000)
  }

  function renderHighlights() {
    let cursor = 0
    return <>{matches.map(item => {
      const between = points.slice(cursor, item.start).join('')
      cursor = item.end
      const category = categories.find(value => value.id === item.entity)
      return <Fragment key={keyOf(item)}>{between}<button type="button"
        className={`highlight ${(category?.group ?? 'Other').toLowerCase()} ${item.decision === 'ignored' ? 'ignored' : ''}`}
        onClick={() => { if (filter && filter !== item.entity) setFilter(''); props.setSelected(keyOf(item)) }} aria-pressed={props.selected === keyOf(item)}
        aria-label={`${item.value}, ${category?.label ?? item.entity}`}>{item.value}</button></Fragment>
    })}{points.slice(cursor).join('')}</>
  }

  const reviewed = matches.length > 0 && !editing
  const visibleMatches = filter && tally[filter] ? matches.filter(item => item.entity === filter) : matches
  const pdf = props.documentImport?.pdf
  const totalPages = pdf?.total || props.documentImport?.progress?.total
  const pagesDone = pdf?.completed ?? props.documentImport?.progress?.completed
  const extractedPages = pdf ? pdf.pages.filter(item => item.status === 'native' || item.status === 'ocr').length : 0
  const incompletePages = pdf ? pdf.pages.filter(item => item.status === 'partial' || item.status === 'failed' || item.status === 'cancelled') : []
  const attentionCount = pdf ? pdf.pages.filter(item => item.status === 'partial' || item.status === 'failed').length : 0
  const missingPageList = incompletePages.map(item => item.page).join(', ')
  function pageLabel(status: PageStatus) {
    switch (status) {
      case 'pending': return 'Pending'
      case 'processing': return 'Processing'
      case 'native': return 'Native text extracted'
      case 'ocr': return 'OCR text extracted'
      case 'partial': return 'Partially extracted'
      case 'failed': return 'Failed'
      case 'cancelled': return 'Cancelled'
    }
  }
  function elapsed(seconds: number) {
    const whole = Math.round(seconds)
    return whole < 60 ? whole + 's' : Math.floor(whole / 60) + 'm ' + whole % 60 + 's'
  }
  function copyProtected() {
    if (!props.preview) return
    const note = incompletePages.length > 0
      ? `Sanitized text copied. Warning: pages ${missingPageList} were incomplete in the imported PDF.`
      : 'Sanitized text copied.'
    props.copy(props.preview.text, note)
  }
  return <>
    <PageHeading title="Privacy workspace" description="Scan your text, review the sensitive details, and prepare a prompt you can share." />
    <WorkflowTrack current={props.preview ? 'protect' : props.detections ? 'review' : props.text.trim() ? 'detect' : 'import'} />
    <div className={'document-drop ' + (dragging ? 'dragging' : '')} onDragOver={event => {
      if (event.dataTransfer.types.includes('Files')) { event.preventDefault(); event.dataTransfer.dropEffect = 'copy'; setDragging(true) }
    }} onDragLeave={event => {
      if (!event.currentTarget.contains(event.relatedTarget as Node | null)) setDragging(false)
    }} onDrop={event => {
      event.preventDefault()
      setDragging(false)
      importFile(event.dataTransfer.files)
    }} aria-label="Document drop area">
      <span className="drop-icon">{props.uploading ? <LoaderCircle className="spin" size={22} /> : <Upload size={22} />}</span>
      <div className="drop-text"><strong>{props.documentImport?.name ?? 'Drop a document here'}</strong>
        {props.documentImport && <span className="import-size">{Math.max(1, Math.round(props.documentImport.size / 1024)).toLocaleString()} KB</span>}
        <p role={props.documentImport?.status === 'error' ? 'alert' : 'status'}>{props.documentImport?.message ?? 'PDF, DOCX, TXT, CSV, PNG, JPEG · up to 5 MB'}</p>
        {pdf && <p className="import-meta">{pdf.completed} of {pdf.total || '…'} pages · {extractedPages} extracted
          {attentionCount > 0 && ` · ${attentionCount} partial or failed`} · {elapsed(pdf.elapsed_seconds)} elapsed
          {pdf.eta_seconds !== null && ' · about ' + elapsed(pdf.eta_seconds) + ' remaining'}</p>}
        {props.uploading && <progress className="import-progress" aria-label="Document extraction progress"
          max={totalPages || undefined} value={totalPages ? pagesDone : undefined} />}
        {pdf && pdf.pages.length > 0 && <details className="import-pages">
          <summary>Page details ({extractedPages}/{pdf.total || pdf.pages.length} extracted{incompletePages.length > 0 ? `, ${incompletePages.length} incomplete` : ''})</summary>
          <ul>{pdf.pages.map(item => <li key={item.page}><span>Page {item.page} · {pageLabel(item.status)}{item.issue ? ` — ${item.issue}` : ''}</span>
            {item.retryable && <button className="button small" disabled={props.uploading}
              onClick={() => props.retryPage(item.page)}>Retry page {item.page}</button>}</li>)}</ul>
        </details>}
      </div>
      <div className="import-actions">{props.uploading && <button className="button small" onClick={props.cancelUpload}>Cancel extraction</button>}
        <button className="button small" onClick={() => fileInput.current?.click()}>Browse files</button></div>
      <input type="file" ref={fileInput} hidden accept=".txt,.pdf,.docx,.csv,.png,.jpg,.jpeg" onChange={event => {
        importFile(event.currentTarget.files)
        event.currentTarget.value = ''
      }} />
    </div>
    <div className="editors workspace-editors">
      <section className="panel editor-panel">
        <div className="editor-header"><span className="editor-icon"><FileText size={19} /></span><div><h2>Original text</h2><p>Stays in this local workspace</p></div>
          {matches.length > 0 && <div className="source-modes" aria-label="Original text view">
            <button className="button small" aria-pressed={!reviewed} onClick={() => { setEditing(true); setSelection(null); requestAnimationFrame(() => textarea.current?.focus()) }}>Edit text</button>
            <button className="button small" aria-pressed={reviewed} onClick={() => { setEditing(false); setSelection(null) }}>Show highlights</button>
          </div>}
        </div>
        <div className="editor-toolbar">
          <button className="button small" onClick={paste}><Clipboard size={15} /> Paste</button>
          <select className="select small example-select" aria-label="Load fictional example" value=""
            onChange={event => { if (event.target.value) { props.load(event.target.value); setEditing(false) } }}>
            <option value="">Load example</option>
            {examples.map(item => <option value={item.id} key={item.id}>{item.title}</option>)}
          </select>
        </div>
        {inputNotice && <p className="input-notice" role="status">{inputNotice}</p>}
        {reviewed ? <div className="editor-text highlighted" aria-label="Highlighted original text" tabIndex={0} ref={highlighted} onMouseUp={fromHighlight} onKeyUp={fromHighlight}>{renderHighlights()}</div> :
          <textarea spellCheck={false} className="editor-text" placeholder="Paste your prompt, document text, or anything you plan to share with AI…"
            aria-label="Original text" value={props.text} ref={textarea} onSelect={fromEditor} onMouseUp={fromEditor}
            onKeyUp={fromEditor} onChange={event => { setInputNotice(''); props.setText(event.target.value) }} />}
        <div className="editor-footer"><span>{points.length.toLocaleString()} / {(props.catalog?.max_text ?? 40000).toLocaleString()} characters</span>
          <button className="button primary" onClick={() => { setEditing(false); props.scan() }} disabled={!props.text.trim() || !props.local || props.scanning || props.uploading}>
            {props.scanning ? <LoaderCircle className="spin" size={17} /> : <ScanLine size={17} />}{props.scanning ? 'Scanning…' : 'Scan for sensitive data'}
          </button>
        </div>
        <div className="manual-bar">
          <Highlighter size={17} /><label className="sr-only" htmlFor="manual-type">Manual label</label>
          <select className="select small" id="manual-type" value={manualCategory} onChange={event => setManualCategory(event.target.value)} disabled={!props.catalog}>
            {categories.map(item => <option value={item.id} key={item.id}>{item.label}</option>)}
          </select>
          <button className="button small" disabled={!selection || !props.catalog || props.scanning} onClick={() => {
            if (selection) { props.manual(selection, manualCategory); setSelection(null); setEditing(false) }
          }}>Mark selection</button>
          <span>{selection ? `${selection.end - selection.start} selected` : 'Select text to mark it manually'}</span>
        </div>
      </section>
      <section className="panel editor-panel">
        <div className="editor-header"><span className="editor-icon safe"><ShieldCheck size={19} /></span><div><h2>Sanitized preview</h2><p>Updates as you review the detections</p></div>
          {props.preview && <span className="badge okay preview-badge"><Check size={13} /> Preview ready</span>}
        </div>
        <div className="editor-toolbar">
          <button className="button small" disabled={!props.preview?.text} onClick={copyProtected}><Copy size={15} /> Copy sanitized</button>
          <button className="button small" disabled={!props.preview?.text} onClick={download}><Download size={15} /> Download TXT</button>
        </div>
        {props.preview && incompletePages.length > 0 && <p className="input-notice" role="status">
          Warning: PDF pages {missingPageList} are missing or partial. Verify the original document before copying or exporting.
        </p>}
        {props.preview ? <textarea className="editor-text preview-text" aria-label="Sanitized text" readOnly value={props.preview.text} /> :
          <div className="editor-text editor-empty">
            {props.previewError ? <><Info size={29} /><strong>Preview unavailable</strong><p>{props.previewError}</p><button className="button small" onClick={props.retryPreview}>Retry preview</button></> :
            props.detections ? <><LoaderCircle size={28} className="spin" /><strong>Updating the preview</strong><p>Applying your review decisions locally.</p></> :
            <><ShieldCheck size={30} /><strong>Your sanitized prompt will appear here</strong><p>Scan your text to review and replace sensitive details.</p></>}
          </div>}
        <div className="editor-footer"><span>{props.preview ? 'Review the full prompt before sharing.' : 'Share only what your AI task needs.'}</span>
          <button className="button small" disabled={!props.preview?.text} onClick={props.proceed}>Response restore <ArrowRight size={16} /></button>
        </div>
        {props.preview && <Exposure before={props.preview.before} after={props.preview.after} />}
      </section>
    </div>
    <section className="panel review-panel">
      <div className="review-heading"><div className="card-heading"><ClipboardCheck size={20} /><div><h2>Detection review</h2>
        <p>Confirm the matches, ignore false positives, or change how each value is shared.</p></div></div>
        <span className="badge">{matches.length} detected</span></div>
      {matches.length > 0 ? <div className="review-grid">
        <div className="review-list">
          <div className="review-tally"><label htmlFor="review-filter">Filter detections</label>
            <select className="select small" id="review-filter" value={filter && tally[filter] ? filter : ''} onChange={event => {
              const entity = event.target.value
              setFilter(entity)
              const first = matches.find(item => !entity || item.entity === entity)
              if (first) props.setSelected(keyOf(first))
            }}>
              <option value="">All categories · {matches.length}</option>
              {Object.entries(tally).map(([id, count]) => <option value={id} key={id}>{categories.find(item => item.id === id)?.label ?? id} · {count}</option>)}
            </select></div>
          {visibleMatches.map(item => <button className={'result-row ' + (props.selected === keyOf(item) ? 'chosen' : '')}
            onClick={() => props.setSelected(keyOf(item))} key={keyOf(item)} aria-pressed={props.selected === keyOf(item)}>
            <span><strong>{item.value}</strong><small>{categories.find(category => category.id === item.entity)?.label ?? item.entity} · {item.source === 'manual' ? 'Manual' : `${Math.round(item.confidence * 100)}% confidence`}</small></span>
            <span className={'badge ' + (item.decision === 'accepted' ? 'okay' : '')}>{item.decision === 'ignored' ? 'Ignored' : item.transform === 'keep' ? 'Keeping' : 'Accepted'}</span><ChevronRight size={15} />
          </button>)}
        </div>
        {active && <div className="review-detail">
          <div className="flex items-start justify-between gap-2"><div><h3>{active.value}</h3><p className="muted text-xs mt-1">
            {active.source === 'manual' ? 'Manually selected' : `${Math.round(active.confidence * 100)}% confidence`} · Positions {active.start}–{active.end} (end exclusive)
          </p></div><span className="badge">{categories.find(item => item.id === active.entity)?.label}</span></div>
          <p className="risk"><Info size={16} />{categories.find(item => item.id === active.entity)?.risk}</p>
          <div className="detail-selects">
            <div><label htmlFor="review-category">Category</label><select id="review-category" className="select full" value={active.entity} onChange={event => props.update(keyOf(active), { entity: event.target.value })}>
              {categories.map(item => <option key={item.id} value={item.id}>{item.label}</option>)}
            </select></div>
            <div><label htmlFor="review-transform">Transformation</label><select id="review-transform" className="select full" value={active.transform} onChange={event => props.update(keyOf(active), { transform: event.target.value as Transform, decision: 'accepted' })}>
              {transformations.map(item => <option key={item.id} value={item.id}>{item.label}</option>)}
            </select></div>
          </div>
          <p className="muted text-xs mt-2">{transformations.find(item => item.id === active.transform)?.description}</p>
          <div className="review-actions">
            <button className="button small" aria-pressed={active.decision === 'accepted'} onClick={() => props.update(keyOf(active), { decision: 'accepted' })}><Check size={15} />Accept</button>
            <button className="button small" aria-pressed={active.decision === 'ignored'} onClick={() => props.update(keyOf(active), { decision: 'ignored' })}><X size={15} />Ignore</button>
          </div>
        </div>}
      </div> : <div className="review-empty">{props.detections ? 'No spans found at this threshold. Select any missed text to label it manually.' : 'Run a scan to see suggested spans, or mark selected text manually.'}</div>}
    </section>
  </>
}


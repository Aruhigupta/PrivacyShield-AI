import { useEffect, useRef, useState } from 'react'
import { AlertCircle, Check, Info, X } from 'lucide-react'
import { api, errorMessage, LocalConnectionError } from './api'
import { Profiles, SettingsPage, Shell } from './Dashboard'
import { examples } from './examples'
import { Landing } from './Landing'
import { RestorePage } from './Restore'
import type { Catalog, Detection, DocumentImport, Page, PdfJob, ProfileId, Restored, Sanitized, Score, Transform } from './types'
import { keyOf } from './types'
import { Workspace } from './Workspace'
import { walkthroughText } from './Walkthrough'

const pages: Page[] = ['overview', 'workspace', 'restore', 'profiles', 'guide', 'settings']
const pageFromHash = () => pages.find(page => `#${page}` === window.location.hash) ?? 'overview'
function limitText(value: string, limit: number) {
  const points = Array.from(value.replaceAll('\r\n', '\n').replaceAll('\r', '\n'))
  return { value: points.slice(0, limit).join(''), clipped: points.length > limit }
}
type Alert = { kind: 'error' | 'success' | 'notice'; text: string }
type Preview = { source: string; reviews: Detection[]; profile: ProfileId; result: Sanitized }

export default function App() {
  const [page, setPage] = useState<Page>(pageFromHash)
  const [catalog, setCatalog] = useState<Catalog | null>(null)
  const [local, setLocal] = useState<'checking' | 'ready' | 'failed'>('checking')
  const [profile, setProfile] = useState<ProfileId>('general')
  const [enabled, setEnabled] = useState<string[] | null>(null)
  const [threshold, setThreshold] = useState(0.4)
  const [transform, setTransform] = useState<Transform>('placeholder')
  const [text, setText] = useState('')
  const [example, setExample] = useState('')
  const [detections, setDetections] = useState<Detection[] | null>(null)
  const [selected, setSelected] = useState('')
  const [scanning, setScanning] = useState(false)
  const [uploading, setUploading] = useState(false)
  const [documentImport, setDocumentImport] = useState<DocumentImport | null>(null)
  const [previewState, setPreviewState] = useState<Preview | null>(null)
  const [previewError, setPreviewError] = useState('')
  const [retry, setRetry] = useState(0)
  const [response, setResponse] = useState('')
  const [restored, setRestored] = useState<Restored | null>(null)
  const [restoring, setRestoring] = useState(false)
  const [stats, setStats] = useState<{ scans: number; restored: number; exposure?: Score }>({ scans: 0, restored: 0 })
  const [alert, setAlert] = useState<Alert | null>(null)
  const [mobileOpen, setMobileOpen] = useState(false)
  const [dark, setDark] = useState(() => {
    try { return localStorage.getItem('privacyshield-theme') === 'dark' } catch { return false }
  })
  const [workspaceKey, setWorkspaceKey] = useState(0)
  const clearDialog = useRef<HTMLDialogElement>(null)
  const session = useRef<Promise<string> | null>(null)
  const sourceOperation = useRef<AbortController | null>(null)
  const pdfOperation = useRef<{ id?: string; cancelling: boolean } | null>(null)
  const lastExtractedText = useRef('')
  const userEditedDuringImport = useRef(false)
  const responseOperation = useRef<AbortController | null>(null)
  const previewOperation = useRef<AbortController | null>(null)
  const preview = previewState?.source === text && previewState.reviews === detections && previewState.profile === profile
    ? previewState.result : null
  const maxText = catalog?.max_text ?? 40_000
  const maxRestoreText = catalog?.max_restore_text ?? 120_000
  const currentProfile = catalog?.profiles.find(item => item.id === profile)
  const categories = enabled ?? currentProfile?.categories ?? []
  const demoPerson = example === 'business' ? preview?.text.match(/\[\[PERSON_\d+_[A-F0-9]+\]\]/)?.[0] : undefined
  const demoInvoice = example === 'business' ? preview?.text.match(/\[\[INVOICE_\d+_[A-F0-9]+\]\]/)?.[0] : undefined
  const demoReply = demoPerson && demoInvoice
    ? `Dear ${demoPerson},\n\nThis is a reminder that payment for invoice ${demoInvoice} is outstanding. Please let us know when we can expect payment, or reply if you need a copy of the invoice.\n\nThank you,\nAccounts team`
    : ''

  useEffect(() => {
    let alive = true
    let hasCatalog = false
    async function check() {
      if (!hasCatalog) {
        try {
          const data = await api.catalog()
          if (alive) { setCatalog(data); hasCatalog = true }
        } catch { /* The next check retries. */ }
      }
      try {
        const result = await api.ready()
        if (alive) setLocal(result.local_processing ? 'ready' : 'failed')
      } catch { if (alive) setLocal('failed') }
    }
    void check()
    const interval = window.setInterval(() => void check(), 8000)
    return () => { alive = false; window.clearInterval(interval) }
  }, [])

  useEffect(() => {
    const sync = () => { setPage(pageFromHash()); setMobileOpen(false) }
    window.addEventListener('hashchange', sync)
    return () => window.removeEventListener('hashchange', sync)
  }, [])

  useEffect(() => {
    document.documentElement.dataset.theme = dark ? 'dark' : 'light'
    try { localStorage.setItem('privacyshield-theme', dark ? 'dark' : 'light') } catch { /* Theme remains in memory. */ }
  }, [dark])

  useEffect(() => {
    if (detections === null || !text.trim()) return
    const controller = new AbortController()
    previewOperation.current = controller
    setPreviewError('')
    const timer = window.setTimeout(async () => {
      let pending = session.current
      try {
        if (!pending) {
          pending = api.createSession().then(result => result.session)
          session.current = pending
          const created = pending
          void created.catch(() => { if (session.current === created) session.current = null })
        }
        const key = await pending
        if (controller.signal.aborted) return
        const reviews = detections.map(({ entity, start, end, transform, decision }) => ({ entity, start, end, transform, decision }))
        const result = await api.sanitize(text, profile, reviews, key, controller.signal)
        if (!controller.signal.aborted) {
          setPreviewState({ source: text, reviews: detections, profile, result })
          setStats(value => ({ ...value, exposure: result.before }))
        }
      } catch (error) {
        if (!controller.signal.aborted) setPreviewError(errorMessage(error))
      }
    }, 140)
    return () => { window.clearTimeout(timer); controller.abort() }
  }, [detections, profile, retry, text])

  function navigate(next: Page) {
    setPage(next)
    setMobileOpen(false)
    if (page !== next) {
      window.location.hash = next
      window.scrollTo(0, 0)
      requestAnimationFrame(() => document.getElementById('main')?.focus())
    }
  }

  function abortSource() {
    sourceOperation.current?.abort()
    previewOperation.current?.abort()
    setScanning(false)
    setUploading(false)
  }

  function releasePdf() {
    const job = pdfOperation.current
    pdfOperation.current = null
    if (job?.id) void api.discardPdf(job.id).catch(() => {})
  }

  function applyExtractedText(value: string) {
    const input = limitText(value, maxText)
    setText(input.value)
    setExample('')
    setDetections(null)
    setSelected('')
    setPreviewState(null)
    setPreviewError('')
    setAlert(input.clipped ? { kind: 'notice', text: 'Text was shortened to the scan limit. Use smaller sections to review the full original.' } : null)
  }

  function replaceText(value: string, exampleId = '', keepPdf = false) {
    abortSource()
    if (!keepPdf) releasePdf()
    lastExtractedText.current = ''
    userEditedDuringImport.current = false
    setDocumentImport(null)
    const input = limitText(value, maxText)
    setText(input.value)
    setExample(exampleId)
    setDetections(null)
    setSelected('')
    setPreviewState(null)
    setPreviewError('')
    setAlert(input.clipped ? { kind: 'notice', text: 'Text was shortened to the scan limit. Use smaller sections to review the full original.' } : null)
  }

  function editText(value: string) {
    if (uploading || documentImport?.pdf) {
      userEditedDuringImport.current = true
    }
    if (uploading) {
      applyExtractedText(value)
      return
    }
    if (!value) {
      replaceText('')
      return
    }
    previewOperation.current?.abort()
    setScanning(false)
    const input = limitText(value, maxText)
    setText(input.value)
    setExample('')
    setDetections(null)
    setSelected('')
    setPreviewState(null)
    setPreviewError('')
    setAlert(input.clipped ? { kind: 'notice', text: 'Text was shortened to the scan limit. Use smaller sections to review the full original.' } : null)
  }

  function chooseProfile(next: ProfileId) {
    if (scanning) {
      sourceOperation.current?.abort()
      setScanning(false)
    }
    setProfile(next)
    setEnabled(null)
    setThreshold(catalog?.profiles.find(item => item.id === next)?.threshold ?? 0.4)
  }

  function load(id: string) {
    const value = examples.find(item => item.id === id)
    if (!value) return
    replaceText(value.text, id)
    chooseProfile(value.profile)
    navigate('workspace')
    setAlert({ kind: 'notice', text: 'Fictional example loaded. Scan to find its sensitive spans.' })
  }

  async function scan() {
    if (!text.trim() || !catalog) return
    sourceOperation.current?.abort()
    setUploading(false)
    const controller = new AbortController()
    sourceOperation.current = controller
    setScanning(true)
    setAlert(null)
    try {
      const result = await api.analyze(text, profile, categories, threshold, transform, controller.signal)
      if (controller.signal.aborted) return
      const manual = detections?.filter(item => item.source === 'manual') ?? []
      const previous = new Map(detections?.filter(item => item.source === 'engine').map(item => [keyOf(item), item]))
      const auto = result.detections.filter(item => !manual.some(mark => mark.start < item.end && mark.end > item.start)).map(item => {
        const reviewed = previous.get(keyOf(item))
        return reviewed ? { ...item, entity: reviewed.entity, decision: reviewed.decision, transform: reviewed.transform } : item
      })
      const combined = [...manual, ...auto].sort((a, b) => a.start - b.start)
      setDetections(combined)
      setSelected(combined[0] ? keyOf(combined[0]) : '')
      setStats(value => ({ ...value, scans: value.scans + 1 }))
    } catch (error) {
      if (!controller.signal.aborted) setAlert({ kind: 'error', text: errorMessage(error) })
    } finally {
      if (!controller.signal.aborted) setScanning(false)
    }
  }

  async function upload(file: File) {
    const fileEnding = file.name.toLowerCase().split('.').at(-1)
    sourceOperation.current?.abort()
    releasePdf()
    setScanning(false)
    setUploading(false)
    setAlert(null)
    function importError(message: string) {
      setDocumentImport({ name: file.name, size: file.size, status: 'error', message })
    }
    if (fileEnding !== 'txt' && fileEnding !== 'pdf' && fileEnding !== 'docx' && fileEnding !== 'csv'
      && fileEnding !== 'png' && fileEnding !== 'jpg' && fileEnding !== 'jpeg') {
      importError('Choose a PDF, DOCX, TXT, CSV, PNG, or JPEG file.'); return
    }
    if (file.size > (catalog?.max_upload ?? 5 * 1024 * 1024)) {
      importError('The document exceeds the 5 MB upload limit. Split it into smaller files.'); return
    }
    const controller = new AbortController()
    sourceOperation.current = controller
    lastExtractedText.current = ''
    userEditedDuringImport.current = false
    setUploading(true)
    setDocumentImport({ name: file.name, size: file.size, status: 'extracting', message: 'Opening the document locally…' })
    try {
      if (fileEnding === 'pdf') {
        const job = { cancelling: false, id: undefined as string | undefined }
        pdfOperation.current = job
        const started = await api.startPdf(file, controller.signal)
        job.id = started.id
        if (controller.signal.aborted) {
          await api.discardPdf(started.id)
          return
        }
        if (job.cancelling) await api.cancelPdf(started.id)
        await watchPdf(started.id, { name: file.name, size: file.size }, controller)
        return
      }
      const result = await api.extract(file, fileEnding, controller.signal, progress => {
        if (controller.signal.aborted) return
        const { phase, completed, total } = progress
        const message = phase === 'opening' ? 'Opening the document locally…'
          : phase === 'ocr' ? 'Reading image text with OCR · page ' + (completed + 1) + ' of ' + total
          : phase === 'text' ? 'Reading embedded text · page ' + (completed + 1) + ' of ' + total
          : completed + ' of ' + total + ' pages processed'
        setDocumentImport({ name: file.name, size: file.size, status: 'extracting', message, progress })
      })
      if (controller.signal.aborted) return
      replaceText(result.text)
      setDocumentImport({ name: file.name, size: file.size, status: 'ready', message: result.warnings.join(' ') || 'Text extracted locally. Review it in the editor, then scan.' })
    } catch (error) {
      if (!controller.signal.aborted) importError(errorMessage(error))
    } finally {
      if (!controller.signal.aborted) setUploading(false)
    }
  }

  function pdfMessage(pdf: PdfJob) {
    const activePage = pdf.current_page ?? (pdf.completed + 1)
    switch (pdf.phase) {
      case 'uploaded': return 'Upload complete. Waiting for the local document worker…'
      case 'analyzing': return 'Analyzing document…'
      case 'text': return 'Extracting native text · page ' + activePage + ' of ' + pdf.total
      case 'ocr': return 'OCR processing: page ' + activePage + ' of ' + pdf.total
      case 'page': return pdf.completed + ' of ' + pdf.total + ' pages processed'
      case 'combining': return 'Combining extracted text…'
      default: return 'Extraction complete.'
    }
  }

  async function watchPdf(id: string, file: { name: string; size: number }, controller: AbortController) {
    while (!controller.signal.aborted) {
      let pdf: PdfJob
      try {
        pdf = await api.pdfStatus(id, controller.signal)
      } catch (error) {
        if (!(error instanceof LocalConnectionError) || controller.signal.aborted) throw error
        setDocumentImport(previous => previous && { ...previous, message: 'Reconnecting to the local document worker…' })
        await new Promise(resolve => window.setTimeout(resolve, 900))
        continue
      }
      if (controller.signal.aborted) return
      if (pdf.text && pdf.text !== lastExtractedText.current && !userEditedDuringImport.current) {
        applyExtractedText(pdf.text)
        lastExtractedText.current = pdf.text
      }
      if (pdf.status === 'queued' || pdf.status === 'running') {
        setDocumentImport({ ...file, status: 'extracting', message: pdfMessage(pdf), pdf })
        await new Promise(resolve => window.setTimeout(resolve, 210))
        continue
      }
      if (pdfOperation.current?.id === id) pdfOperation.current.cancelling = false
      if (pdf.status === 'complete') {
        setDocumentImport({ ...file, status: 'ready', pdf, message: ['Extraction complete.', ...pdf.warnings].join(' ') })
        releasePdf()
      } else {
        const status = pdf.status === 'failed' ? 'error' : 'ready'
        const heading = pdf.status === 'cancelled' ? 'Extraction cancelled.'
          : pdf.status === 'partial' ? 'Extraction finished with partial results.' : 'Extraction failed.'
        setDocumentImport({
          ...file, status, pdf,
          message: [heading, pdf.error, ...pdf.warnings].filter(Boolean).join(' '),
        })
      }
      return
    }
  }

  async function cancelUpload() {
    const job = pdfOperation.current
    if (!job) {
      sourceOperation.current?.abort()
      setUploading(false)
      setDocumentImport(null)
      return
    }
    if (job.cancelling) return
    job.cancelling = true
    try {
      if (job.id) await api.cancelPdf(job.id)
    } catch (error) {
      job.cancelling = false
      setAlert({ kind: 'error', text: errorMessage(error) })
    }
  }

  async function retryPage(pageNumber: number) {
    const id = pdfOperation.current?.id
    if (!id || !documentImport || uploading) return
    const file = { name: documentImport.name, size: documentImport.size }
    const controller = new AbortController()
    sourceOperation.current?.abort()
    sourceOperation.current = controller
    setUploading(true)
    setAlert(null)
    try {
      await api.retryPdf(id, pageNumber)
      await watchPdf(id, file, controller)
    } catch (error) {
      if (!controller.signal.aborted) setAlert({ kind: 'error', text: errorMessage(error) })
    } finally {
      if (!controller.signal.aborted) setUploading(false)
    }
  }

  function applyManual({ start, end }: { start: number; end: number }, entity: string) {
    const overlaps = detections?.filter(item => item.start < end && item.end > start) ?? []
    if (overlaps.some(item => item.start < start || item.end > end)) {
      setAlert({ kind: 'notice', text: 'Include the entire highlighted value when marking text that overlaps a detection.' }); return
    }
    const item: Detection = { start, end, entity, value: Array.from(text).slice(start, end).join(''), source: 'manual',
      confidence: 1, decision: 'accepted', transform }
    setDetections([...(detections ?? []).filter(value => !overlaps.includes(value)), item].sort((a, b) => a.start - b.start))
    setSelected(keyOf(item))
    setAlert(null)
  }

  function changeResponse(value: string) {
    responseOperation.current?.abort()
    setRestoring(false)
    const input = limitText(value, maxRestoreText)
    setResponse(input.value)
    setRestored(null)
    if (input.clipped) setAlert({ kind: 'notice', text: 'The response was shortened to the restore limit. Restore shorter sections to keep the full reply.' })
  }

  async function runRestore() {
    if (!response.trim() || !session.current) return
    const controller = new AbortController()
    responseOperation.current?.abort()
    responseOperation.current = controller
    setRestoring(true)
    setAlert(null)
    try {
      const key = await session.current
      if (controller.signal.aborted) return
      const result = await api.restore(response, key, controller.signal)
      if (controller.signal.aborted) return
      setRestored(result)
      setStats(value => ({ ...value, restored: value.restored + result.restored }))
    } catch (error) {
      if (!controller.signal.aborted) setAlert({ kind: 'error', text: errorMessage(error) })
    } finally {
      if (!controller.signal.aborted) setRestoring(false)
    }
  }

  async function clear() {
    clearDialog.current?.close()
    const pending = session.current
    session.current = null
    replaceText('')
    changeResponse('')
    setStats({ scans: 0, restored: 0 })
    setWorkspaceKey(value => value + 1)
    try {
      if (pending) await api.clearSession(await pending)
      if (!session.current) setAlert({ kind: 'success', text: 'Session cleared.' })
    } catch {
      if (!session.current) setAlert({ kind: 'error', text: 'Browser data was cleared. The local map could not be reached and expires after 30 minutes of inactivity.' })
    }
  }

  async function copy(value: string, message: string) {
    try {
      await navigator.clipboard.writeText(value)
      setAlert({ kind: 'success', text: message })
    } catch {
      setAlert({ kind: 'notice', text: 'Clipboard access is unavailable. Select and copy the text using your keyboard.' })
    }
  }

  if (page === 'overview' || page === 'guide') {
    return <Landing catalog={catalog} local={local === 'ready'} load={load} launch={() => navigate('workspace')}
      liveExample={() => { replaceText(walkthroughText); chooseProfile('general'); navigate('workspace') }} />
  }

  return <Shell page={page} navigate={navigate} profile={profile} setProfile={chooseProfile} catalog={catalog}
    local={local} dark={dark} toggleDark={() => setDark(value => !value)} clear={() => clearDialog.current?.showModal()}
    mobileOpen={mobileOpen} toggleMobile={() => setMobileOpen(value => !value)}>
    {local === 'failed' && <div className="notice error" role="status"><AlertCircle size={18} />The local detector is unavailable. Start the service or rerun setup if the model needs to be installed.</div>}
    {alert && <div className={`notice ${alert.kind}`} role={alert.kind === 'error' ? 'alert' : 'status'}>
      {alert.kind === 'success' ? <Check size={18} /> : alert.kind === 'error' ? <AlertCircle size={18} /> : <Info size={18} />}
      <span>{alert.text}</span><button className="icon-button" aria-label="Dismiss message" onClick={() => setAlert(null)}><X size={16} /></button>
    </div>}
    {page === 'workspace' && <><Workspace key={workspaceKey} text={text} setText={editText} catalog={catalog}
      detections={detections} selected={selected} setSelected={setSelected}
      update={(key, changes) => setDetections(items => items?.map(item => keyOf(item) === key ? { ...item, ...changes } : item) ?? null)}
      manual={applyManual} scan={scan} scanning={scanning} upload={upload} uploading={uploading} documentImport={documentImport}
      cancelUpload={() => void cancelUpload()} retryPage={pageNumber => void retryPage(pageNumber)}
      load={load} local={local === 'ready' && Boolean(catalog)} preview={preview} previewError={previewError}
      retryPreview={() => setRetry(value => value + 1)} copy={copy} proceed={() => navigate('restore')} />
      <div className="workspace-session" aria-label="Current session"><span>{stats.scans} scans</span><span>{stats.exposure?.count ?? 0} reviewed sensitive spans</span><span>{stats.restored} placeholders restored</span></div></>}
    {page === 'restore' && <RestorePage input={response} change={changeResponse} result={restored} limit={maxRestoreText} busy={restoring}
      run={runRestore} copy={copy} demo={() => changeResponse(demoReply)} demoText={Boolean(demoReply)} active={Boolean(session.current)} />}
    {page === 'profiles' && <Profiles catalog={catalog} profile={profile} select={chooseProfile} settings={() => navigate('settings')} />}
    {page === 'settings' && <SettingsPage catalog={catalog} enabled={categories} setEnabled={setEnabled} threshold={threshold} setThreshold={setThreshold}
      transform={transform} setTransform={setTransform} dark={dark} toggleDark={() => setDark(value => !value)} clear={() => clearDialog.current?.showModal()} />}
    <dialog className="confirm" ref={clearDialog} aria-labelledby="clear-title">
      <h2 id="clear-title">Clear this session?</h2><p>The prompts, responses, and placeholder map will be removed. Previously shared placeholders will no longer restore in this workspace.</p>
      <div className="flex justify-end gap-2"><button className="button" onClick={() => clearDialog.current?.close()}>Cancel</button>
        <button className="button primary" onClick={() => void clear()}>Clear all session data</button></div>
    </dialog>
  </Shell>
}


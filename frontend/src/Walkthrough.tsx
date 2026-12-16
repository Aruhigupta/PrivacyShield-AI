import { useEffect, useRef, useState } from 'react'
import { ArrowLeft, ArrowRight, Check, ChevronDown, FileText, LockKeyhole, Pause, Play, RotateCcw, ScanLine } from 'lucide-react'
import { api, errorMessage } from './api'
import { Guardian } from './Guardian'
import type { Catalog, Detection } from './types'

export const walkthroughText = 'Full name: Leena Rao\nEmail: leena@example.org\nPAN: LRNPA4268Q\nMobile: +91 81024 19365\nBank account: 285610934271\nProject Finch · Request a short payment summary.'

const titles = ['Import', 'Detect', 'Review', 'Protect', 'Share', 'Restore'] as const
const poses = ['observe', 'detect', 'review', 'protect', 'share', 'restore'] as const
const captions = [
  ['Bring in the original', 'Drop a PDF, image, or document into the workspace, or paste the text yourself. Selectable pages keep their native text. Scanned pages go through local OCR.'],
  ['Find the sensitive values', 'The local detector combines pretrained English NLP, Presidio recognizers, context, and format or checksum validation. You can run the real engine on this fictional file.'],
  ['Decide what can leave', 'Check each match, dismiss a false positive, and mark details the detector missed. Sometimes a project name is as sensitive as an account number.'],
  ['Replace the selected identifiers', 'One source value and category reuse one placeholder per session. Detected exposure reflects the reviewed information flagged in this example.'],
  ['Share the protected prompt', 'Copy the protected text to your chosen AI tool. Your original document and the restoration mapping stay in the local workspace.'],
  ['Restore the reply locally', 'Paste the reply back into PrivacyShield. Exact placeholders recover their source values in the same session. Unknown or changed tokens are reported.'],
]

function LiveText({ detections }: { detections: Detection[] }) {
  const points = Array.from(walkthroughText)
  let end = 0
  return <pre className="walk-document">{detections.map(detection => {
    const before = points.slice(end, detection.start).join('')
    end = detection.end
    return <span key={detection.start}>{before}<mark title={detection.entity}>{detection.value}</mark></span>
  })}{points.slice(end).join('')}</pre>
}

export function Walkthrough({ catalog, start }: { catalog: Catalog | null; start: () => void }) {
  const [step, setStep] = useState(0)
  const [playing, setPlaying] = useState(false)
  const [emailProtected, setEmailProtected] = useState(true)
  const [manual, setManual] = useState(false)
  const [falsePositive, setFalsePositive] = useState(true)
  const [matches, setMatches] = useState<Detection[] | null>(null)
  const [liveScore, setLiveScore] = useState<number | null>(null)
  const [pending, setPending] = useState(false)
  const [failure, setFailure] = useState('')
  const request = useRef<AbortController | null>(null)
  useEffect(() => () => request.current?.abort(), [])
  useEffect(() => {
    if (!playing) return
    const timer = window.setTimeout(() => {
      if (step === titles.length - 1) setPlaying(false)
      else setStep(step + 1)
    }, 4800)
    return () => window.clearTimeout(timer)
  }, [playing, step])

  function select(index: number) {
    setPlaying(false)
    setStep(index)
  }

  async function detect() {
    setPlaying(false)
    const controller = new AbortController()
    request.current?.abort()
    request.current = controller
    setFailure('')
    setPending(true)
    try {
      const profile = catalog?.profiles.find(item => item.id === 'general')
      const result = await api.analyze(walkthroughText, 'general', profile?.categories ?? [], profile?.threshold ?? .4, 'placeholder', controller.signal)
      setMatches(result.detections)
      setLiveScore(result.exposure.score)
    } catch (error) {
      if (!controller.signal.aborted) setFailure(errorMessage(error))
    } finally {
      if (!controller.signal.aborted) setPending(false)
    }
  }

  const masked = 'Full name: [[PERSON_01]]\nEmail: ' + (emailProtected ? '[[EMAIL_01]]' : 'leena@example.org') +
    '\nPAN: [[PAN_01]]\nMobile: [[MOBILE_01]]\nBank account: [[BANK_01]]\n' +
    (manual ? '[[PRIVATE_01]]' : 'Project Finch') + ' · ' +
    (falsePositive ? '[[REVIEW_01]]' : 'Request') + ' a short payment summary.'
  const [title, description] = captions[step]

  return <section className="story-section walkthrough" id="how-it-works" aria-labelledby="walk-title">
    <div className="story-heading"><div><p className="story-eyebrow">How it works</p><h2 id="walk-title">Follow the information.</h2></div>
      <p>Six steps from a confidential document to a useful reply. The walkthrough uses fictional values.</p></div>
    <div className="walk-shell">
      <nav className="walk-tabs" aria-label="Walkthrough stages">{titles.map((name, index) => <button key={name} type="button"
        aria-current={step === index ? 'step' : undefined} onClick={() => select(index)}><span>{String(index + 1).padStart(2, '0')}</span>{name}</button>)}</nav>
      <div className="walk-body">
        <div className="walk-copy">
          <Guardian pose={poses[step]} />
          <h3>{title}</h3><p>{description}</p>
          {step === 1 && <><button className="story-button outlined" onClick={detect} disabled={pending || !catalog}><ScanLine size={16} />{pending ? 'Scanning locally…' : 'Run live detection'}</button>
            {failure && <p role="alert">{failure}</p>}
            {matches && <p role="status">{matches.length} detections from the live engine · exposure {liveScore}/100</p>}</>}
          {step === 5 && <button className="story-button outlined" onClick={start}>Try this text in Workspace <ArrowRight size={16} /></button>}
        </div>
        <div className="walk-stage" key={step}>
          <div className="stage-label"><FileText size={16} /> {step === 1 && matches ? 'Live detections on fictional text' : 'Fictional walkthrough'}</div>
          {step === 0 && <LiveText detections={[]} />}
          {step === 1 && <>
            {matches === null ? <pre className="walk-document scan-sweep">Full name: <mark>Leena Rao</mark>{'\n'}Email: <mark>leena@example.org</mark>{'\n'}PAN: <mark>LRNPA4268Q</mark>{'\n'}Mobile: <mark>+91 81024 19365</mark>{'\n'}Account: <mark>285610934271</mark></pre>
              : <><LiveText detections={matches} /><div className="walk-results">{matches.slice(0, 8).map(item => <span key={item.start}>{catalog?.categories.find(category => category.id === item.entity)?.label ?? item.entity} · {Math.round(item.confidence * 100)}%</span>)}</div></>}
          </>}
          {step === 2 && <div className="walk-review">
            <p><Check size={16} /> Name, PAN, mobile and bank account selected</p>
            <label><input type="checkbox" checked={emailProtected} onChange={event => setEmailProtected(event.target.checked)} /> Protect <strong>leena@example.org</strong></label>
            <label><input type="checkbox" checked={!falsePositive} onChange={event => setFalsePositive(!event.target.checked)} /> Dismiss <strong>Request</strong> as a false positive</label>
            <label><input type="checkbox" checked={manual} onChange={event => setManual(event.target.checked)} /> Manually protect <strong>Project Finch</strong></label>
          </div>}
          {step === 3 && <><pre className="walk-document protect-sweep">{masked}</pre>
            <div className="walk-exposure"><span>Illustrative detected exposure</span><strong>100 → {emailProtected ? 0 : 13}<small> / 100</small></strong><p>Exposure scores are review aids. Breach probability depends on additional factors.</p></div></>}
          {step === 4 && <div className="walk-share"><div><LockKeyhole size={18} /><strong>Local workspace</strong><p>Original values and token mapping</p></div><ArrowRight className="share-arrow" /><div><FileText size={18} /><strong>External AI tool</strong><p>Only the text you choose to paste</p></div><pre>{masked}</pre></div>}
          {step === 5 && <div className="walk-restored"><span>AI reply with a placeholder</span><pre>[[PERSON_01]], here is the requested payment summary.</pre><ChevronDown size={18} /><span>Reply restored on this device</span><pre><mark>Leena Rao</mark>, here is the requested payment summary.</pre></div>}
        </div>
      </div>
      <div className="walk-controls">
        <button className="story-button outlined" aria-label={playing ? 'Pause walkthrough' : 'Play walkthrough'} onClick={() => {
          if (!playing && step === titles.length - 1) setStep(0)
          setPlaying(!playing)
        }}>{playing ? <Pause size={16} /> : <Play size={16} />}{playing ? 'Pause' : 'Play'}</button>
        <button className="story-button outlined" aria-label="Replay walkthrough" onClick={() => { setStep(0); setPlaying(true) }}><RotateCcw size={15} />Replay</button>
        <span aria-live={playing ? 'off' : 'polite'}>{titles[step]} · {step + 1} of {titles.length}</span>
        <button className="story-button outlined" aria-label="Previous stage" onClick={() => select(step - 1)} disabled={step === 0}><ArrowLeft size={17} /></button>
        <button className="story-button outlined" aria-label="Next stage" onClick={() => select(step + 1)} disabled={step === titles.length - 1}><ArrowRight size={17} /></button>
      </div>
    </div>
  </section>
}


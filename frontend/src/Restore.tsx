import { AlertCircle, Check, Copy, FileKey2, FileText, LoaderCircle, RotateCcw, Sparkles } from 'lucide-react'
import { PageHeading, WorkflowTrack } from './Dashboard'
import type { Restored } from './types'

export function RestorePage({ input, change, result, limit, busy, run, copy, demo, demoText, active }: {
  input: string; change: (text: string) => void; result: Restored | null; limit: number; busy: boolean;
  run: () => void; copy: (text: string, message: string) => void; demo: () => void; demoText: boolean; active: boolean
}) {
  return <>
    <PageHeading title="Response restore" description="Paste the AI reply to replace known placeholders with their original values on this device." />
    <WorkflowTrack current="restore" />
    <div className="info-banner"><FileKey2 size={20} /><div><strong>Use the same session</strong><p>Keep the placeholder text intact when you share a prompt. This session’s temporary mapping makes restoration possible.</p></div></div>
    <div className="editors">
      <section className="panel editor-panel">
        <div className="editor-header"><span className="editor-icon"><FileText size={19} /></span><div><h2>AI response</h2><p>Paste the reply from your AI tool</p></div></div>
        <div className="editor-toolbar">{demoText ?
          <button className="button small" onClick={demo}><Sparkles size={16} />Load fictional AI reply</button> :
          <span className="muted text-sm">Scan the Business email example to try a fictional reply.</span>}</div>
        <textarea className="editor-text restore-text" spellCheck={false} aria-label="AI response" placeholder="Paste an AI response containing your session placeholders…" value={input} onChange={event => change(event.target.value)} />
        <div className="editor-footer"><span>{Array.from(input).length.toLocaleString()} / {limit.toLocaleString()} characters</span>
          <button className="button primary" disabled={!input.trim() || busy || !active} onClick={run}>
            {busy ? <LoaderCircle className="spin" size={17} /> : <RotateCcw size={17} />} {busy ? 'Restoring…' : 'Restore placeholders'}
          </button></div>
      </section>
      <section className="panel editor-panel">
        <div className="editor-header"><span className="editor-icon safe"><FileKey2 size={19} /></span><div><h2>Restored response</h2><p>Contains the original private information</p></div></div>
        <div className="editor-toolbar"><button className="button small" disabled={!result?.text} onClick={() => result && copy(result.text, 'Restored response copied.')}><Copy size={15} />Copy restored response</button></div>
        {result ? <textarea className="editor-text restore-text" readOnly aria-label="Restored response" value={result.text} /> :
          <div className="editor-text restore-text editor-empty"><FileKey2 size={30} /><strong>Your restored response will appear here</strong><p>Recognized placeholders are replaced in this workspace.</p></div>}
        <div className="editor-footer">
          {result ? <span className="badge okay"><Check size={14} />{result.restored} restored</span> : <span>Ready when your AI reply arrives</span>}
          {result && <span>Review where you paste this response.</span>}
        </div>
      </section>
    </div>
    {result && result.warnings.length > 0 && <section className="info-banner warning" role="status"><AlertCircle size={20} /><div>
      <strong>Some placeholders were left as-is</strong><p>These tokens were changed, unrecognized, or issued in a different session.</p>
      <ul>{result.warnings.map(token => <li key={token}><code>{token}</code></li>)}</ul>
    </div></section>}
  </>
}


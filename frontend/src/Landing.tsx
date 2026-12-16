import { ArrowDown, ArrowRight, BriefcaseBusiness, FileText, GraduationCap, HeartPulse, Landmark, LockKeyhole, Menu, X } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import type { Catalog } from './types'
import { examples } from './examples'
import { HeroTransfer } from './Guardian'
import { Walkthrough } from './Walkthrough'

const useCases = [
  { name: 'Student', icon: GraduationCap, file: 'Scholarship application', task: 'Improve the personal statement', data: 'Student ID, home address, personal email', risk: 'A copied application can reveal identity details that create opportunities for impersonation and targeted phishing.' },
  { name: 'Employee', icon: BriefcaseBusiness, file: 'Internal sales notes', task: 'Summarize themes from customer feedback', data: 'Client names, employee IDs, project names', risk: 'Confidential projects and customer records can leave company systems, with contractual and reputational consequences.' },
  { name: 'Bank customer', icon: Landmark, file: 'Bank statement', task: 'Group spending by category', data: 'Account number, PAN, transaction references', risk: 'Account and identification details can make financial fraud and convincing social engineering easier.' },
  { name: 'Patient', icon: HeartPulse, file: 'Discharge summary', task: 'Explain unfamiliar medical terms', data: 'Patient ID, date of birth, contact details', risk: 'Personal identifiers can link medical history to a specific patient, raising privacy and compliance concerns.' },
]

const stats = [
  { value: 4.44, digits: 2, prefix: '$', suffix: 'M', label: 'Average global cost of a data breach across incidents studied by IBM.', source: 'IBM Cost of a Data Breach Report · 2025', url: 'https://www.ibm.com/think/x-force/2025-cost-of-a-data-breach-navigating-ai' },
  { value: 34.8, digits: 1, prefix: '', suffix: '%', label: 'Share of corporate data entered into AI tools classified as sensitive in Cyberhaven’s observed sample.', source: 'Cyberhaven AI Adoption & Risk Report · Q2 2025', url: 'https://info.cyberhaven.com/hubfs/Content%20PDF/Cyberhaven%20Labs%20-%202025%20AI%20Adoption%20%26%20Risk%20Report.pdf#page=11' },
  { value: 22.68, digits: 2, prefix: '', suffix: ' lakh', label: 'Cybersecurity incidents reported in India in 2024, across incident types.', source: 'Press Information Bureau, Government of India · 2025', url: 'https://www.pib.gov.in/PressReleasePage.aspx?PRID=2176146' },
]

const technology = [
  { name: 'Extract', heading: 'Read the document on this device', body: 'Text, CSV and DOCX use local parsers. PDFs try embedded text page by page. PDFium renders pages that need OCR, and RapidOCR reads their images locally with ONNX Runtime.' },
  { name: 'Detect', heading: 'Combine language and identifier signals', body: 'spaCy en_core_web_sm 3.8.0 identifies names, places and dates. Presidio 2.2.366 and PrivacyShield rules add emails, phones, payments and Indian identifiers including Aadhaar, PAN and GSTIN.' },
  { name: 'Validate', heading: 'Check context and explain exposure', body: 'Presidio starts spaCy matches at a default confidence of 0.85. Pattern recognizers start from rule-specific scores. Context and checksums can raise a match score or reject an invalid identifier. Exposure weights reviewed categories, repeats and combinations.' },
  { name: 'Protect', heading: 'Apply the user’s decisions', body: 'Review, ignore or mark values before exporting. Presidio executes the selected transformations. PrivacyShield assigns stable, category-specific placeholders and keeps a mapping in memory for this session.' },
  { name: 'Restore', heading: 'Resolve unchanged placeholders locally', body: 'Exact tokens in a pasted reply recover their originals from the same session. The user shares and retrieves the AI text. The document pipeline and detector run locally without an online language model.' },
]

const methods = [
  ['Manual redaction', 'Read the source and remove values by hand.', 'Usually review by hand', 'Typically removed'],
  ['Pattern-based redaction', 'Match predefined formats such as email and phone.', 'Often rule configuration', 'Usually masked or replaced'],
  ['Document anonymization', 'Transform documents for release or internal use.', 'Varies by workflow', 'Varies by transformation'],
  ['PrivacyShield AI', 'Combine NLP, rules, context and local OCR.', 'Review each match and its exposure', 'Restore exact tokens in AI replies'],
]

function Statistic({ item }: { item: typeof stats[number] }) {
  const node = useRef<HTMLDivElement>(null)
  const [display, setDisplay] = useState(item.value)
  useEffect(() => {
    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches || !node.current || !('IntersectionObserver' in window)) return
    let frame = 0
    const observer = new IntersectionObserver(entries => {
      if (!entries[0]?.isIntersecting) return
      observer.disconnect()
      const start = performance.now()
      function animate(now: number) {
        const ratio = Math.min(1, (now - start) / 680)
        setDisplay(item.value * (1 - (1 - ratio) ** 3))
        if (ratio < 1) frame = requestAnimationFrame(animate)
      }
      frame = requestAnimationFrame(animate)
    }, { threshold: .35 })
    observer.observe(node.current)
    return () => { observer.disconnect(); cancelAnimationFrame(frame) }
  }, [item.value])
  return <div className="story-stat" ref={node}>
    <strong aria-label={item.prefix + item.value + item.suffix}>{item.prefix}{display.toFixed(item.digits)}{item.suffix}</strong>
    <p>{item.label}</p><a href={item.url} target="_blank" rel="noreferrer">{item.source} <ArrowRight size={13} /></a>
  </div>
}

export function Landing({ launch, liveExample, load, catalog, local }: {
  launch: () => void; liveExample: () => void; load: (id: string) => void; catalog: Catalog | null; local: boolean
}) {
  const [useCase, setUseCase] = useState(0)
  const [tech, setTech] = useState(0)
  const [menu, setMenu] = useState(false)
  const active = useCases[useCase]
  const anchors = [['The Problem', 'problem'], ['How It Works', 'how-it-works'], ['Features', 'features'], ['Our Technology', 'technology']]

  useEffect(() => {
    if (window.location.hash === '#guide' || window.location.hash === '#how-it-works') {
      requestAnimationFrame(() => document.getElementById('how-it-works')?.scrollIntoView())
    }
  }, [])

  return <div className="story" id="product-home">
    <a className="story-skip" href="#story-main">Skip to content</a>
    <header className="story-header"><div className="story-container story-header-inner">
      <a className="story-logo" href="#product-home"><img src="/shield.svg" width="35" height="35" alt="" /> PrivacyShield<span> AI</span></a>
      <button className="story-menu story-button outlined" onClick={() => setMenu(!menu)} aria-expanded={menu} aria-controls="story-navigation" aria-label={menu ? 'Close menu' : 'Open navigation'}>{menu ? <X size={20} /> : <Menu size={20} />}</button>
      <nav id="story-navigation" aria-label="Product navigation" className={menu ? 'story-nav open' : 'story-nav'}>
        {anchors.map(([label, id]) => <a href={'#' + id} key={id} onClick={() => setMenu(false)}>{label}</a>)}
        <button className="story-button dark" onClick={launch}>Launch Workspace <ArrowRight size={16} /></button>
      </nav>
    </div></header>
    <main id="story-main">
      <section className="story-hero story-container">
        <div><p className="story-eyebrow"><LockKeyhole size={15} /> On-device privacy for AI prompts</p>
          <h1>Protect your identity before sharing with AI.</h1>
          <p className="story-lede">Find and protect sensitive information in documents, emails and prompts before sharing them with an external AI tool.</p>
          <div className="story-actions"><button className="story-button dark" onClick={launch}>Protect My Data <ArrowRight size={17} /></button>
            <a className="story-button outlined" href="#how-it-works">See How It Works <ArrowDown size={16} /></a></div>
        </div>
        <HeroTransfer />
      </section>
      <div className="story-container">
        <section className="story-section" id="problem">
          <div className="story-heading"><div><p className="story-eyebrow">The problem</p><h2>The task needs less than the file contains.</h2></div>
            <p>AI tools can often summarize, classify or rewrite content without exact identities, account numbers or contact details.</p></div>
          <div className="scenario-panel">
            <nav aria-label="Examples of sensitive information">{useCases.map((item, index) => <button key={item.name} aria-pressed={useCase === index} onClick={() => setUseCase(index)}><item.icon size={19} />{item.name}<ArrowRight size={15} /></button>)}</nav>
            <div className="scenario-content" key={active.name}><FileText size={24} /><h3>{active.file}</h3>
              <dl><div><dt>The task</dt><dd>{active.task}</dd></div><div><dt>Extra details in the file</dt><dd>{active.data}</dd></div></dl>
              <p>{active.risk}</p></div>
          </div>
          <div className="story-stats">{stats.map(item => <Statistic key={item.source} item={item} />)}</div>
          <div className="research-context">
            <div className="risk-chart" aria-label="Cyberhaven sensitive data share for three reporting years">
              <h3>Sensitive share in Cyberhaven’s sample</h3>
              {[['2023', 10.7], ['2024', 27.4], ['2025', 34.8]].map(([year, amount]) => <div key={year}><span>{year}</span><meter aria-label={String(year) + ' sensitive share, percent'} min={0} max={100} value={Number(amount)} /><strong>{amount}%</strong></div>)}
              <a href={stats[1].url} target="_blank" rel="noreferrer">Cyberhaven Labs · Q2 2025 <ArrowRight size={13} /></a>
            </div>
            <p>These sources describe different populations and outcomes. IBM measured general breach costs. Cyberhaven classified observed AI inputs. India’s incident count covers cybersecurity incidents overall.</p>
          </div>
        </section>
        <Walkthrough catalog={catalog} start={liveExample} />
        <section className="story-section" id="features">
          <div className="story-heading"><div><p className="story-eyebrow">Features</p><h2>Choose what the AI receives.</h2></div><p>Review local detections, protect the values you select, then restore those values when the reply comes back.</p></div>
          <div className="comparison-wrap" tabIndex={0} aria-label="Comparison of redaction approaches">
            <table><thead><tr><th>Approach</th><th>How it identifies values</th><th>Human review</th><th>What happens afterward</th></tr></thead><tbody>
              {methods.map(row => <tr key={row[0]}><th scope="row">{row[0]}</th>{row.slice(1).map(value => <td key={value}>{value}</td>)}</tr>)}
            </tbody></table>
          </div>
          <p className="comparison-note">The first three rows describe common workflow patterns. Individual tools vary.</p>
        </section>
        <section className="story-section" id="technology">
          <div className="story-heading"><div><p className="story-eyebrow">Our technology</p><h2>From pixels to protected text.</h2></div><p>Inspect the local pipeline from document intake through restoration.</p></div>
          <div className="tech-board"><nav aria-label="Technology pipeline">
            {technology.map((item, index) => <button key={item.name} aria-pressed={index === tech} onClick={() => setTech(index)}>{item.name}<ArrowRight size={15} /></button>)}
          </nav><div className="tech-detail" key={tech}><h3>{technology[tech].heading}</h3><p>{technology[tech].body}</p></div></div>
          <div className="evaluation-line"><div><strong>89.08% F1</strong><span>Exact spans · 60 held-out synthetic prompts</span></div><div><strong>42 of 42</strong><span>Exact round trips with unchanged tokens</span></div>
            <p>Presidio supplies the recognizer framework and transformations. PrivacyShield adds OCR, India-focused rules, interactive review, scoring and session restoration. The detector uses the published spaCy model as supplied. Results describe the synthetic test set.</p></div>
        </section>
        <section className="story-section demo-sector"><div><p className="story-eyebrow">Try a sample</p><h2>Open a fictional document.</h2></div><div className="demo-links">{examples.map(item => <button key={item.id} onClick={() => load(item.id)}>{item.title} <ArrowRight size={15} /></button>)}</div></section>
      </div>
    </main>
    <footer className="story-footer"><div className="story-container"><a className="story-logo" href="#product-home"><img src="/shield.svg" width="31" height="31" alt="" /> PrivacyShield<span> AI</span></a><span>{local ? 'Local processing' : 'Local Windows workspace'} · PrivacyShield AI — Local Privacy Engine</span><button className="story-button outlined" onClick={launch}>Launch Workspace <ArrowRight size={16} /></button></div></footer>
  </div>
}


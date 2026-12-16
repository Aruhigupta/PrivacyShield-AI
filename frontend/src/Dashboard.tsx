import {
  Activity, ArrowRight, Banknote, BriefcaseBusiness, Check, ChevronRight, CircleHelp, ClipboardList, FileKey2,
  Fingerprint, HeartPulse, LayoutDashboard, ListFilter, LockKeyhole, Menu,
  Monitor, Moon, RotateCcw, ScanLine, Settings, Shield, ShieldCheck,
  Sun, Tags, Upload,
} from 'lucide-react'
import type { ReactNode } from 'react'
import type { Catalog, Page, ProfileId, Transform } from './types'
import { transformations } from './types'

const navigation = [
  { id: 'overview', label: 'Overview', icon: LayoutDashboard },
  { id: 'workspace', label: 'Privacy Workspace', icon: ScanLine },
  { id: 'restore', label: 'Response Restore', icon: RotateCcw },
  { id: 'profiles', label: 'Privacy Profiles', icon: ListFilter },
  { id: 'guide', label: 'How It Works', icon: CircleHelp },
  { id: 'settings', label: 'Settings', icon: Settings },
] as const

const profileIcons = { general: Shield, personal: Fingerprint, financial: Banknote, healthcare: HeartPulse, business: BriefcaseBusiness }

type ShellProps = {
  page: Page
  navigate: (page: Page) => void
  profile: ProfileId
  setProfile: (profile: ProfileId) => void
  catalog: Catalog | null
  local: 'checking' | 'ready' | 'failed'
  dark: boolean
  toggleDark: () => void
  clear: () => void
  mobileOpen: boolean
  toggleMobile: () => void
  children: ReactNode
}

export function Shell(props: ShellProps) {
  return <div className="shell">
    <a href="#main" className="skip">Skip to main content</a>
    {props.mobileOpen && <button className="scrim" aria-label="Close navigation" onClick={props.toggleMobile} />}
    <header className="product-header">
      <div className="product-header-inner">
      <button className="brand" onClick={() => props.navigate('overview')} aria-label="PrivacyShield AI overview">
        <img src="/shield.svg" alt="" width="36" height="36" />
        <strong>PrivacyShield<span className="brand-ai"> AI</span></strong>
      </button>
      <button className="icon-button mobile-menu" aria-label={props.mobileOpen ? 'Close menu' : 'Open navigation'} aria-controls="app-navigation" aria-expanded={props.mobileOpen} onClick={props.toggleMobile}><Menu size={21} /></button>
      <nav id="app-navigation" className={'product-nav ' + (props.mobileOpen ? 'mobile-open' : '')} aria-label="Main navigation">
        {navigation.map(item => <button className={'nav-item ' + (item.id === props.page ? 'active' : '')}
          key={item.id} onClick={() => props.navigate(item.id)} title={item.label}
          aria-current={item.id === props.page ? 'page' : undefined}>
          <item.icon size={19} strokeWidth={1.8} /><span>{item.label}</span>
        </button>)}
      </nav>
      </div>
    </header>
    <div className="shell-body">
      <header className="topbar">
        <div className="engine-credit"><LockKeyhole size={15} /><span>PrivacyShield AI — Local Privacy Engine</span></div>
        <div className="top-actions">
          <span className={'connection ' + props.local} role="status"><span />{props.local === 'ready' ? 'Local processing' : props.local === 'checking' ? 'Connecting' : 'Detector unavailable'}</span>
          <label className="top-profile"><Shield size={16} /><span className="sr-only">Active privacy profile</span>
            <select value={props.profile} onChange={event => props.setProfile(event.target.value as ProfileId)} disabled={!props.catalog}>
              {props.catalog?.profiles.map(profile => <option key={profile.id} value={profile.id}>{profile.label}</option>) ?? <option value="general">General</option>}
            </select>
          </label>
          <button className="icon-button toggle-theme" aria-label={props.dark ? 'Use light theme' : 'Use dark theme'} onClick={props.toggleDark}>
            {props.dark ? <Sun size={18} /> : <Moon size={18} />}
          </button>
          <button className="button small clear-button" aria-label="Clear session" onClick={props.clear}><RotateCcw size={15} /><span>Clear session</span></button>
        </div>
      </header>
      <main id="main" className="main" tabIndex={-1}>{props.children}</main>
    </div>
  </div>
}

export function PageHeading({ title, description }: { title: string; description: string }) {
  return <div className="page-heading"><h1>{title}</h1><p>{description}</p></div>
}

const stages = [
  { id: 'import', label: 'Import', icon: Upload }, { id: 'detect', label: 'Detect', icon: ScanLine },
  { id: 'review', label: 'Review', icon: ClipboardList }, { id: 'protect', label: 'Protect', icon: ShieldCheck },
  { id: 'restore', label: 'Restore', icon: FileKey2 },
] as const

export function WorkflowTrack({ current }: { current: typeof stages[number]['id'] }) {
  const position = stages.findIndex(stage => stage.id === current)
  return <ol className="workflow-track" aria-label="Privacy workflow">{stages.map((stage, index) => <li key={stage.id}
    className={index < position ? 'done' : ''} aria-current={stage.id === current ? 'step' : undefined}>
    <span>{index < position ? <Check size={15} /> : <stage.icon size={15} />}</span>{stage.label}
  </li>)}</ol>
}

export function Profiles({ catalog, profile, select, settings }: {
  catalog: Catalog | null; profile: ProfileId; select: (id: ProfileId) => void; settings: () => void
}) {
  return <>
    <PageHeading title="Privacy profiles" description="Choose the categories and exposure weights that fit the document you are reviewing." />
    {catalog ? <div className="profile-grid">{catalog.profiles.map(item => {
      const Icon = profileIcons[item.id]
      return <article className={'panel profile-card ' + (item.id === profile ? 'selected' : '')} key={item.id}>
        <div className="flex items-center justify-between gap-2"><div className="stat-icon"><Icon size={21} /></div>{item.id === profile && <span className="badge okay"><Check size={13} /> Active</span>}</div>
        <h2>{item.label}</h2><p>{item.description}</p>
        <div className="tags">{Object.entries(item.weights).map(([group, factor]) => <span key={group}>{group} ×{factor}</span>)}
          {Object.keys(item.weights).length === 0 && <span>Standard weights</span>}</div>
        <button className="button" onClick={() => select(item.id)} disabled={item.id === profile}>{item.id === profile ? 'Current profile' : 'Use profile'}</button>
      </article>
    })}</div> : <div className="panel block-panel">The local service must be online to load privacy profiles.</div>}
    <div className="panel privacy-strip"><div className="stat-icon"><Settings size={19} /></div><div><h2>Fine-tune detection</h2>
      <p>Customize categories, the confidence threshold and default transformations for new scans.</p></div>
      <button className="button" onClick={settings}>Open settings<ChevronRight size={16} /></button>
    </div>
  </>
}

export function SettingsPage({ catalog, enabled, setEnabled, threshold, setThreshold, transform, setTransform, dark, toggleDark, clear }: {
  catalog: Catalog | null; enabled: string[]; setEnabled: (value: string[]) => void; threshold: number; setThreshold: (value: number) => void;
  transform: Transform; setTransform: (value: Transform) => void; dark: boolean; toggleDark: () => void; clear: () => void
}) {
  const groups = [...new Set(catalog?.categories.map(item => item.group) ?? [])].filter(group => group !== 'Other')
  return <>
    <PageHeading title="Settings" description="Adjust how scans start and manage the data held in this session." />
    <div className="settings-grid">
      <section className="panel block-panel"><div className="card-heading"><Tags size={19} /><div><h2>Detection categories</h2><p>Changes apply to the next scan. You can mark any category manually.</p></div></div>
        {!catalog && <p>The category catalog will appear when the local service is online.</p>}
        {groups.map(group => <fieldset className="category-settings" key={group}><legend>{group}</legend>
          {catalog?.categories.filter(category => category.group === group).map(category => <label key={category.id}>
            <input type="checkbox" checked={enabled.includes(category.id)} onChange={event => setEnabled(event.target.checked ? [...enabled, category.id] : enabled.filter(item => item !== category.id))} /> {category.label}
          </label>)}
        </fieldset>)}
      </section>
      <div className="settings-side">
        <section className="panel block-panel"><div className="card-heading"><Activity size={19} /><div><h2>Scan preferences</h2><p>Apply to subsequent scans.</p></div></div>
          <label className="setting-label" htmlFor="threshold">Minimum confidence <strong>{Math.round(threshold * 100)}%</strong></label>
          <input id="threshold" className="threshold" type="range" min="0.05" max="0.95" step="0.05" value={threshold} onChange={event => setThreshold(Number(event.target.value))} />
          <label className="setting-label" htmlFor="default-transform">Default transformation</label>
          <select id="default-transform" className="select full" value={transform} onChange={event => setTransform(event.target.value as Transform)}>
            {transformations.map(item => <option key={item.id} value={item.id}>{item.label}</option>)}
          </select>
          <p className="muted text-sm mt-2">{transformations.find(item => item.id === transform)?.description}</p>
        </section>
        <section className="panel block-panel"><div className="card-heading"><Monitor size={19} /><div><h2>Appearance</h2><p>{dark ? 'Dark' : 'Light'} theme is active.</p></div></div>
          <button className="button" onClick={toggleDark}>{dark ? <Sun size={16} /> : <Moon size={16} />}{dark ? 'Use light theme' : 'Use dark theme'}</button>
        </section>
        <section className="panel block-panel"><div className="card-heading"><RotateCcw size={19} /><div><h2>Session data</h2><p>Clear the prompt, response and temporary placeholder map.</p></div></div>
          <button className="button" onClick={clear}>Clear session</button>
        </section>
      </div>
    </div>
  </>
}

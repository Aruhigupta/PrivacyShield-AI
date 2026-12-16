type Pose = 'observe' | 'detect' | 'review' | 'protect' | 'share' | 'restore'

export function Guardian({ pose = 'protect' }: { pose?: Pose }) {
  const alert = pose === 'detect' || pose === 'observe'
  return <svg className={'guardian guardian-' + pose} viewBox="0 0 190 188" fill="none" aria-hidden="true">
    <path d="M97 12 159 38v55c0 37-27 65-62 79-35-14-62-42-62-79V38Z" fill="#10272c" stroke="#7de2ca" strokeWidth="2"/>
    <path d="M97 24 148 46v47c0 29-19 52-51 68-32-16-51-39-51-68V46Z" fill="#18373b" stroke="#2b6460"/>
    <path d="M97 34 59 51v17m76-17L97 34" stroke="#6dbcae" strokeWidth="2" strokeLinecap="round"/>
    <path d="M51 100H32l-9 11m121-11h16l11-13" stroke="#5ca99a" strokeWidth="2" strokeLinecap="round"/>
    <rect x="56" y="67" width="82" height="44" rx="19" fill="#091b23" stroke="#68b9ad" strokeWidth="2"/>
    {pose === 'restore' || pose === 'protect'
      ? <path d="M73 87q6-9 12 0m24 0q6-9 12 0" stroke="#b8f6e8" strokeWidth="3" strokeLinecap="round"/>
      : <><circle cx={alert ? 77 : 80} cy="87" r={alert ? 4.5 : 3.5} fill="#a1efde"/><circle cx={alert ? 114 : 115} cy="87" r={alert ? 4.5 : 3.5} fill="#a1efde"/></>}
    <path d={alert ? "M94 98h7" : "M91 96q6 7 13 0"} stroke="#93e8d6" strokeWidth="1.5" strokeLinecap="round"/>
    <path d="M90 130l5 5 10-11" stroke="#76dcc6" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round"/>
    <circle cx="22" cy="112" r="4" fill="#adefe0"/><circle cx="172" cy="86" r="4" fill="#adefe0"/>
  </svg>
}

export function HeroTransfer() {
  return <figure className="hero-transfer" aria-label="Illustration of a fictional prompt becoming protected">
    <figcaption><span>Document preview</span><span>Fictional data</span></figcaption>
    <div className="transfer-canvas">
      <svg className="transfer-path" viewBox="0 0 560 280" preserveAspectRatio="none" aria-hidden="true">
        <path d="M12 131h110l25-28h90m85 0h86l29 40h112M22 162h120l25 28h224l44-26h90" fill="none" stroke="#37605a" strokeDasharray="4 7"/>
        <path className="transfer-signal" d="M12 131h110l25-28h90m85 0h86l29 40h112" fill="none" stroke="#83efcc" strokeWidth="2"/>
        <circle cx="147" cy="103" r="4" fill="#9bdfcd"/><circle cx="408" cy="103" r="4" fill="#9bdfcd"/>
      </svg>
      <div className="transfer-paper transfer-in"><span>Original</span><i/><i/><strong>Leena Rao</strong><i/><small>leena@example.org</small></div>
      <div className="transfer-guardian"><Guardian /></div>
      <div className="transfer-paper transfer-out"><span>Protected</span><i/><i/><strong>[[PERSON_…]]</strong><i/><small>[[EMAIL_…]]</small></div>
    </div>
    <div className="transfer-footer"><span><i/> Local processing</span><span>Original values stay in the workspace</span></div>
  </figure>
}


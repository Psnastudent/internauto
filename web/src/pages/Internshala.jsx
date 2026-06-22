import { useEffect, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  Bot, User, Lock, FileText, Key, Hash, Eye, EyeOff, BookOpen,
  Play, Square, Loader2, AlertCircle, CheckCircle2, MessageSquare,
  Trash2, Mail,
} from 'lucide-react'
import { api } from '../lib/api'
import {
  Reveal, SectionHead, Field, TextInput, Button, Pill, FileDrop, Card,
} from '../components/ui.jsx'

export default function Internshala() {
  // form
  const [email, setEmail]       = useState('')
  const [password, setPassword] = useState('')
  const [showPwd, setShowPwd]   = useState(false)
  const [apiKey, setApiKey]     = useState(() => localStorage.getItem('gemini_api_key') || '')
  const [target, setTarget]     = useState(20)
  const [perCat, setPerCat]     = useState(8)
  const [dryRun, setDryRun]     = useState(false)
  const [headless, setHeadless] = useState(true)
  const [autoMail, setAutoMail] = useState(false)

  // resume + session
  const [resumeFile, setResumeFile] = useState(null)
  const [resumeStatus, setResumeStatus] = useState({ uploaded: false })
  const [sessionFile, setSessionFile]   = useState(null)
  const [sessionState, setSessionState] = useState({ session_uploaded: false, session_cached: false })

  // run state
  const [running, setRunning] = useState(false)
  const [error, setError]     = useState('')
  const [events, setEvents]   = useState([])
  const [counts, setCounts]   = useState({ applied: 0, skipped: 0, failed: 0 })
  const [summary, setSummary] = useState(null)
  const abortRef = useRef(null)

  // ── lifecycle
  useEffect(() => {
    api.resumeStatus().then(setResumeStatus).catch(() => {})
    api.internshalaState().then(setSessionState).catch(() => {})
  }, [])

  useEffect(() => {
    if (apiKey) localStorage.setItem('gemini_api_key', apiKey)
  }, [apiKey])

  const uploadResume = async () => {
    if (!resumeFile) return
    try {
      const r = await api.uploadResume(resumeFile)
      setResumeStatus({ uploaded: true, size: r.size })
    } catch (e) {
      setError(`Resume upload failed: ${e.message}`)
    }
  }

  const uploadSession = async () => {
    if (!sessionFile) return
    try {
      const r = await api.sessionUpload(sessionFile)
      setSessionState((s) => ({ ...s, session_uploaded: true, cookies: r.cookies }))
    } catch (e) {
      setError(`Session upload failed: ${e.message}`)
    }
  }

  const clearSession = async () => {
    await api.sessionClear()
    setSessionFile(null)
    const s = await api.internshalaState()
    setSessionState(s)
  }

  const start = async () => {
    setError(''); setEvents([]); setSummary(null)
    setCounts({ applied: 0, skipped: 0, failed: 0 })

    if (!resumeStatus.uploaded && resumeFile) await uploadResume()
    if (!resumeStatus.uploaded && !resumeFile) {
      setError('Please upload your resume first.'); return
    }
    if (!email || !password) {
      setError('Internshala email and password are required.'); return
    }
    if (!apiKey) {
      setError('Provide your Gemini API key (needed to generate answers).'); return
    }

    if (sessionFile && !sessionState.session_uploaded) await uploadSession()

    setRunning(true)
    const ctrl = new AbortController()
    abortRef.current = ctrl

    try {
      for await (const ev of api.streamInternshala({
        email,
        password,
        gemini_api_key: apiKey,
        target,
        per_category: perCat,
        dry_run: dryRun,
        headless,
        auto_mail: autoMail,
      }, ctrl.signal)) {
        setEvents((prev) => [...prev, { ...ev, _at: Date.now() }])
        if (ev.kind === 'job_done') {
          setCounts((c) => {
            const status = ev.status === 'applied' ? 'applied'
              : ev.status === 'skipped' ? 'skipped' : 'failed'
            return { ...c, [status]: (c[status] || 0) + 1 }
          })
        }
        if (ev.kind === 'done' || ev.kind === 'summary') {
          setSummary(ev)
        }
        if (ev.kind === 'fatal') {
          setError(ev.error || 'Unknown error')
        }
      }
    } catch (e) {
      if (e.name !== 'AbortError') setError(e.message)
    } finally {
      setRunning(false)
      abortRef.current = null
    }
  }

  const stop = () => {
    abortRef.current?.abort()
  }

  return (
    <div className="container-x py-10 md:py-14">
      <Reveal>
        <SectionHead
          eyebrow="Page 2 · Internshala auto-apply"
          title="Apply to Internshala internships automatically"
          sub="Plug in your Internshala credentials and (optionally) a browser session log — JobCraft logs in, harvests matching internships, AI-answers every application question, and submits them."
        />
      </Reveal>

      <div className="grid lg:grid-cols-[440px_1fr] gap-6">
        {/* ─── Form ─── */}
        <Reveal>
          <Card>
            <h2 className="font-semibold text-ink mb-1">Run setup</h2>
            <p className="text-[0.78rem] text-muted mb-5">
              Credentials never leave your machine — they're sent only to the local backend.
            </p>

            <div className="space-y-4">
              <Field label="Resume (PDF)" required hint={
                resumeStatus.uploaded
                  ? `Already uploaded · ${(resumeStatus.size / 1024).toFixed(1)} KB`
                  : 'Used to tailor the cover letter and answer questions.'
              }>
                <FileDrop accept="application/pdf" file={resumeFile} onFile={setResumeFile}
                          hint="Drop a PDF here" />
                {resumeFile && !resumeStatus.uploaded && (
                  <Button variant="ghost" icon={FileText} className="mt-2 w-full" onClick={uploadResume}>
                    Upload to server
                  </Button>
                )}
              </Field>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                <Field label="Internshala email" required>
                  <div className="relative">
                    <User size={15} className="absolute left-3 top-1/2 -translate-y-1/2 text-muted" />
                    <TextInput
                      type="email"
                      autoComplete="username"
                      placeholder="you@example.com"
                      value={email}
                      onChange={(e) => setEmail(e.target.value)}
                      className="pl-9"
                    />
                  </div>
                </Field>
                <Field label="Password" required>
                  <div className="relative">
                    <Lock size={15} className="absolute left-3 top-1/2 -translate-y-1/2 text-muted" />
                    <TextInput
                      type={showPwd ? 'text' : 'password'}
                      autoComplete="current-password"
                      value={password}
                      onChange={(e) => setPassword(e.target.value)}
                      className="pl-9 pr-9"
                    />
                    <button
                      type="button"
                      onClick={() => setShowPwd((v) => !v)}
                      className="absolute right-2.5 top-1/2 -translate-y-1/2 text-muted hover:text-ink"
                    >
                      {showPwd ? <EyeOff size={15} /> : <Eye size={15} />}
                    </button>
                  </div>
                </Field>
              </div>

              <Field
                label="Browser session log (optional)"
                hint={
                  <span>
                    Skips re-login and captchas.{' '}
                    <Link to="/guide/session" className="text-accent hover:underline inline-flex items-center gap-0.5">
                      <BookOpen size={11} /> How to export
                    </Link>
                  </span>
                }
              >
                <FileDrop
                  accept=".json,application/json"
                  file={sessionFile}
                  onFile={setSessionFile}
                  hint="session.json (cookies + storage_state)"
                />
                <div className="mt-2 flex items-center gap-2 flex-wrap">
                  {sessionFile && !sessionState.session_uploaded && (
                    <Button variant="ghost" className="!py-1.5 !px-3 !text-[0.78rem]" onClick={uploadSession}>
                      Upload session
                    </Button>
                  )}
                  {(sessionState.session_uploaded || sessionState.session_cached) && (
                    <Pill tone="success">
                      <CheckCircle2 size={11} />{' '}
                      {sessionState.session_uploaded ? 'Uploaded session' : 'Cached session'}
                    </Pill>
                  )}
                  {(sessionState.session_uploaded || sessionState.session_cached) && (
                    <Button
                      variant="ghost" icon={Trash2}
                      className="!py-1.5 !px-3 !text-[0.78rem]"
                      onClick={clearSession}
                    >
                      Clear
                    </Button>
                  )}
                </div>
              </Field>

              <Field
                label="Gemini API key"
                required
                hint="Used to generate cover letters and answer questions."
              >
                <div className="relative">
                  <Key size={15} className="absolute left-3 top-1/2 -translate-y-1/2 text-muted" />
                  <TextInput
                    type="password"
                    placeholder="AIza…"
                    value={apiKey}
                    onChange={(e) => setApiKey(e.target.value)}
                    className="pl-9"
                  />
                </div>
              </Field>

              <div className="grid grid-cols-2 gap-3">
                <Field label="Target applications" required>
                  <div className="relative">
                    <Hash size={15} className="absolute left-3 top-1/2 -translate-y-1/2 text-muted" />
                    <TextInput
                      type="number" min={1} max={100}
                      value={target}
                      onChange={(e) => setTarget(Number(e.target.value) || 10)}
                      className="pl-9"
                    />
                  </div>
                </Field>
                <Field label="Links per category">
                  <TextInput
                    type="number" min={1} max={30}
                    value={perCat}
                    onChange={(e) => setPerCat(Number(e.target.value) || 8)}
                  />
                </Field>
              </div>

              <div className="flex flex-wrap gap-4 text-[0.84rem]">
                <Toggle label="Dry run (don't submit)" value={dryRun} onChange={setDryRun} />
                <Toggle label="Headless (hide browser)" value={headless} onChange={setHeadless} />
                <Toggle label="Auto-mail after applying" value={autoMail} onChange={setAutoMail} />
              </div>

              {error && (
                <div className="rounded-xl border border-danger/30 bg-danger/[0.06] px-3 py-2 text-[0.82rem] text-danger flex items-start gap-2">
                  <AlertCircle size={14} className="mt-0.5 flex-shrink-0" />
                  <span>{error}</span>
                </div>
              )}

              {!running ? (
                <Button icon={Play} onClick={start} className="w-full">
                  Start auto-apply
                </Button>
              ) : (
                <Button icon={Square} variant="danger" onClick={stop} className="w-full">
                  Stop
                </Button>
              )}
            </div>
          </Card>
        </Reveal>

        {/* ─── Live results ─── */}
        <Reveal delay={0.1}>
          <Card className="!p-0 overflow-hidden">
            <div className="p-5 border-b border-black/[0.05] flex items-center justify-between flex-wrap gap-3">
              <div>
                <h2 className="font-semibold text-ink">Live progress</h2>
                <p className="text-[0.78rem] text-muted">
                  {running ? 'Running…' : summary ? 'Completed.' : 'Waiting to start.'}
                </p>
              </div>
              <div className="flex items-center gap-2">
                <Pill tone="success"><CheckCircle2 size={11} /> {counts.applied} applied</Pill>
                <Pill tone="warn">{counts.skipped} skipped</Pill>
                <Pill tone="danger">{counts.failed} failed</Pill>
              </div>
            </div>

            {events.length === 0 && !running && (
              <div className="p-10 text-center text-muted">
                <Bot size={32} className="mx-auto mb-3 opacity-40" />
                <div className="text-sm">The bot's progress will stream here in real-time.</div>
              </div>
            )}

            {events.length > 0 && (
              <ul className="divide-y divide-black/[0.05] max-h-[700px] overflow-y-auto">
                {events.map((ev, i) => (
                  <EventRow key={i} ev={ev} />
                ))}
              </ul>
            )}

            {summary?.ok && summary.counts && (
              <div className="p-5 border-t border-black/[0.05] bg-success/[0.04]">
                <div className="font-semibold text-ink mb-1">Run summary</div>
                <div className="text-[0.82rem] text-muted">
                  Applied {summary.counts.applied} · Skipped {summary.counts.skipped} · Failed {summary.counts.failed}
                  {' '}· Mode: {summary.dry_run ? 'DRY-RUN' : 'LIVE'}
                </div>
              </div>
            )}
          </Card>
        </Reveal>
      </div>
    </div>
  )
}


/* ──────────────────────────────────────── */
function Toggle({ label, value, onChange }) {
  return (
    <label className="inline-flex items-center gap-2 cursor-pointer select-none">
      <span className={`relative w-10 h-5 rounded-full transition-colors ${value ? 'bg-ink' : 'bg-line'}`}>
        <span className={`absolute top-0.5 left-0.5 w-4 h-4 rounded-full bg-white shadow transition-transform ${value ? 'translate-x-5' : ''}`} />
      </span>
      <input type="checkbox" className="sr-only" checked={value} onChange={(e) => onChange(e.target.checked)} />
      <span>{label}</span>
    </label>
  )
}


/* ──────────────────────────────────────── */
function EventRow({ ev }) {
  if (ev.kind === 'login') {
    return (
      <Row icon={<User size={14} />} title="Login"
           tone={ev.status === 'ok' || ev.status === 'reused' ? 'success' : ev.status === 'failed' ? 'danger' : 'info'}>
        {ev.message}
      </Row>
    )
  }
  if (ev.kind === 'harvest_start') {
    return <Row icon={<Bot size={14} />} title="Harvest starting" tone="info">
      Scanning {ev.categories} skill categories on Internshala…
    </Row>
  }
  if (ev.kind === 'harvest') {
    return <Row icon={<Bot size={14} />} title={`[${ev.category}]`} tone="info">
      +{ev.count} new internships
    </Row>
  }
  if (ev.kind === 'harvest_done') {
    return <Row icon={<Bot size={14} />} title="Harvest complete" tone="success">
      Found {ev.total} candidate internships.
    </Row>
  }
  if (ev.kind === 'job_start') {
    return <Row icon={<Loader2 size={14} className="animate-spin" />}
                title={`[${ev.index}/${ev.total}] Evaluating`} tone="info">
      <a href={ev.url} target="_blank" rel="noopener" className="text-accent hover:underline">
        {ev.url.replace('https://internshala.com', '')}
      </a>
    </Row>
  }
  if (ev.kind === 'generate_letter') {
    return <Row icon={<Bot size={14} />} title="Generating cover letter" tone="purple">…</Row>
  }
  if (ev.kind === 'letter_ready') {
    return <Row icon={<CheckCircle2 size={14} />} title="Letter ready" tone="purple">
      {ev.length} chars · tailor-score {ev.score}/100
    </Row>
  }
  if (ev.kind === 'qa') {
    return (
      <Row icon={<MessageSquare size={14} />} title="AI-answered question" tone="pink">
        <div className="text-[0.82rem] font-medium text-ink mb-1">Q: {ev.question}</div>
        <div className="text-[0.82rem] text-muted whitespace-pre-line">A: {ev.answer}</div>
      </Row>
    )
  }
  if (ev.kind === 'job_done') {
    const tone =
      ev.status === 'applied' ? 'success'
      : ev.status === 'skipped' ? 'warn'
      : 'danger'
    return (
      <Row icon={
        ev.status === 'applied' ? <CheckCircle2 size={14} />
        : <AlertCircle size={14} />
      } title={`${ev.status.toUpperCase()}: ${ev.title || '(untitled)'}`} tone={tone}>
        {ev.company && <div className="text-[0.82rem] text-muted">{ev.company}</div>}
        {ev.reason && <div className="text-[0.78rem] text-muted/80 italic">{ev.reason}</div>}
      </Row>
    )
  }
  if (ev.kind === 'mail_skipped') {
    return <Row icon={<Mail size={14} />} title="Auto-mail" tone="info">
      Skipped — {ev.reason}
    </Row>
  }
  if (ev.kind === 'done' || ev.kind === 'summary') {
    return <Row icon={<CheckCircle2 size={14} />} title="Run complete" tone="success">
      Applied {ev.counts?.applied || 0} · Skipped {ev.counts?.skipped || 0} · Failed {ev.counts?.failed || 0}
    </Row>
  }
  if (ev.kind === 'fatal') {
    return <Row icon={<AlertCircle size={14} />} title="Fatal error" tone="danger">{ev.error}</Row>
  }
  if (ev.kind === 'start') {
    return <Row icon={<Play size={14} />} title="Starting" tone="info">
      Target {ev.target} · {ev.dry_run ? 'DRY-RUN' : 'LIVE'} · Headless: {ev.headless ? 'yes' : 'no'}
    </Row>
  }
  return null
}

function Row({ icon, title, tone = 'neutral', children }) {
  const tones = {
    neutral: 'bg-black/[0.04] text-ink/70',
    success: 'bg-success/10 text-success',
    warn:    'bg-warn/10 text-warn',
    danger:  'bg-danger/10 text-danger',
    info:    'bg-accent/10 text-accent',
    purple:  'bg-accent2/10 text-accent2',
    pink:    'bg-accent3/10 text-accent3',
  }
  return (
    <li className="p-4 flex gap-3 items-start">
      <span className={`flex-shrink-0 w-7 h-7 grid place-items-center rounded-full ${tones[tone]}`}>
        {icon}
      </span>
      <div className="min-w-0 flex-1">
        <div className="text-[0.86rem] font-medium text-ink">{title}</div>
        <div className="text-[0.82rem] text-muted mt-0.5">{children}</div>
      </div>
    </li>
  )
}

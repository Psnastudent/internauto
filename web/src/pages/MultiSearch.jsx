import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  Search, FileText, Key, Hash, Sparkles, Mail, ExternalLink,
  Copy, Send, Loader2, AlertCircle, CheckCircle2, X,
} from 'lucide-react'
import { api } from '../lib/api'
import {
  Reveal, SectionHead, Field, TextInput, TextArea, Button,
  Pill, FileDrop, Card,
} from '../components/ui.jsx'

const ALL_PLATFORMS = ['Internshala', 'LinkedIn', 'Indeed', 'Naukri', 'Internet']

const PLATFORM_TONE = {
  Internshala: 'purple', LinkedIn: 'info', Indeed: 'success', Naukri: 'pink', Internet: 'warn',
}

export default function MultiSearch() {
  // form
  const [resumeFile, setResumeFile] = useState(null)
  const [apiKey, setApiKey] = useState(() => localStorage.getItem('gemini_api_key') || '')
  const [count, setCount] = useState(15)
  const [queries, setQueries] = useState('software engineer, full stack developer, python developer')
  const [platforms, setPlatforms] = useState(ALL_PLATFORMS)
  const [minScore, setMinScore] = useState(0)

  // state
  const [resumeStatus, setResumeStatus] = useState({ uploaded: false })
  const [emailStatus, setEmailStatus] = useState({ configured: false })
  const [running, setRunning] = useState(false)
  const [error, setError] = useState('')
  const [results, setResults] = useState([])
  const [totalFound, setTotalFound] = useState(0)

  // modals
  const [qaJob, setQaJob] = useState(null)        // open the answer-suggest modal for this job
  const [mailJob, setMailJob] = useState(null)    // open the mail-send modal for this job

  useEffect(() => {
    api.resumeStatus().then(setResumeStatus).catch(() => {})
    api.emailStatus().then(setEmailStatus).catch(() => {})
  }, [])

  useEffect(() => {
    if (apiKey) localStorage.setItem('gemini_api_key', apiKey)
  }, [apiKey])

  const togglePlatform = (p) =>
    setPlatforms((cur) =>
      cur.includes(p) ? cur.filter((x) => x !== p) : [...cur, p],
    )

  const upload = async () => {
    if (!resumeFile) return
    try {
      const r = await api.uploadResume(resumeFile)
      setResumeStatus({ uploaded: true, size: r.size })
    } catch (e) {
      setError(`Resume upload failed: ${e.message}`)
    }
  }

  const search = async () => {
    setError('')
    setResults([])

    if (!resumeStatus.uploaded && resumeFile) await upload()
    if (!resumeStatus.uploaded && !resumeFile) {
      setError('Please upload your resume first.')
      return
    }
    if (!apiKey) {
      setError('Please provide your Gemini API key.')
      return
    }
    if (platforms.length === 0) {
      setError('Pick at least one platform.')
      return
    }

    setRunning(true)
    try {
      const data = await api.multiSearch({
        search_queries: queries,
        count,
        min_score: minScore,
        platforms: platforms.join(','),
        gemini_api_key: apiKey,
        fetch_details: true,
      })
      setResults(data.jobs || [])
      setTotalFound(data.total_found || 0)
    } catch (e) {
      setError(e.message)
    } finally {
      setRunning(false)
    }
  }

  return (
    <div className="container-x py-10 md:py-14">
      <Reveal>
        <SectionHead
          eyebrow="Page 1 · Multi-platform"
          title="Find internships across LinkedIn, Indeed, Naukri & Internshala"
          sub="Upload your resume, plug in your Gemini API key, choose how many you want — JobCraft ranks every listing against your resume and gives you AI-suggested answers for application questions."
        />
      </Reveal>

      <div className="grid lg:grid-cols-[420px_1fr] gap-6">
        {/* ─── Form ─── */}
        <Reveal>
          <Card>
            <h2 className="font-semibold text-ink mb-1">Search setup</h2>
            <p className="text-[0.78rem] text-muted mb-5">All inputs stay on your machine.</p>

            <div className="space-y-4">
              <Field label="Resume (PDF)" required hint={
                resumeStatus.uploaded
                  ? `Already uploaded · ${(resumeStatus.size / 1024).toFixed(1)} KB`
                  : 'Will be sent to all platforms and used as the AI knowledge base.'
              }>
                <FileDrop
                  accept="application/pdf"
                  file={resumeFile}
                  onFile={setResumeFile}
                  hint="Drop a PDF here"
                />
                {resumeFile && !resumeStatus.uploaded && (
                  <Button variant="ghost" icon={FileText} className="mt-2 w-full" onClick={upload}>
                    Upload to server
                  </Button>
                )}
              </Field>

              <Field
                label="Gemini API key"
                required
                hint={<>
                  Free key from{' '}
                  <a className="text-accent hover:underline" target="_blank" rel="noopener"
                     href="https://aistudio.google.com/app/apikey">Google AI Studio</a>.
                </>}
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

              <Field label="How many internships?" required>
                <div className="relative">
                  <Hash size={15} className="absolute left-3 top-1/2 -translate-y-1/2 text-muted" />
                  <TextInput
                    type="number" min={1} max={50}
                    value={count}
                    onChange={(e) => setCount(Number(e.target.value) || 10)}
                    className="pl-9"
                  />
                </div>
              </Field>

              <Field
                label="Search queries"
                hint="Comma-separated. We'll search each across every selected platform."
              >
                <TextArea
                  value={queries}
                  onChange={(e) => setQueries(e.target.value)}
                  rows={2}
                />
              </Field>

              <Field label="Platforms">
                <div className="flex flex-wrap gap-2">
                  {ALL_PLATFORMS.map((p) => (
                    <button
                      key={p}
                      type="button"
                      onClick={() => togglePlatform(p)}
                      className={`px-3 py-1.5 rounded-full text-[0.78rem] font-medium border transition-all ${
                        platforms.includes(p)
                          ? 'bg-ink text-white border-ink'
                          : 'bg-white/70 text-ink/75 border-line hover:border-ink/30'
                      }`}
                    >
                      {p}
                    </button>
                  ))}
                </div>
              </Field>

              <Field
                label="Minimum match score"
                hint="0–100 (set 0 to show everything, 60+ for high-quality only)."
              >
                <TextInput
                  type="number" min={0} max={100}
                  value={minScore}
                  onChange={(e) => setMinScore(Number(e.target.value) || 0)}
                />
              </Field>

              {error && (
                <div className="rounded-xl border border-danger/30 bg-danger/[0.06] px-3 py-2 text-[0.82rem] text-danger flex items-start gap-2">
                  <AlertCircle size={14} className="mt-0.5 flex-shrink-0" />
                  <span>{error}</span>
                </div>
              )}

              <Button
                icon={running ? Loader2 : Search}
                onClick={search}
                disabled={running}
                className="w-full"
              >
                <span className={running ? 'animate-pulse' : ''}>
                  {running ? 'Searching…' : 'Find internships'}
                </span>
              </Button>

              {!emailStatus.configured && (
                <div className="text-[0.72rem] text-muted bg-warn/[0.06] border border-warn/20 rounded-xl px-3 py-2">
                  Tip: <Link to="/email" className="text-accent hover:underline">set up auto-mail</Link>{' '}
                  so you can email recruiters from inside the results table.
                </div>
              )}
            </div>
          </Card>
        </Reveal>

        {/* ─── Results ─── */}
        <Reveal delay={0.1}>
          <Card className="!p-0 overflow-hidden">
            <div className="p-5 border-b border-black/[0.05] flex items-center justify-between flex-wrap gap-3">
              <div>
                <h2 className="font-semibold text-ink">Results</h2>
                <p className="text-[0.78rem] text-muted">
                  {results.length > 0
                    ? `Showing top ${results.length} of ${totalFound} matches`
                    : 'Run a search to see ranked internships here.'}
                </p>
              </div>
              {results.length > 0 && (
                <div className="flex items-center gap-2">
                  <Pill tone="info">{platforms.length} platform(s)</Pill>
                  <Pill tone="success">{totalFound} found</Pill>
                </div>
              )}
            </div>

            {running && (
              <div className="p-10 text-center text-muted">
                <Loader2 className="mx-auto animate-spin mb-3" />
                <div className="text-sm">Searching across platforms and ranking against your resume…</div>
                <div className="text-[0.72rem] mt-1">This usually takes 30–90 seconds.</div>
              </div>
            )}

            {!running && results.length === 0 && (
              <div className="p-10 text-center text-muted">
                <Search size={28} className="mx-auto mb-3 opacity-40" />
                <div className="text-sm">No results yet — fill the form and hit “Find internships”.</div>
              </div>
            )}

            {results.length > 0 && (
              <ul className="divide-y divide-black/[0.05]">
                {results.map((job, i) => (
                  <JobRow
                    key={job.url + i}
                    job={job}
                    onSuggest={() => setQaJob(job)}
                    onMail={() => setMailJob(job)}
                    emailConfigured={emailStatus.configured}
                  />
                ))}
              </ul>
            )}
          </Card>
        </Reveal>
      </div>

      {qaJob && (
        <AnswerSuggestModal
          job={qaJob}
          apiKey={apiKey}
          onClose={() => setQaJob(null)}
        />
      )}
      {mailJob && (
        <MailModal
          job={mailJob}
          onClose={() => setMailJob(null)}
          onConfigure={() => { setMailJob(null) }}
          emailConfigured={emailStatus.configured}
        />
      )}
    </div>
  )
}


/* ════════════════════════════════════════════════════════ */
/*  Job row                                                  */
/* ════════════════════════════════════════════════════════ */
function JobRow({ job, onSuggest, onMail, emailConfigured }) {
  const score = job.relevance_score || 0
  const scoreTone =
    score >= 70 ? 'success' : score >= 40 ? 'warn' : 'neutral'
  const pTone = job.platform?.startsWith('Internet') ? 'warn' : (PLATFORM_TONE[job.platform] || 'neutral')

  return (
    <li className="p-5 hover:bg-white/50 transition-colors">
      <div className="flex flex-col md:flex-row md:items-start md:justify-between gap-3">
        <div className="min-w-0 flex-1">
          <div className="flex items-center gap-2 flex-wrap mb-1">
            <Pill tone={pTone}>{job.platform}</Pill>
            {score > 0 && <Pill tone={scoreTone}>Match {score}</Pill>}
            {job.recruiter_email && <Pill tone="info">📧 recruiter email</Pill>}
          </div>
          <a
            href={job.url}
            target="_blank"
            rel="noopener"
            className="font-medium text-ink hover:text-accent transition-colors inline-flex items-center gap-1"
          >
            {job.title || '(untitled)'}
            <ExternalLink size={12} className="opacity-50" />
          </a>
          <div className="text-[0.82rem] text-muted mt-0.5">
            {job.company || 'Unknown company'} {job.location && <>· {job.location}</>}
          </div>
          {job.description && (
            <p className="text-[0.8rem] text-ink/70 mt-2 line-clamp-2">
              {job.description}
            </p>
          )}
        </div>

        <div className="flex flex-row md:flex-col gap-2 md:items-end md:w-auto">
          <Button variant="ghost" icon={Sparkles} onClick={onSuggest} className="!py-2 !px-3 !text-[0.8rem]">
            Suggest answer
          </Button>
          <Button
            variant={emailConfigured && job.recruiter_email ? 'primary' : 'ghost'}
            icon={Mail}
            onClick={onMail}
            className="!py-2 !px-3 !text-[0.8rem]"
            disabled={!job.recruiter_email && !emailConfigured}
          >
            {job.recruiter_email ? 'Mail recruiter' : 'No email found'}
          </Button>
        </div>
      </div>
    </li>
  )
}


/* ════════════════════════════════════════════════════════ */
/*  Answer-suggest modal                                     */
/* ════════════════════════════════════════════════════════ */
function AnswerSuggestModal({ job, apiKey, onClose }) {
  const [question, setQuestion] = useState('')
  const [answer, setAnswer] = useState('')
  const [loading, setLoading] = useState(false)
  const [err, setErr] = useState('')

  const generate = async () => {
    if (!question.trim()) return
    setErr(''); setAnswer(''); setLoading(true)
    try {
      const r = await api.answerSuggest(question, apiKey)
      setAnswer(r.answer || '')
    } catch (e) {
      setErr(e.message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <Modal onClose={onClose} title="AI answer for application question">
      <p className="text-[0.82rem] text-muted mb-3">
        For: <span className="font-medium text-ink">{job.title}</span>
        {job.company && <> @ {job.company}</>}
      </p>

      <Field label="Application question">
        <TextArea
          placeholder="e.g. Describe a project you built and what you learned."
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          rows={2}
        />
      </Field>

      <Button icon={loading ? Loader2 : Sparkles} onClick={generate}
              disabled={loading || !question.trim()} className="mt-3">
        <span className={loading ? 'animate-pulse' : ''}>
          {loading ? 'Generating…' : 'Generate answer'}
        </span>
      </Button>

      {err && (
        <div className="mt-3 text-[0.82rem] text-danger flex items-start gap-2">
          <AlertCircle size={14} className="mt-0.5" /> {err}
        </div>
      )}

      {answer && (
        <div className="mt-4">
          <Field label="Suggested answer" hint="Edit before pasting into the application form.">
            <TextArea value={answer} onChange={(e) => setAnswer(e.target.value)} rows={8} />
          </Field>
          <Button
            variant="ghost" icon={Copy} className="mt-2"
            onClick={() => navigator.clipboard.writeText(answer)}
          >
            Copy to clipboard
          </Button>
        </div>
      )}
    </Modal>
  )
}


/* ════════════════════════════════════════════════════════ */
/*  Mail modal                                               */
/* ════════════════════════════════════════════════════════ */
function MailModal({ job, onClose, emailConfigured }) {
  const [to, setTo] = useState(job.recruiter_email || '')
  const [subject, setSubject] = useState(`Application for ${job.title} at ${job.company}`)
  const [body, setBody] = useState(
    `Hi,\n\n` +
    `I'm writing to express my interest in the ${job.title} role at ${job.company}. ` +
    `I came across the posting on ${job.platform} (${job.url}) and my resume is attached.\n\n` +
    `I'd love the chance to discuss how my background fits the role.\n\n` +
    `Thank you for your time!\n\nBest regards`,
  )
  const [sending, setSending] = useState(false)
  const [sent, setSent] = useState(false)
  const [err, setErr] = useState('')

  if (!emailConfigured) {
    return (
      <Modal onClose={onClose} title="Set up email first">
        <p className="text-sm text-muted">
          You need to configure SMTP credentials so JobCraft can send mail on your behalf.
        </p>
        <Link to="/email" className="btn-primary mt-4 inline-flex" onClick={onClose}>
          <Mail size={16} /> Go to Email settings
        </Link>
      </Modal>
    )
  }

  const send = async () => {
    setErr(''); setSending(true)
    try {
      await api.sendEmail({ to_email: to, subject, body, attach_resume: true })
      setSent(true)
    } catch (e) {
      setErr(e.message)
    } finally {
      setSending(false)
    }
  }

  return (
    <Modal onClose={onClose} title="Send recruiter mail">
      {sent ? (
        <div className="text-center py-6">
          <CheckCircle2 size={42} className="mx-auto text-success mb-3" />
          <div className="font-medium">Sent to {to}</div>
          <Button variant="ghost" className="mt-4" onClick={onClose}>Close</Button>
        </div>
      ) : (
        <>
          <Field label="To"><TextInput value={to} onChange={(e) => setTo(e.target.value)} /></Field>
          <Field label="Subject" className="mt-3">
            <TextInput value={subject} onChange={(e) => setSubject(e.target.value)} />
          </Field>
          <Field label="Body" className="mt-3" hint="Resume is auto-attached.">
            <TextArea value={body} onChange={(e) => setBody(e.target.value)} rows={9} />
          </Field>
          {err && (
            <div className="mt-3 text-[0.82rem] text-danger flex items-start gap-2">
              <AlertCircle size={14} className="mt-0.5" /> {err}
            </div>
          )}
          <Button icon={sending ? Loader2 : Send} onClick={send}
                  disabled={sending || !to} className="mt-4">
            <span className={sending ? 'animate-pulse' : ''}>
              {sending ? 'Sending…' : 'Send email'}
            </span>
          </Button>
        </>
      )}
    </Modal>
  )
}


/* ════════════════════════════════════════════════════════ */
/*  Shared modal shell                                       */
/* ════════════════════════════════════════════════════════ */
function Modal({ title, onClose, children }) {
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-ink/40 backdrop-blur-sm"
         onClick={onClose}>
      <div className="bg-white rounded-2xl shadow-glow max-w-xl w-full max-h-[90vh] overflow-y-auto"
           onClick={(e) => e.stopPropagation()}>
        <div className="flex items-center justify-between p-5 border-b border-black/[0.05] sticky top-0 bg-white">
          <h3 className="font-semibold text-ink">{title}</h3>
          <button onClick={onClose} className="p-1 rounded-full hover:bg-black/[0.05]">
            <X size={18} />
          </button>
        </div>
        <div className="p-5">{children}</div>
      </div>
    </div>
  )
}

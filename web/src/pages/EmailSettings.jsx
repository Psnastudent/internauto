import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  Mail, Server, Lock, AtSign, Send, AlertCircle, CheckCircle2,
  Loader2, FileText,
} from 'lucide-react'
import { api } from '../lib/api'
import {
  Reveal, SectionHead, Field, TextInput, TextArea, Button, Pill, Card,
} from '../components/ui.jsx'

const PRESETS = {
  Gmail:   { smtp_host: 'smtp.gmail.com',    smtp_port: 587 },
  Outlook: { smtp_host: 'smtp.office365.com', smtp_port: 587 },
  Yahoo:   { smtp_host: 'smtp.mail.yahoo.com', smtp_port: 587 },
  Zoho:    { smtp_host: 'smtp.zoho.com',     smtp_port: 587 },
}

export default function EmailSettings() {
  const [host, setHost]     = useState('smtp.gmail.com')
  const [port, setPort]     = useState(587)
  const [email, setEmail]   = useState('')
  const [password, setPwd]  = useState('')
  const [status, setStatus] = useState({ configured: false })
  const [saving, setSaving] = useState(false)
  const [err, setErr]       = useState('')
  const [ok, setOk]         = useState('')

  const [testTo, setTestTo]       = useState('')
  const [testSubject, setSubject] = useState('JobCraft AI · test email')
  const [testBody, setBody]       = useState(
    'This is a test email from JobCraft AI. If you got this, auto-mail is working ✓',
  )
  const [sending, setSending] = useState(false)
  const [sendErr, setSendErr] = useState('')
  const [sentOk, setSentOk]   = useState('')

  useEffect(() => {
    api.emailStatus().then((s) => {
      setStatus(s)
      if (s.email) setEmail(s.email)
      if (s.smtp_host) setHost(s.smtp_host)
    }).catch(() => {})
  }, [])

  const save = async () => {
    setErr(''); setOk(''); setSaving(true)
    try {
      await api.configureEmail({
        smtp_host: host, smtp_port: port, email, password,
      })
      setOk('Email configured ✓ — JobCraft can now send mail.')
      setStatus({ configured: true, email, smtp_host: host })
      setPwd('')
    } catch (e) {
      setErr(e.message)
    } finally { setSaving(false) }
  }

  const test = async () => {
    setSendErr(''); setSentOk(''); setSending(true)
    try {
      await api.sendEmail({ to_email: testTo, subject: testSubject, body: testBody, attach_resume: false })
      setSentOk(`Sent to ${testTo} ✓`)
    } catch (e) { setSendErr(e.message) }
    finally { setSending(false) }
  }

  return (
    <div className="container-x py-10 md:py-14">
      <Reveal>
        <SectionHead
          eyebrow="Email · auto-mail"
          title="Connect your mailbox"
          sub="Once configured, JobCraft can email recruiters directly from the multi-platform results table — and auto-attach your resume."
        />
      </Reveal>

      <div className="grid lg:grid-cols-2 gap-6">
        {/* ── Configure ── */}
        <Reveal>
          <Card>
            <h2 className="font-semibold text-ink">SMTP credentials</h2>
            <div className="mt-1 mb-5 flex items-center gap-2">
              {status.configured
                ? <Pill tone="success"><CheckCircle2 size={11} /> Configured · {status.email}</Pill>
                : <Pill tone="warn">Not configured</Pill>}
            </div>

            <Field label="Preset">
              <div className="flex flex-wrap gap-2">
                {Object.entries(PRESETS).map(([name, cfg]) => (
                  <button
                    key={name}
                    type="button"
                    onClick={() => { setHost(cfg.smtp_host); setPort(cfg.smtp_port) }}
                    className={`px-3 py-1.5 rounded-full text-[0.78rem] font-medium border transition-all ${
                      host === cfg.smtp_host
                        ? 'bg-ink text-white border-ink'
                        : 'bg-white/70 text-ink/75 border-line hover:border-ink/30'
                    }`}
                  >
                    {name}
                  </button>
                ))}
              </div>
            </Field>

            <div className="grid grid-cols-[1fr_120px] gap-3 mt-4">
              <Field label="SMTP host" required>
                <div className="relative">
                  <Server size={15} className="absolute left-3 top-1/2 -translate-y-1/2 text-muted" />
                  <TextInput value={host} onChange={(e) => setHost(e.target.value)} className="pl-9" />
                </div>
              </Field>
              <Field label="Port" required>
                <TextInput
                  type="number"
                  value={port}
                  onChange={(e) => setPort(Number(e.target.value) || 587)}
                />
              </Field>
            </div>

            <Field label="Email address" required>
              <div className="relative">
                <AtSign size={15} className="absolute left-3 top-1/2 -translate-y-1/2 text-muted" />
                <TextInput
                  type="email"
                  placeholder="you@gmail.com"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  className="pl-9"
                />
              </div>
            </Field>

            <Field
              label="App password"
              required
              hint={<>
                For Gmail you need an{' '}
                <a className="text-accent hover:underline" target="_blank" rel="noopener"
                   href="https://support.google.com/accounts/answer/185833">
                  app password
                </a> (not your regular password).
              </>}
            >
              <div className="relative">
                <Lock size={15} className="absolute left-3 top-1/2 -translate-y-1/2 text-muted" />
                <TextInput
                  type="password"
                  placeholder="•••• •••• •••• ••••"
                  value={password}
                  onChange={(e) => setPwd(e.target.value)}
                  className="pl-9"
                />
              </div>
            </Field>

            {err && (
              <div className="mt-3 rounded-xl border border-danger/30 bg-danger/[0.06] px-3 py-2 text-[0.82rem] text-danger flex items-start gap-2">
                <AlertCircle size={14} className="mt-0.5" /> {err}
              </div>
            )}
            {ok && (
              <div className="mt-3 rounded-xl border border-success/30 bg-success/[0.06] px-3 py-2 text-[0.82rem] text-success flex items-start gap-2">
                <CheckCircle2 size={14} className="mt-0.5" /> {ok}
              </div>
            )}

            <Button
              icon={saving ? Loader2 : Mail}
              onClick={save}
              disabled={saving || !email || !password}
              className="mt-4"
            >
              <span className={saving ? 'animate-pulse' : ''}>
                {saving ? 'Testing & saving…' : 'Save & test connection'}
              </span>
            </Button>
          </Card>
        </Reveal>

        {/* ── Test send ── */}
        <Reveal delay={0.1}>
          <Card>
            <h2 className="font-semibold text-ink mb-1">Send a test mail</h2>
            <p className="text-[0.78rem] text-muted mb-4">
              Once SMTP works, fire a test to make sure it lands.
            </p>

            <Field label="To"><TextInput
              type="email"
              value={testTo}
              onChange={(e) => setTestTo(e.target.value)}
              placeholder="recipient@example.com"
              disabled={!status.configured}
            /></Field>

            <Field label="Subject" className="mt-3">
              <TextInput
                value={testSubject}
                onChange={(e) => setSubject(e.target.value)}
                disabled={!status.configured}
              />
            </Field>

            <Field label="Body" className="mt-3">
              <TextArea
                value={testBody}
                onChange={(e) => setBody(e.target.value)}
                rows={6}
                disabled={!status.configured}
              />
            </Field>

            {sendErr && (
              <div className="mt-3 text-[0.82rem] text-danger flex items-start gap-2">
                <AlertCircle size={14} className="mt-0.5" /> {sendErr}
              </div>
            )}
            {sentOk && (
              <div className="mt-3 text-[0.82rem] text-success flex items-start gap-2">
                <CheckCircle2 size={14} className="mt-0.5" /> {sentOk}
              </div>
            )}

            <Button
              icon={sending ? Loader2 : Send}
              onClick={test}
              disabled={!status.configured || sending || !testTo}
              className="mt-4"
            >
              <span className={sending ? 'animate-pulse' : ''}>
                {sending ? 'Sending…' : 'Send test'}
              </span>
            </Button>

            <div className="mt-6 pt-6 border-t border-black/[0.06]">
              <div className="text-[0.78rem] text-muted mb-2">Next step</div>
              <Link to="/" className="btn-ghost inline-flex">
                <FileText size={16} /> Back to Multi-platform search
              </Link>
            </div>
          </Card>
        </Reveal>
      </div>
    </div>
  )
}

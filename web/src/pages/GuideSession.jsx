import { Link } from 'react-router-dom'
import { ArrowLeft, Cookie, ShieldCheck, AlertTriangle, Download } from 'lucide-react'
import { Reveal, SectionHead, Card } from '../components/ui.jsx'

export default function GuideSession() {
  return (
    <div className="container-x py-10 md:py-14 max-w-3xl">
      <Reveal>
        <Link to="/internshala"
              className="inline-flex items-center gap-1 text-[0.82rem] text-muted hover:text-ink mb-4">
          <ArrowLeft size={14} /> Back to Internshala auto-apply
        </Link>
        <SectionHead
          eyebrow="Guide"
          title="How to export your browser session log"
          sub="A session file is a JSON snapshot of your cookies so the bot can resume your logged-in Internshala session — no captcha, no fresh login."
        />
      </Reveal>

      <Reveal>
        <Card>
          <h2 className="font-semibold text-ink flex items-center gap-2 mb-3">
            <Cookie size={18} /> Method 1 · EditThisCookie (easiest)
          </h2>
          <ol className="list-decimal pl-6 space-y-2 text-[0.92rem] text-ink/80">
            <li>
              Install the{' '}
              <a className="text-accent hover:underline" target="_blank" rel="noopener"
                 href="https://chrome.google.com/webstore/detail/editthiscookie/fngmhnnpilhplaeedifhccceomclgfbg">
                EditThisCookie
              </a>{' '}
              extension (or{' '}
              <a className="text-accent hover:underline" target="_blank" rel="noopener"
                 href="https://chrome.google.com/webstore/detail/cookie-editor/hlkenndednhfkekhgcdicdfddnkalmdm">
                Cookie-Editor
              </a>{' '}
              — same idea).
            </li>
            <li>
              Open <code className="bg-black/[0.06] px-1.5 py-0.5 rounded text-[0.85em]">https://internshala.com</code>{' '}
              and log in.
            </li>
            <li>Click the extension icon → click <b>Export</b> (the floppy / arrow icon).</li>
            <li>It copies the cookies as JSON. Paste that into a new file named <code>session.json</code>.</li>
            <li>Upload that file in the Internshala page's <i>Browser session log</i> field.</li>
          </ol>
        </Card>
      </Reveal>

      <Reveal delay={0.05}>
        <Card className="mt-6">
          <h2 className="font-semibold text-ink flex items-center gap-2 mb-3">
            <Download size={18} /> Method 2 · Chrome DevTools (no extension)
          </h2>
          <ol className="list-decimal pl-6 space-y-2 text-[0.92rem] text-ink/80">
            <li>Log into Internshala in Chrome.</li>
            <li>Press <kbd className="px-1.5 py-0.5 rounded bg-black/[0.06] border border-black/[0.06] text-[0.82em]">F12</kbd> to open DevTools.</li>
            <li>Go to <b>Application</b> → <b>Cookies</b> → <code>https://internshala.com</code>.</li>
            <li>
              In the console paste this and press Enter:
              <pre className="mt-2 p-3 bg-ink text-white/90 rounded-xl text-[0.78rem] font-mono overflow-x-auto">{`copy(JSON.stringify({
  cookies: document.cookie.split('; ').map(c => {
    const [name, ...rest] = c.split('=');
    return {
      name, value: rest.join('='),
      domain: '.internshala.com', path: '/'
    };
  }),
  origins: []
}, null, 2))`}</pre>
            </li>
            <li>Now your clipboard has the session JSON — paste into a new <code>session.json</code> file and upload it.</li>
          </ol>
          <div className="mt-3 text-[0.78rem] text-muted">
            Note: this only grabs non-HttpOnly cookies. For the most reliable session,
            prefer Method 1.
          </div>
        </Card>
      </Reveal>

      <Reveal delay={0.1}>
        <Card className="mt-6">
          <h2 className="font-semibold text-ink flex items-center gap-2 mb-3">
            <ShieldCheck size={18} /> Method 3 · Playwright storage_state (most reliable)
          </h2>
          <p className="text-[0.92rem] text-ink/80 mb-3">
            If you've run the bot once via the included Python script, it auto-saves a{' '}
            <code className="bg-black/[0.06] px-1.5 py-0.5 rounded text-[0.85em]">session.json</code>{' '}
            file in <code className="bg-black/[0.06] px-1.5 py-0.5 rounded text-[0.85em]">internshala-bot/</code>.
            Re-upload that and you're done.
          </p>
          <p className="text-[0.92rem] text-ink/80">
            To capture a fresh one from the command line:
          </p>
          <pre className="mt-2 p-3 bg-ink text-white/90 rounded-xl text-[0.78rem] font-mono overflow-x-auto">{`# from internshala-bot/
python -c "from playwright.sync_api import sync_playwright as p
with p() as pw:
    b = pw.chromium.launch(headless=False)
    c = b.new_context(); pg = c.new_page()
    pg.goto('https://internshala.com/login/user')
    input('Log in in the browser, then press Enter…')
    c.storage_state(path='session.json')"`}</pre>
        </Card>
      </Reveal>

      <Reveal delay={0.15}>
        <div className="mt-6 rounded-2xl border border-warn/30 bg-warn/[0.05] p-5 flex items-start gap-3">
          <AlertTriangle size={18} className="text-warn flex-shrink-0 mt-0.5" />
          <div className="text-[0.88rem] text-ink/80">
            <div className="font-medium text-ink">Security note</div>
            Your session log is the digital equivalent of being logged in. Don't share it,
            don't commit it, and rotate it (re-login) periodically. JobCraft keeps it locally,
            but treat it like a password.
          </div>
        </div>
      </Reveal>
    </div>
  )
}

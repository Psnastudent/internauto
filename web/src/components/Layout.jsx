import { NavLink, Outlet, Link } from 'react-router-dom'
import { Search, Bot, Mail, ExternalLink } from 'lucide-react'

export default function Layout() {
  return (
    <div className="min-h-screen flex flex-col">
      {/* ───── Aurora background blobs ───── */}
      <div className="fixed inset-0 -z-10 overflow-hidden pointer-events-none">
        <div className="aurora animate-aurora"
          style={{ background: '#6366F1', width: 520, height: 520, top: -120, left: -160 }} />
        <div className="aurora animate-aurora"
          style={{
            background: '#EC4899', width: 460, height: 460,
            bottom: -140, right: -120, animationDelay: '-6s',
          }} />
        <div className="aurora animate-aurora"
          style={{
            background: '#8B5CF6', width: 380, height: 380,
            top: '40%', left: '50%', transform: 'translate(-50%, -50%)',
            animationDelay: '-12s', opacity: 0.35,
          }} />
      </div>

      <Nav />
      <main className="flex-1">
        <Outlet />
      </main>
      <Footer />
    </div>
  )
}

function Nav() {
  const link = ({ isActive }) =>
    `inline-flex items-center gap-2 px-4 py-2 rounded-full text-[0.92rem] font-medium transition-all ${
      isActive
        ? 'bg-ink text-white shadow-glow'
        : 'text-ink/75 hover:bg-white/60 hover:text-ink'
    }`

  return (
    <header className="sticky top-0 z-30 border-b border-black/[0.06] bg-white/55 backdrop-blur-xl">
      <div className="container-x flex items-center justify-between py-4">
        <Link to="/" className="flex items-center gap-2 group">
          <div className="w-9 h-9 rounded-xl bg-gradient-to-br from-accent via-accent2 to-accent3 grid place-items-center text-white font-bold shadow-glow">
            J
          </div>
          <div className="leading-tight">
            <div className="h-display text-xl">JobCraft AI</div>
            <div className="text-[0.62rem] uppercase tracking-[0.2em] text-muted">
              find · auto-apply · mail
            </div>
          </div>
        </Link>

        <nav className="flex items-center gap-1">
          <NavLink to="/" end className={link}>
            <Search size={15} /> Multi-platform
          </NavLink>
          <NavLink to="/internshala" className={link}>
            <Bot size={15} /> Internshala
          </NavLink>
          <NavLink to="/email" className={link}>
            <Mail size={15} /> Email
          </NavLink>
        </nav>
      </div>
    </header>
  )
}

function Footer() {
  return (
    <footer className="border-t border-black/[0.06] mt-20 py-8 text-sm text-muted bg-white/40 backdrop-blur-sm">
      <div className="container-x flex flex-col md:flex-row items-center justify-between gap-3">
        <div className="flex items-center gap-2">
          <span className="font-semibold text-ink">JobCraft AI</span>
          <span>— internship search, automated.</span>
        </div>
        <div className="flex items-center gap-4">
          <a
            href="https://internshala.com"
            target="_blank"
            rel="noopener"
            className="inline-flex items-center gap-1 hover:text-ink transition-colors"
          >
            Internshala <ExternalLink size={12} />
          </a>
          <a
            href="https://aistudio.google.com/app/apikey"
            target="_blank"
            rel="noopener"
            className="inline-flex items-center gap-1 hover:text-ink transition-colors"
          >
            Gemini API key <ExternalLink size={12} />
          </a>
        </div>
      </div>
    </footer>
  )
}

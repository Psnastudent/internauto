import { motion } from 'framer-motion'

/** Lightweight reveal — used across pages. */
export function Reveal({ children, delay = 0, className = '' }) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 18 }}
      whileInView={{ opacity: 1, y: 0 }}
      viewport={{ once: true, margin: '-60px' }}
      transition={{ duration: 0.6, delay, ease: [0.16, 1, 0.3, 1] }}
      className={className}
    >
      {children}
    </motion.div>
  )
}

/** Section header eyebrow + title. */
export function SectionHead({ eyebrow, title, sub }) {
  return (
    <div className="mb-8">
      {eyebrow && <span className="section-eyebrow">{eyebrow}</span>}
      <h1 className="h-display text-3xl md:text-5xl mt-3">{title}</h1>
      {sub && <p className="mt-3 text-muted text-base md:text-lg max-w-2xl">{sub}</p>}
    </div>
  )
}

/** Generic labelled field. */
export function Field({ label, hint, children, required }) {
  return (
    <label className="block">
      <div className="flex items-center gap-1 text-[0.78rem] font-medium text-ink/85 mb-1.5">
        {label}
        {required && <span className="text-accent3">*</span>}
      </div>
      {children}
      {hint && <div className="mt-1.5 text-[0.75rem] text-muted">{hint}</div>}
    </label>
  )
}

/** Standard text input. */
export function TextInput(props) {
  return (
    <input
      {...props}
      className={
        'w-full px-3.5 py-2.5 rounded-xl border border-line bg-white/80 backdrop-blur-sm ' +
        'text-[0.92rem] text-ink placeholder:text-muted/70 outline-none ' +
        'transition-all focus:border-accent focus:ring-2 focus:ring-accent/15 ' +
        (props.className || '')
      }
    />
  )
}

export function TextArea(props) {
  return (
    <textarea
      {...props}
      className={
        'w-full px-3.5 py-2.5 rounded-xl border border-line bg-white/80 backdrop-blur-sm ' +
        'text-[0.92rem] text-ink placeholder:text-muted/70 outline-none ' +
        'transition-all focus:border-accent focus:ring-2 focus:ring-accent/15 resize-y min-h-[100px] ' +
        (props.className || '')
      }
    />
  )
}

export function Button({ variant = 'primary', icon: Icon, children, ...rest }) {
  const cls =
    variant === 'primary'
      ? 'btn-primary'
      : variant === 'ghost'
      ? 'btn-ghost'
      : variant === 'danger'
      ? 'btn text-white bg-danger hover:opacity-90'
      : 'btn-ghost'
  return (
    <button {...rest} className={`${cls} ${rest.className || ''}`}>
      {Icon && <Icon size={16} />}
      {children}
    </button>
  )
}

/** Small status pill. */
export function Pill({ tone = 'neutral', children }) {
  const tones = {
    neutral: 'bg-black/[0.05] text-ink/80',
    success: 'bg-success/10 text-success',
    warn:    'bg-warn/10 text-warn',
    danger:  'bg-danger/10 text-danger',
    info:    'bg-accent/10 text-accent',
    purple:  'bg-accent2/10 text-accent2',
    pink:    'bg-accent3/10 text-accent3',
  }
  return (
    <span className={`inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-[0.7rem] font-medium ${tones[tone]}`}>
      {children}
    </span>
  )
}

/** Drop-target file input. */
export function FileDrop({ accept, onFile, file, hint }) {
  return (
    <label className="block cursor-pointer group">
      <div className={
        'relative rounded-xl border-2 border-dashed transition-all px-4 py-5 text-center ' +
        (file
          ? 'border-success/40 bg-success/5'
          : 'border-line bg-white/70 hover:border-accent hover:bg-accent/[0.03]')
      }>
        <input
          type="file"
          accept={accept}
          className="hidden"
          onChange={(e) => e.target.files?.[0] && onFile(e.target.files[0])}
        />
        {file ? (
          <div className="text-sm">
            <div className="font-medium text-ink">{file.name}</div>
            <div className="text-[0.72rem] text-muted mt-0.5">
              {(file.size / 1024).toFixed(1)} KB · click to replace
            </div>
          </div>
        ) : (
          <div className="text-sm text-muted">
            <div className="font-medium text-ink/80">Click to upload</div>
            <div className="text-[0.72rem] mt-0.5">{hint}</div>
          </div>
        )}
      </div>
    </label>
  )
}

export function Card({ children, className = '' }) {
  return (
    <div className={`card-glass ${className}`}>{children}</div>
  )
}

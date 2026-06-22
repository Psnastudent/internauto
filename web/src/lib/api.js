/**
 * Lightweight fetch wrapper for the JobCraft backend.
 * All endpoints live at http://localhost:8000.
 */

export const API_BASE =
  import.meta.env.VITE_API_BASE || 'http://localhost:8001'

async function handle(res) {
  if (!res.ok) {
    let detail = res.statusText
    try {
      const j = await res.json()
      detail = j.detail || JSON.stringify(j)
    } catch {
      try { detail = await res.text() } catch {}
    }
    throw new Error(detail || `HTTP ${res.status}`)
  }
  const ct = res.headers.get('content-type') || ''
  return ct.includes('application/json') ? res.json() : res.text()
}

export const api = {
  // ─── resume ───
  uploadResume: (file) => {
    const fd = new FormData()
    fd.append('resume', file)
    return fetch(`${API_BASE}/api/resume/upload`, { method: 'POST', body: fd }).then(handle)
  },
  resumeStatus: () => fetch(`${API_BASE}/api/resume/status`).then(handle),

  // ─── email ───
  configureEmail: (cfg) => {
    const fd = new FormData()
    Object.entries(cfg).forEach(([k, v]) => fd.append(k, v))
    return fetch(`${API_BASE}/api/email/configure`, { method: 'POST', body: fd }).then(handle)
  },
  emailStatus: () => fetch(`${API_BASE}/api/email/status`).then(handle),
  sendEmail: (payload) => {
    const fd = new FormData()
    Object.entries(payload).forEach(([k, v]) => fd.append(k, v))
    return fetch(`${API_BASE}/api/email/send`, { method: 'POST', body: fd }).then(handle)
  },
  mailAll: (body) =>
    fetch(`${API_BASE}/api/mail-all`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    }).then(handle),

  // ─── multi-search ───
  multiSearch: (params) => {
    const fd = new FormData()
    Object.entries(params).forEach(([k, v]) => fd.append(k, v))
    return fetch(`${API_BASE}/api/multi-search`, { method: 'POST', body: fd }).then(handle)
  },
  answerSuggest: (question, gemini_api_key) =>
    fetch(`${API_BASE}/api/answer-suggest`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ question, gemini_api_key }),
    }).then(handle),

  // ─── internshala ───
  internshalaState: () => fetch(`${API_BASE}/api/internshala/state`).then(handle),
  sessionUpload: (file) => {
    const fd = new FormData()
    fd.append('session', file)
    return fetch(`${API_BASE}/api/internshala/session-upload`, {
      method: 'POST', body: fd,
    }).then(handle)
  },
  sessionClear: () =>
    fetch(`${API_BASE}/api/internshala/session-clear`, { method: 'POST' }).then(handle),

  /**
   * Stream the Internshala bot run.
   * Returns an async generator that yields each event object.
   */
  async *streamInternshala(params, signal) {
    const fd = new FormData()
    Object.entries(params).forEach(([k, v]) => fd.append(k, v))
    const res = await fetch(`${API_BASE}/api/internshala/run`, {
      method: 'POST',
      body: fd,
      signal,
    })
    if (!res.ok || !res.body) {
      const txt = await res.text().catch(() => '')
      throw new Error(`HTTP ${res.status}: ${txt}`)
    }
    const reader = res.body.getReader()
    const decoder = new TextDecoder()
    let buffer = ''
    while (true) {
      const { value, done } = await reader.read()
      if (done) break
      buffer += decoder.decode(value, { stream: true })
      let idx
      // SSE messages end with \n\n
      while ((idx = buffer.indexOf('\n\n')) !== -1) {
        const chunk = buffer.slice(0, idx)
        buffer = buffer.slice(idx + 2)
        const dataLine = chunk.split('\n').find((l) => l.startsWith('data:'))
        if (!dataLine) continue
        const data = dataLine.slice(5).trim()
        if (!data) continue
        try { yield JSON.parse(data) } catch { /* ignore parse errors */ }
      }
    }
  },
}

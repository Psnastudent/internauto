# Product Plan: AI Job Hunt Assistant (Arya-equivalent, safe-by-design)

**Positioning:** Everything Arya by Mentoria promises — find relevant jobs daily, build ATS-ready CVs, tailor resume + cover letter per role, find recruiter contacts, draft outreach, manage follow-ups — minus the two actions that create real risk: auto-submitting applications and auto-sending emails without review. You get a tool that does 95% of the manual grind and hands you a "ready to send" queue for the last 5%, instead of one that acts fully unattended.

This isn't a weaker product than Arya for being human-in-the-loop — it's a more defensible one. A wrongly-tailored CV or a tone-deaf auto-email to a recruiter is a worse outcome than a 10-second human review step.

---

## Full Feature Set (mapped from Arya, risk-adjusted)

| # | Feature | Arya does this | Your version |
|---|---|---|---|
| 1 | Job discovery | Scans 84,000+ jobs/month across portals, server-side | Browser extension reads pages you're already viewing (no login, no scraping) + manual paste; later, legitimate job RSS/public APIs where boards offer them |
| 2 | Daily relevant roles | Surfaces ~15 best-matched roles/day | Same — rank pasted/captured jobs by match score, surface top picks |
| 3 | ATS-ready CV builder | Yes | Yes — same engine as planned |
| 4 | Per-role CV + cover letter tailoring | Yes | Yes — same engine as planned, with the no-fabrication guardrail |
| 5 | Recruiter email discovery | Finds recruiter email addresses directly | Use a legitimate contact-enrichment API (e.g. Hunter.io) where available; never scrape personal data outside ToS |
| 6 | Application submission | Fully automatic | **You click submit.** Tool prepares everything; this stays manual |
| 7 | Recruiter outreach email | Sent automatically | **Tool drafts it, you review and send.** One click, but a human click |
| 8 | Follow-up management | Sent automatically on a schedule | Tool tracks timing and reminds you ("3 days since you applied — send this follow-up?"), drafts the follow-up text, you send |

Rows 6 and 7 are the only structural difference from Arya, and they're the load-bearing decision in this whole plan — revisit Stage 4/5 below before ever relaxing them.

---

## Build Sequence (lean-first, same philosophy as before)

### Stage 1 — Core engine (validate the AI quality first)
- `tailor.py`: job match scoring + rationale, tailored CV bullets, tailored cover letter — **no fabrication guardrail is non-negotiable**
- `outreach.py` (new): drafts a short, specific recruiter email referencing the role and the candidate's relevant background — same no-fabrication rule applies
- Test against your own resume + 5-10 real job descriptions before building anything else

### Stage 2 — Usable interface
- Streamlit app (per the design spec already locked in: light/editorial palette, serif+sans pairing, restrained motion, animated match-score reveal as the signature moment)
- Single flow: paste/upload job → see match score → see tailored CV + cover letter + draft outreach email → download/copy, you send manually

### Stage 3 — Crude monetization
- Session-based free limit + access code unlock (Razorpay/Gumroad payment link), as already planned
- No subscription billing system yet

### Stage 4 — Job discovery at scale
- Browser extension: reads job postings on pages you're already browsing (Internshala first, then LinkedIn/Indeed/Wellfound), sends text to your backend
- This is what turns "paste one job at a time" into "see your top 15 matches daily," closing the gap with Arya's core promise
- Still read-only, still no login on the extension side

### Stage 5 — Follow-up tracking
- A lightweight "applications I've sent" tracker (manually marked, or marked when you download/copy a tailored doc) with a simple reminder system: "it's been 3 days since you applied to X — here's a drafted follow-up"
- This is the part that needs a real database (even just SQLite at this stage) since it has to persist across sessions — first piece of infrastructure heavier than the Stage 1-3 stack

### Stage 6 — Only once Stages 1-5 show real usage and demand
- Recruiter email discovery integration (Hunter.io or similar) — this one costs money per lookup, so gate it behind validated demand
- Proper accounts (Firebase), real subscription billing, hosted persistent database
- Re-evaluate auto-send/auto-submit *only* if you find a verified, ToS-compliant path (e.g. an official application API a platform offers) — not by reverting to credential-based automation

---

## What never changes, regardless of how big this gets
- No platform credentials stored, ever
- No automated form submission via stored login sessions
- No auto-sent emails without a human click
- No fabricated experience/skills in generated content — the no-fabrication guardrail is a permanent constraint on the core prompt, not a v1-only safeguard

---

## Immediate next step
Update the Claude Code work plan to add Task: `outreach.py` (recruiter email drafting) alongside the existing `tailor.py` task, and add the Stage 5 follow-up tracker as a later task once Stage 1-4 are validated. Say the word and I'll generate the updated task-by-task prompt sequence.

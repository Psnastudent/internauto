"""
Per-job tailored cover-letter generation.

Wraps core/tailor.py.generate_tailored_application with:
- rate-limit retry/backoff
- a deterministic non-LLM fallback (so a Gemini outage doesn't abort the run)
- truncation/cleaning suitable for Internshala's cover-letter textarea
"""

from __future__ import annotations
import re
import time

from core.tailor import generate_tailored_application


MAX_LEN = 1500   # Internshala soft-caps cover letters around 1.5–2k chars
MIN_LEN = 400    # below this we don't bother sending — too short to land


def _clean(text: str) -> str:
    """Strip placeholders and tighten whitespace."""
    if not text:
        return ""
    # Drop common LLM placeholders that recruiters hate
    text = re.sub(r"\[(Hiring Manager Name|Your Name|Company Name|Insert.*?|.*?Name)\]", "", text)
    text = re.sub(r"\n{3,}", "\n\n", text).strip()
    return text


def _fallback_letter(resume_text: str, job_text: str) -> str:
    """
    Deterministic, no-LLM cover letter — used when Gemini errors out.
    Pulls a few skill keywords that appear in BOTH the resume and the JD,
    so it stays grounded.
    """
    rl = resume_text.lower()
    jl = job_text.lower()

    common_skills = [
        "python", "javascript", "react", "node.js", "node", "mongodb",
        "firebase", "full-stack", "frontend", "backend", "ui/ux",
        "machine learning", "ai", "html", "css", "rest api",
    ]
    matched = [s for s in common_skills if s in rl and s in jl][:4]
    skills_phrase = ", ".join(matched) if matched else "the core skills your team is hiring for"

    return (
        "Hi,\n\n"
        f"I'm applying for this role because the requirements line up directly with what I've "
        f"been building — particularly {skills_phrase}. My resume highlights hands-on projects "
        "where I used these to ship working products end-to-end, and I'd bring that same "
        "build-first mindset to your team.\n\n"
        "I'm a fast learner, comfortable owning ambiguous problems, and ready to contribute "
        "from day one. Would love the chance to discuss how I can add value.\n\n"
        "Thank you for considering my application.\n\n"
        "Best regards,\nSanthosh Kumar"
    )


def make_cover_letter(job_text: str, resume_text: str, *, retries: int = 2) -> tuple[str, int]:
    """
    Returns (cover_letter_text, match_score).
    match_score is 0 if we fell back to the no-LLM template.
    """
    last_err = None
    for attempt in range(retries + 1):
        try:
            res = generate_tailored_application(job_text, resume_text)
            letter = _clean(res.cover_letter)
            if len(letter) < MIN_LEN:
                # Padded too short — pair with fallback prefix to bulk it up
                letter = _clean(letter + "\n\n" + _fallback_letter(resume_text, job_text))
            return letter[:MAX_LEN], int(res.match_score)
        except Exception as e:
            last_err = e
            msg = str(e).lower()
            if any(code in msg for code in ("429", "rate", "503", "timeout")):
                wait = 12 * (attempt + 1)
                print(f"  [tailor] rate-limited; sleeping {wait}s "
                      f"(attempt {attempt+1}/{retries+1})")
                time.sleep(wait)
                continue
            # non-rate-limit error — break to fallback
            break

    print(f"  [tailor] falling back to deterministic letter (reason: {last_err})")
    return _clean(_fallback_letter(resume_text, job_text))[:MAX_LEN], 0

"""
JobCraft AI — backend API.

Two product surfaces:
  1. Multi-platform search   →  POST /api/multi-search
                                POST /api/answer-suggest
                                POST /api/mail-all
  2. Internshala auto-apply  →  POST /api/internshala/run
                                (streams progress as Server-Sent Events)
                                POST /api/internshala/session-upload
                                POST /api/internshala/session-clear
                                GET  /api/internshala/state

Shared:
  POST /api/resume/upload
  GET  /api/resume/status
  POST /api/email/configure
  GET  /api/email/status
  POST /api/email/send
  GET  /health
"""

from __future__ import annotations
import asyncio
import json
import os
import queue
import tempfile
import time
import threading
from pathlib import Path
from typing import Optional
from concurrent.futures import ThreadPoolExecutor

from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from resume_parser import extract_resume_text
from llm_helper import generate_answer
import smtp_email
import state
from job_scraper import search_all_platforms, get_job_details, PLATFORM_FNS
from job_ranker import rank_jobs_by_relevance, filter_relevant_jobs
from internshala_runner import run_internshala_bot
from internet_search import search_internet_internships, verify_company_trust
from playwright.sync_api import sync_playwright

_executor = ThreadPoolExecutor(max_workers=2)


# ─────────────────────────────────────────────────────────
app = FastAPI(title="JobCraft AI")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

ROOT = Path(__file__).parent
RESUME_STORAGE = ROOT / "uploaded_resume.pdf"
SESSION_UPLOAD = ROOT / "uploaded_session.json"


# ═════════════════════════════════════════════════════════
#   Resume
# ═════════════════════════════════════════════════════════

@app.post("/api/resume/upload")
async def upload_resume(resume: UploadFile = File(...)):
    try:
        with open(RESUME_STORAGE, "wb") as f:
            f.write(await resume.read())
        text = extract_resume_text(str(RESUME_STORAGE))
        return {
            "status": "uploaded",
            "filename": resume.filename,
            "size": RESUME_STORAGE.stat().st_size,
            "text_length": len(text),
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/resume/status")
async def resume_status():
    if RESUME_STORAGE.exists():
        return {"uploaded": True, "size": RESUME_STORAGE.stat().st_size}
    return {"uploaded": False}


# ═════════════════════════════════════════════════════════
#   Email (SMTP) + auto-mail
# ═════════════════════════════════════════════════════════

@app.post("/api/email/configure")
async def configure_email(
    smtp_host: str = Form(...),
    smtp_port: int = Form(...),
    email: str = Form(...),
    password: str = Form(...),
):
    result = smtp_email.test_connection(smtp_host, smtp_port, email, password)
    if result["status"] == "error":
        raise HTTPException(status_code=400, detail=result["message"])
    smtp_email.save_config(smtp_host, smtp_port, email, password)
    return {"status": "configured", "email": email}


@app.get("/api/email/status")
async def email_status():
    cfg = smtp_email.load_config()
    return {
        "configured": smtp_email.is_configured(),
        "email": cfg.get("email", ""),
        "smtp_host": cfg.get("smtp_host", ""),
    }


@app.post("/api/email/send")
async def send_email(
    to_email: str = Form(...),
    subject: str = Form(...),
    body: str = Form(...),
    attach_resume: bool = Form(True),
):
    resume_path = str(RESUME_STORAGE) if attach_resume and RESUME_STORAGE.exists() else None
    result = smtp_email.send_email_smtp(to_email, subject, body, resume_path)
    if result["status"] == "sent":
        return result
    raise HTTPException(status_code=500, detail=result.get("message", "send failed"))


class BulkMailRequest(BaseModel):
    jobs: list[dict]              # the JobListing dicts to mail
    subject_template: str = "Application for {title} at {company}"
    body: str = ""                # if empty, we use a sensible default
    attach_resume: bool = True


@app.post("/api/mail-all")
async def mail_all(req: BulkMailRequest):
    """
    Bulk-send emails to all `recruiter_email`s in the supplied job list.
    Skips jobs without a recruiter email.
    """
    if not smtp_email.is_configured():
        raise HTTPException(status_code=400, detail="SMTP not configured.")

    sent, skipped, errors = [], [], []
    resume_path = str(RESUME_STORAGE) if req.attach_resume and RESUME_STORAGE.exists() else None

    for job in req.jobs:
        to = (job.get("recruiter_email") or "").strip()
        if not to:
            skipped.append({"job": job.get("title", "?"), "reason": "no recruiter email"})
            continue
        subject = req.subject_template.format(
            title=job.get("title", "Internship"),
            company=job.get("company", "your team"),
        )
        body = req.body or (
            f"Hi,\n\n"
            f"I'm writing to express my interest in the "
            f"{job.get('title', 'role')} at {job.get('company', 'your company')} "
            f"({job.get('platform', '')}).\n\n"
            f"I've attached my resume — I'd love the chance to discuss how my "
            f"background fits the role. The original posting I'm referring to "
            f"is here: {job.get('url', '')}\n\n"
            f"Thank you for your time!\n\n"
            f"Best regards"
        )
        result = smtp_email.send_email_smtp(to, subject, body, resume_path)
        if result["status"] == "sent":
            sent.append({"to": to, "job": job.get("title", ""), "company": job.get("company", "")})
        else:
            errors.append({"to": to, "error": result.get("message", "unknown")})
    return {"sent": len(sent), "skipped": len(skipped), "errors": len(errors),
            "details": {"sent": sent, "skipped": skipped, "errors": errors}}


# ═════════════════════════════════════════════════════════
#   Multi-platform search
# ═════════════════════════════════════════════════════════

class AnswerSuggestRequest(BaseModel):
    question: str
    gemini_api_key: Optional[str] = None


@app.post("/api/answer-suggest")
async def answer_suggest(req: AnswerSuggestRequest):
    """Generate an AI answer for an application question using the uploaded resume."""
    if not RESUME_STORAGE.exists():
        raise HTTPException(status_code=400, detail="Upload your resume first.")
    if req.gemini_api_key:
        os.environ["GEMINI_API_KEY"] = req.gemini_api_key
    if not os.getenv("GEMINI_API_KEY"):
        raise HTTPException(status_code=400, detail="Missing Gemini API key.")
    try:
        resume_text = extract_resume_text(str(RESUME_STORAGE))
        answer = generate_answer(req.question, resume_text)
        return {"answer": answer}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/multi-search")
async def multi_search(
    search_queries: str = Form("software engineer, full stack developer, python developer"),
    count: int = Form(15),
    min_score: int = Form(0),
    platforms: str = Form("Internshala,LinkedIn,Indeed,Naukri"),
    gemini_api_key: str = Form(""),
    fetch_details: bool = Form(True),
):
    """
    Search across the user-selected platforms for the given queries, rank
    results against the uploaded resume, return top-N enriched listings.
    """
    if not RESUME_STORAGE.exists():
        raise HTTPException(status_code=400, detail="Upload your resume first.")
    if gemini_api_key:
        os.environ["GEMINI_API_KEY"] = gemini_api_key

    resume_text = extract_resume_text(str(RESUME_STORAGE))
    queries = [q.strip() for q in search_queries.split(",") if q.strip()][:5]
    platform_list = [p.strip() for p in platforms.split(",") if p.strip()]
    use_internet = "Internet" in platform_list
    pls = [p for p in platform_list if p in PLATFORM_FNS]
    if not pls and not use_internet:
        pls = list(PLATFORM_FNS.keys())

    def _search_sync():
        all_jobs = []
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context()
            page = context.new_page()
            try:
                per_platform = max(4, count // max(1, len(pls)))
                for q in queries:
                    # Standard platform scrapers
                    if pls:
                        all_jobs.extend(search_all_platforms(
                            page, q, max_per_platform=per_platform, platforms=pls
                        ))
                    # Internet-wide search via Gemini + Google Search
                    if use_internet:
                        inet_jobs = search_internet_internships(
                            q, max_results=per_platform,
                            api_key=gemini_api_key or os.getenv("GEMINI_API_KEY", ""),
                        )
                        # Verify each company found via internet
                        for j in inet_jobs:
                            if j.company:
                                trust = verify_company_trust(
                                    j.company,
                                    api_key=gemini_api_key or os.getenv("GEMINI_API_KEY", ""),
                                )
                                j.description = (j.description or "") + f" [Trust: {trust['reason']}]"
                                if not trust["trusted"]:
                                    j.platform = f"{j.platform} ⚠️"
                        all_jobs.extend(inet_jobs)

                # deduplicate by URL
                seen, unique = set(), []
                for j in all_jobs:
                    if j.url and j.url not in seen:
                        seen.add(j.url)
                        unique.append(j)
                all_jobs = unique

                # enrich top candidates with details + email
                if fetch_details and pls:
                    for j in all_jobs[: max(count * 2, 12)]:
                        if j.platform.startswith("Internet"):
                            continue  # skip detail-fetch for internet results
                        try:
                            get_job_details(page, j)
                        except Exception:
                            pass
            finally:
                context.close()
                browser.close()
        return all_jobs

    try:
        loop = asyncio.get_event_loop()
        all_jobs = await loop.run_in_executor(_executor, _search_sync)

        # Rank (LLM optional — falls back to 0 on error)
        if os.getenv("GEMINI_API_KEY"):
            try:
                all_jobs = await loop.run_in_executor(
                    _executor, rank_jobs_by_relevance, all_jobs, resume_text
                )
            except Exception as e:
                print(f"[rank] failed: {e}")
        if min_score > 0:
            all_jobs = filter_relevant_jobs(all_jobs, min_score=min_score)

        top = all_jobs[:count]
        return {
            "count": len(top),
            "total_found": len(all_jobs),
            "platforms": pls,
            "jobs": [j.to_dict() for j in top],
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ═════════════════════════════════════════════════════════
#   Internshala auto-applier (streaming)
# ═════════════════════════════════════════════════════════

@app.post("/api/internshala/session-upload")
async def session_upload(session: UploadFile = File(...)):
    """
    Upload a Playwright storage_state JSON OR a raw cookies-export JSON.
    We accept both — if it doesn't have the {'cookies': [...]} shape,
    we wrap it.
    """
    try:
        raw = await session.read()
        try:
            data = json.loads(raw.decode("utf-8"))
        except Exception:
            raise HTTPException(status_code=400, detail="File is not valid JSON.")

        # Accept three shapes:
        #   1. {"cookies":[...], "origins":[...]}  (playwright storage_state)
        #   2. [...]                                (cookie array, e.g. EditThisCookie)
        #   3. {"cookies":[...]}                    (chrome cookie export wrappers)
        if isinstance(data, list):
            wrapped = {"cookies": data, "origins": []}
        elif isinstance(data, dict) and "cookies" in data:
            wrapped = {"cookies": data["cookies"], "origins": data.get("origins", [])}
        else:
            raise HTTPException(status_code=400, detail="Unrecognised session file format.")

        # Normalise each cookie to match playwright's schema
        for c in wrapped["cookies"]:
            c.setdefault("domain", c.get("domain", ".internshala.com"))
            c.setdefault("path", "/")
            if "expirationDate" in c and "expires" not in c:
                c["expires"] = int(c["expirationDate"])
            c.setdefault("expires", -1)
            c.setdefault("httpOnly", c.get("httpOnly", False))
            c.setdefault("secure", c.get("secure", False))
            c.setdefault("sameSite", c.get("sameSite", "Lax").capitalize())

        SESSION_UPLOAD.write_text(json.dumps(wrapped, indent=2), encoding="utf-8")
        return {"status": "uploaded", "cookies": len(wrapped["cookies"])}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/internshala/session-clear")
async def session_clear():
    if SESSION_UPLOAD.exists():
        SESSION_UPLOAD.unlink()
    state.clear_session()
    return {"status": "cleared"}


@app.get("/api/internshala/state")
async def internshala_state():
    applied = state.load_applied()
    failed = state.load_failed()
    skipped = state.load_skipped()
    return {
        "applied": len(applied),
        "failed": len(failed),
        "skipped": len(skipped),
        "session_uploaded": SESSION_UPLOAD.exists(),
        "session_cached": bool(state.session_path()),
        "summary": state.summary(),
    }


@app.post("/api/internshala/run")
async def internshala_run(
    email: str = Form(...),
    password: str = Form(...),
    gemini_api_key: str = Form(""),
    target: int = Form(20),
    per_category: int = Form(8),
    dry_run: bool = Form(False),
    headless: bool = Form(True),
    auto_mail: bool = Form(False),
):
    """
    Kick off the Internshala bot and stream progress as Server-Sent Events.

    The frontend should consume this with `fetch` + a ReadableStream reader
    (it isn't a GET so `EventSource` won't work — we hand-roll the format).
    """
    if not RESUME_STORAGE.exists():
        raise HTTPException(status_code=400, detail="Upload your resume first.")

    session_state = str(SESSION_UPLOAD) if SESSION_UPLOAD.exists() else None

    q: "queue.Queue[Optional[dict]]" = queue.Queue()

    def on_event(ev: dict) -> None:
        q.put(ev)

    def worker():
        try:
            res = run_internshala_bot(
                email=email,
                password=password,
                resume_path=str(RESUME_STORAGE),
                gemini_api_key=gemini_api_key or None,
                session_state=session_state,
                target=target,
                per_category=per_category,
                dry_run=dry_run,
                headless=headless,
                on_event=on_event,
            )
            # Optional bulk mail at the end
            if auto_mail and smtp_email.is_configured() and res.get("ok"):
                applied_jobs = [r for r in res.get("results", []) if r["status"] == "applied"]
                # Internshala apps don't have a recruiter email surfaced — skip cleanly
                q.put({"kind": "mail_skipped", "reason": "Internshala does not surface recruiter emails",
                       "count": len(applied_jobs)})
            q.put({"kind": "done", **res})
        except Exception as e:
            q.put({"kind": "fatal", "error": str(e)})
        finally:
            q.put(None)  # sentinel

    threading.Thread(target=worker, daemon=True).start()

    def stream():
        while True:
            ev = q.get()
            if ev is None:
                yield "event: end\ndata: {}\n\n"
                break
            yield f"data: {json.dumps(ev, default=str)}\n\n"

    return StreamingResponse(stream(), media_type="text/event-stream")


# ═════════════════════════════════════════════════════════
#   Health
# ═════════════════════════════════════════════════════════

@app.get("/health")
async def health():
    return {"status": "ok"}

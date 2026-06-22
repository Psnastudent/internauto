"""
Extended FastAPI with Gmail, job search, and subscriptions
"""

from __future__ import annotations
import os
import tempfile
from pathlib import Path
from typing import List

from fastapi import FastAPI, UploadFile, File, Form, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse
from pydantic import BaseModel

from resume_parser import extract_resume_text
from core.tailor import generate_tailored_application
from core.outreach import draft_outreach_email
import state
import gmail_helper
import subscription
from job_scraper import search_all_platforms, get_job_details, JobListing
from job_ranker import rank_jobs_by_relevance, filter_relevant_jobs
from playwright.sync_api import sync_playwright

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

RESUME_PATH = r"D:\jobautomate\Santhosh_Kumar_Resume-1.pdf"


# ─────────── Models ───────────

class JobResponse(BaseModel):
    title: str
    company: str
    location: str
    url: str
    platform: str
    relevance_score: int
    recruiter_email: str = ""


class SearchJobsRequest(BaseModel):
    query: str
    max_results: int = 30


# ─────────── Existing endpoints ───────────

@app.post("/api/craft")
async def craft_application(
    resume: UploadFile = File(...),
    jd: str = Form(...),
):
    """Generate tailored CV + cover letter + outreach email."""
    with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
        tmp.write(await resume.read())
        tmp_path = tmp.name

    try:
        resume_text = extract_resume_text(tmp_path)
        tailored = generate_tailored_application(jd, resume_text)
        outreach = draft_outreach_email(jd, resume_text)

        return {
            "score": tailored.match_score,
            "rationale": tailored.rationale,
            "bullets": tailored.tailored_bullets,
            "cover": tailored.cover_letter,
            "email": outreach,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        Path(tmp_path).unlink(missing_ok=True)


# ─────────── Gmail endpoints ───────────

@app.get("/api/gmail/auth-url")
async def get_gmail_auth_url():
    """Get Gmail OAuth URL."""
    try:
        url = gmail_helper.get_auth_url()
        return {"auth_url": url}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/gmail/callback")
async def gmail_callback(code: str = Query(...)):
    """Handle Gmail OAuth callback."""
    try:
        result = gmail_helper.handle_oauth_callback(code)
        return RedirectResponse(url="http://localhost:5173?gmail=connected")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/gmail/status")
async def gmail_status():
    """Check if Gmail is connected."""
    return {"connected": gmail_helper.is_gmail_connected()}


@app.post("/api/gmail/send")
async def send_gmail(
    to_email: str = Form(...),
    subject: str = Form(...),
    body: str = Form(...),
    user_id: str = Form("default_user"),
):
    """Send email via Gmail."""
    
    # Check subscription limits
    can_send, reason = subscription.can_apply(user_id)
    if not can_send:
        raise HTTPException(status_code=403, detail=reason)
    
    try:
        result = gmail_helper.send_email(to_email, subject, body, RESUME_PATH)
        
        if result['status'] == 'sent':
            subscription.increment_usage(user_id)
        
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/gmail/disconnect")
async def disconnect_gmail():
    """Disconnect Gmail."""
    gmail_helper.disconnect_gmail()
    return {"status": "disconnected"}


# ─────────── Job search endpoints ───────────

@app.post("/api/jobs/search")
async def search_jobs(request: SearchJobsRequest):
    """Search for jobs across platforms and rank by relevance."""
    
    try:
        resume_text = extract_resume_text(RESUME_PATH)
        
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page()
            
            # Search all platforms
            jobs = search_all_platforms(page, request.query, max_per_platform=10)
            
            # Fetch full details for top jobs
            for job in jobs[:request.max_results]:
                get_job_details(page, job)
            
            browser.close()
        
        # Rank by relevance
        ranked_jobs = rank_jobs_by_relevance(jobs[:request.max_results], resume_text)
        
        # Filter minimum relevance
        relevant_jobs = filter_relevant_jobs(ranked_jobs, min_score=50)
        
        return {
            "jobs": [
                JobResponse(
                    title=j.title,
                    company=j.company,
                    location=j.location,
                    url=j.url,
                    platform=j.platform,
                    relevance_score=j.relevance_score,
                    recruiter_email=j.recruiter_email
                ).dict()
                for j in relevant_jobs
            ],
            "total_found": len(jobs),
            "total_relevant": len(relevant_jobs)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/jobs/auto-apply")
async def auto_apply_jobs(
    max_applications: int = Form(5),
    user_id: str = Form("default_user"),
):
    """
    Auto-search, rank, and send emails to top matching jobs.
    Respects subscription limits.
    """
    
    # Check user can apply
    can_send, reason = subscription.can_apply(user_id)
    if not can_send:
        raise HTTPException(status_code=403, detail=reason)
    
    try:
        resume_text = extract_resume_text(RESUME_PATH)
        
        # Determine search queries based on resume
        search_queries = ["software engineer", "full stack developer", "python developer"]
        
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page()
            
            all_jobs = []
            for query in search_queries:
                jobs = search_all_platforms(page, query, max_per_platform=8)
                for job in jobs:
                    get_job_details(page, job)
                all_jobs.extend(jobs)
            
            browser.close()
        
        # Rank and filter
        ranked = rank_jobs_by_relevance(all_jobs, resume_text)
        top_jobs = filter_relevant_jobs(ranked, min_score=70)[:max_applications]
        
        sent_count = 0
        results = []
        
        for job in top_jobs:
            # Check limit again for each email
            can_send, _ = subscription.can_apply(user_id)
            if not can_send:
                break
            
            if job.recruiter_email:
                outreach = draft_outreach_email(job.description, resume_text)
                subject = f"Application for {job.title} at {job.company}"
                
                result = gmail_helper.send_email(
                    job.recruiter_email,
                    subject,
                    outreach,
                    RESUME_PATH
                )
                
                if result['status'] == 'sent':
                    subscription.increment_usage(user_id)
                    sent_count += 1
                    results.append({
                        "job": job.title,
                        "company": job.company,
                        "status": "sent"
                    })
            
        return {
            "sent": sent_count,
            "total_relevant": len(top_jobs),
            "results": results
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ─────────── Subscription endpoints ───────────

@app.get("/api/subscription/status")
async def subscription_status(user_id: str = Query("default_user")):
    """Get user subscription status."""
    return subscription.get_usage_stats(user_id)


@app.post("/api/subscription/upgrade")
async def upgrade_subscription(
    user_id: str = Form("default_user"),
    plan: str = Form(...),
    payment_id: str = Form(...),
):
    """Upgrade user subscription."""
    try:
        user = subscription.upgrade_user(user_id, plan, payment_id)
        return {"status": "upgraded", "user": user}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


# ─────────── State endpoints ───────────

@app.get("/api/state")
async def get_state():
    """Get applied/failed/skipped summary."""
    return {
        "applied": len(state.load_applied()),
        "failed": len(state.load_failed()),
        "skipped": len(state.load_skipped()),
        "has_session": state.session_path() is not None,
    }


@app.post("/api/state/reset")
async def reset_state():
    """Reset applied/failed/skipped JSONs."""
    state.reset_all()
    return {"status": "reset"}


@app.get("/health")
async def health():
    return {"status": "ok"}

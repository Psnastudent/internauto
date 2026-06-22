"""
Minimal FastAPI bridge — simplified to avoid dependency conflicts.
Run with: uvicorn api_simple:app --reload --port 8000
"""

from __future__ import annotations
import os
import tempfile
from pathlib import Path

from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from resume_parser import extract_resume_text
from core.tailor import generate_tailored_application
from core.outreach import draft_outreach_email
import state

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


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

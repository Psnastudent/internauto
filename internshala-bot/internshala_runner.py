"""
Internshala auto-applier — callable from the FastAPI backend.

This module exposes:

  run_internshala_bot(
      email, password, resume_path,
      *,
      gemini_api_key=None,
      session_state=None,        # path to a Playwright storage_state JSON
      target=20,
      per_category=8,
      dry_run=False,
      headless=True,
      on_event=None,             # callable(event_dict) - streamed progress
      categories=None,           # override SKILL_BASED_SEARCH_URLS
  ) -> dict

It captures every step (login, harvest, per-job decisions, Q&A pairs,
submit outcome) and emits structured events the web UI can render.

The original CLI bot (bot.py) still works — we re-export `main` for it.
"""

from __future__ import annotations
import os
import random
import time
from contextlib import contextmanager
from typing import Callable, List, Optional

from playwright.sync_api import sync_playwright, Page, TimeoutError as PWTimeout

from resume_parser import extract_resume_text
from llm_helper import generate_answer, evaluate_trustability
from cover_letter import make_cover_letter
import state


# ───────────────────────── config ─────────────────────────

DEFAULT_SKILL_URLS = [
    "https://internshala.com/internships/python-django-internship/",
    "https://internshala.com/internships/web-development-internship/",
    "https://internshala.com/internships/full-stack-development-internship/",
    "https://internshala.com/internships/reactjs-internship/",
    "https://internshala.com/internships/node.js-internship/",
    "https://internshala.com/internships/javascript-internship/",
    "https://internshala.com/internships/front-end-development-internship/",
    "https://internshala.com/internships/mern-stack-internship/",
    "https://internshala.com/internships/machine-learning-internship/",
    "https://internshala.com/internships/artificial-intelligence-ai-internship/",
    "https://internshala.com/internships/software-development-internship/",
]

MY_SKILLS = {
    "python", "javascript", "java", "c++", "cpp",
    "react", "reactjs", "react.js", "html", "html5", "css", "css3",
    "frontend", "front-end", "front end",
    "node", "nodejs", "node.js", "express", "rest api", "rest apis",
    "backend", "back-end",
    "mongodb", "mongo", "firebase", "firestore", "database",
    "full stack", "full-stack", "fullstack", "mern", "mean",
    "ai", "artificial intelligence", "machine learning", "ml", "llm",
    "deep learning", "nlp", "figma", "ui/ux", "ui ux", "uiux", "wireframe",
    "software", "web development", "web developer", "web app", "computer science",
    "git", "github", "agile", "dart", "flutter", "prompt engineering",
}

NEGATIVE_KEYWORDS = {
    "chartered accountant", "ca inter", "tally", "accounting",
    "mechanical", "civil engineering", "electrical engineering",
    "sales executive", "tele-calling", "telecalling", "cold calling",
    "content writing", "copywriting", "seo writing",
    "human resources", "hr intern", "recruitment",
    "stock trading", "quantitative trading", "equity research", "forex",
    "medical", "pharma", "biotechnology", "nursing",
    "law intern", "legal",
}


# ───────────────────────── helpers ─────────────────────────

def _delay(lo: float = 1.0, hi: float = 3.0) -> None:
    time.sleep(random.uniform(lo, hi))


def _emit(on_event: Optional[Callable], kind: str, **kw) -> None:
    if on_event is None:
        return
    try:
        on_event({"kind": kind, **kw})
    except Exception:
        # never let UI callback crash the bot
        pass


def _keyword_skill_match(job_text: str) -> tuple[bool, int, str]:
    t = job_text.lower()
    for neg in NEGATIVE_KEYWORDS:
        if neg in t:
            return False, 0, f"negative keyword: '{neg}'"
    matched = [s for s in MY_SKILLS if s in t]
    score = min(10, len(matched))
    if len(matched) >= 3:
        return True, score, f"strong match ({len(matched)} skills)"
    if len(matched) >= 1:
        return True, score, f"partial match ({len(matched)} skills)"
    return False, 0, "no matching skills"


# ───────────────────────── login ─────────────────────────

def _ensure_logged_in(page: Page, email: str, password: str,
                      on_event: Optional[Callable]) -> bool:
    page.goto("https://internshala.com/student/dashboard", wait_until="domcontentloaded")
    _delay(1.5, 2.5)

    if "/login" not in page.url and "student" in page.url:
        _emit(on_event, "login", status="reused", message="Re-used saved session.")
        return True

    _emit(on_event, "login", status="fresh", message="Logging in fresh…")
    try:
        page.goto("https://internshala.com/login/user", wait_until="domcontentloaded")
        page.fill("input#email", email)
        page.fill("input#password", password)
        page.click("button#login_submit")
        try:
            page.wait_for_url("**/student/**", timeout=90_000)
        except PWTimeout:
            pass
    except Exception as e:
        _emit(on_event, "login", status="error", message=str(e))
        return False

    ok = "/login" not in page.url
    _emit(on_event, "login", status="ok" if ok else "failed",
          message="Logged in." if ok else "Login failed (captcha or wrong creds).")
    return ok


# ───────────────────────── harvest ─────────────────────────

def _collect_links(page: Page, search_url: str, seen: set,
                   max_per_cat: int = 8) -> list[str]:
    found: list[str] = []
    page_num = 1
    while len(found) < max_per_cat:
        url = f"{search_url}page-{page_num}/" if page_num > 1 else search_url
        try:
            page.goto(url, wait_until="domcontentloaded", timeout=20_000)
            page.wait_for_selector("a[href*='/internship/detail/']", timeout=12_000)
        except PWTimeout:
            break

        anchors = page.locator("a[href*='/internship/detail/']").all()
        added = 0
        for a in anchors:
            href = a.get_attribute("href") or ""
            full = "https://internshala.com" + href if href.startswith("/") else href
            if full and full not in seen and full not in found:
                found.append(full)
                seen.add(full)
                added += 1
        if added == 0:
            break
        page_num += 1
        _delay(0.8, 1.4)
    return found


# ───────────────────────── form filling ─────────────────────────

def _fill_cover_letter(page: Page, letter: str) -> bool:
    selectors = [
        "textarea#cover_letter",
        "textarea[name='cover_letter']",
        ".cover_letter_container textarea",
        "textarea[placeholder*='cover letter' i]",
    ]
    for sel in selectors:
        loc = page.locator(sel).first
        if loc.count() and loc.is_visible():
            try:
                loc.fill("")
                loc.fill(letter)
                return True
            except Exception:
                continue
    return False


def _fill_additional_questions(page: Page, resume_text: str,
                               on_event: Optional[Callable], url: str) -> List[dict]:
    """
    Fill every additional_question on the form, emit a {question, answer} pair
    for each one, and return the full list.
    """
    qa_pairs: List[dict] = []
    containers = page.locator(".form-group.additional_question, .additional_question").all()
    if not containers:
        return qa_pairs

    for q in containers:
        try:
            label = q.locator("label").first.text_content(timeout=1500) or ""
        except Exception:
            label = (q.text_content() or "")[:200]
        label = label.strip()
        if not label:
            continue

        # 1. textarea
        ta = q.locator("textarea")
        if ta.count() and ta.first.is_visible():
            try:
                answer = generate_answer(label, resume_text)
            except Exception as e:
                answer = f"(AI error: {e})"
            try:
                ta.first.fill(answer)
            except Exception:
                pass
            qa_pairs.append({"q": label, "a": answer, "type": "text"})
            _emit(on_event, "qa", url=url, question=label, answer=answer, type="text")
            _delay(0.6, 1.3)
            continue

        # 2. radio
        radios = q.locator("input[type='radio']")
        if radios.count():
            try:
                radios.first.check(force=True)
                qa_pairs.append({"q": label, "a": "(first option)", "type": "radio"})
                _emit(on_event, "qa", url=url, question=label, answer="first option", type="radio")
            except Exception:
                pass
            continue

        # 3. checkbox
        checks = q.locator("input[type='checkbox']")
        if checks.count():
            try:
                checks.first.check(force=True)
                qa_pairs.append({"q": label, "a": "(first option)", "type": "checkbox"})
                _emit(on_event, "qa", url=url, question=label, answer="first option", type="checkbox")
            except Exception:
                pass
            continue

        # 4. select
        sel = q.locator("select")
        if sel.count() and sel.first.is_visible():
            try:
                opts = sel.first.locator("option").all()
                if len(opts) > 1:
                    val = opts[1].get_attribute("value")
                    if val:
                        sel.first.select_option(value=val)
                        qa_pairs.append({"q": label, "a": "(option 2)", "type": "select"})
                        _emit(on_event, "qa", url=url, question=label, answer="option 2", type="select")
            except Exception:
                pass

    return qa_pairs


def _click_submit(page: Page) -> bool:
    form = page.locator("#application_form, form#application-form, form[action*='application']").first
    scope = form if form.count() else page
    candidates = [
        "button[type='submit']:has-text('Submit')",
        "input[type='submit'][value*='Submit' i]",
        "button#submit",
        "button:has-text('Submit application')",
        "button:has-text('Submit')",
    ]
    for sel in candidates:
        loc = scope.locator(sel).first
        if loc.count() and loc.is_visible() and loc.is_enabled():
            try:
                loc.click(force=True, timeout=5000)
                return True
            except Exception:
                continue
    return False


def _already_applied(page: Page) -> bool:
    for sel in ["text=/already applied/i", ".already_applied",
                "text=/Application Sent/i", "text=/View application/i"]:
        loc = page.locator(sel).first
        if loc.count() and loc.is_visible():
            return True
    return False


def _job_text(page: Page) -> tuple[str, str, str]:
    full = ""
    try:
        full = page.locator(".detail_view").first.text_content(timeout=4000) or ""
    except Exception:
        try:
            full = page.locator("body").text_content(timeout=4000) or ""
        except Exception:
            pass
    title = ""
    company = ""
    try:
        title = (page.locator(".profile, .heading_4_5, h1").first.text_content(timeout=2000) or "").strip()
    except Exception:
        pass
    try:
        company = (page.locator(".company_name, a.link_display_like_text").first.text_content(timeout=2000) or "").strip()
    except Exception:
        pass
    return full.strip(), title[:120], company[:120]


# ───────────────────────── per-job pipeline ─────────────────────────

def _apply_to_one(page: Page, url: str, resume_text: str, dry_run: bool,
                  on_event: Optional[Callable]) -> dict:
    """
    Returns a dict describing the outcome:
        {url, title, company, status, reason, qa: [...]}
    status ∈ {applied, applied:dry-run, applied:unconfirmed,
              skipped, failed}
    """
    out = {"url": url, "title": "", "company": "", "status": "", "reason": "", "qa": []}

    try:
        page.goto(url, wait_until="domcontentloaded", timeout=25_000)
    except PWTimeout:
        state.mark_failed(url, "navigation timeout")
        out.update(status="failed", reason="nav-timeout")
        return out
    _delay(1.0, 2.0)

    if _already_applied(page):
        state.mark_applied(url, dry_run=False)
        out.update(status="skipped", reason="already-applied")
        return out

    job_text, title, company = _job_text(page)
    out["title"], out["company"] = title, company
    if not job_text:
        state.mark_skipped(url, "empty details")
        out.update(status="skipped", reason="no-details")
        return out

    ok, sc, reason = _keyword_skill_match(job_text)
    if not ok:
        state.mark_skipped(url, f"skill-mismatch: {reason}")
        out.update(status="skipped", reason=f"skill-mismatch ({reason})")
        return out

    try:
        is_trust, why = evaluate_trustability(job_text)
    except Exception as e:
        is_trust, why = True, f"eval-error:{e}"
    if not is_trust:
        state.mark_skipped(url, f"untrustworthy: {why}")
        out.update(status="skipped", reason=f"untrustworthy ({why})")
        return out

    apply_btn = page.locator("button:has-text('Apply now'), a:has-text('Apply now')").first
    if not (apply_btn.count() and apply_btn.is_visible()):
        state.mark_skipped(url, "apply button missing")
        out.update(status="skipped", reason="no-apply-btn")
        return out

    try:
        apply_btn.click(force=True)
    except Exception as e:
        state.mark_failed(url, f"apply-click: {e}")
        out.update(status="failed", reason="apply-click")
        return out
    _delay(1.5, 3.0)

    proceed = page.locator("button:has-text('Proceed to application')").first
    if proceed.count() and proceed.is_visible():
        try:
            proceed.click(force=True)
            _delay(1.0, 2.0)
        except Exception:
            pass

    _emit(on_event, "generate_letter", url=url)
    letter, llm_score = make_cover_letter(job_text, resume_text)
    _emit(on_event, "letter_ready", url=url, score=llm_score, length=len(letter))

    _fill_cover_letter(page, letter)
    qa_pairs = _fill_additional_questions(page, resume_text, on_event, url)
    out["qa"] = qa_pairs

    if dry_run:
        state.mark_applied(url, title=title, company=company, dry_run=True)
        out.update(status="applied", reason="dry-run")
        return out

    if not _click_submit(page):
        state.mark_failed(url, "submit button not found")
        out.update(status="failed", reason="no-submit")
        return out

    _delay(2.5, 4.0)
    confirmed = False
    for sel in ["text=/application sent/i", "text=/successfully applied/i",
                ".success_msg", "text=/your application has been submitted/i"]:
        try:
            if page.locator(sel).first.count():
                confirmed = True
                break
        except Exception:
            continue

    state.mark_applied(url, title=title, company=company, dry_run=False)
    out.update(status="applied", reason="confirmed" if confirmed else "unconfirmed")
    return out


# ───────────────────────── public entry-point ─────────────────────────

@contextmanager
def _browser_session(headless: bool, session_state: Optional[str]):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=headless)
        ctx_kwargs = {}
        if session_state and os.path.exists(session_state):
            ctx_kwargs["storage_state"] = session_state
        elif state.session_path():
            ctx_kwargs["storage_state"] = state.session_path()
        ctx = browser.new_context(**ctx_kwargs)
        try:
            yield ctx
            try:
                state.save_session(ctx)
            except Exception:
                pass
        finally:
            ctx.close()
            browser.close()


def run_internshala_bot(
    email: str,
    password: str,
    resume_path: str,
    *,
    gemini_api_key: Optional[str] = None,
    session_state: Optional[str] = None,
    target: int = 20,
    per_category: int = 8,
    dry_run: bool = False,
    headless: bool = True,
    on_event: Optional[Callable] = None,
    categories: Optional[list[str]] = None,
) -> dict:
    """
    Run the Internshala auto-applier from the API.

    Streams progress via `on_event(dict)`. Returns a final summary dict.
    """
    if gemini_api_key:
        os.environ["GEMINI_API_KEY"] = gemini_api_key

    if not email or not password:
        return {"ok": False, "error": "email and password are required"}
    if not os.path.exists(resume_path):
        return {"ok": False, "error": f"resume not found at {resume_path}"}

    try:
        resume_text = extract_resume_text(resume_path)
    except Exception as e:
        return {"ok": False, "error": f"resume parse failed: {e}"}

    _emit(on_event, "start", target=target, dry_run=dry_run,
          headless=headless, resume_len=len(resume_text))

    results: List[dict] = []
    counts = {"applied": 0, "skipped": 0, "failed": 0}
    cats = categories or DEFAULT_SKILL_URLS

    with _browser_session(headless, session_state) as ctx:
        page = ctx.new_page()

        if not _ensure_logged_in(page, email, password, on_event):
            return {"ok": False, "error": "Login failed (captcha or wrong creds)."}

        # Harvest
        _emit(on_event, "harvest_start", categories=len(cats))
        seen = set(state.load_applied().keys()) | set(state.load_failed().keys()) | set(state.load_skipped().keys())
        candidates: list[str] = []
        for cat_url in cats:
            new = _collect_links(page, cat_url, seen, max_per_cat=per_category)
            cat_name = cat_url.split("/internships/")[1].rstrip("/")
            _emit(on_event, "harvest", category=cat_name, count=len(new))
            candidates.extend(new)
            if len(candidates) >= target * 3:
                break
        _emit(on_event, "harvest_done", total=len(candidates))

        # Apply loop
        applied = 0
        for i, url in enumerate(candidates, 1):
            if applied >= target:
                break
            _emit(on_event, "job_start", index=i, total=len(candidates), url=url)
            try:
                outcome = _apply_to_one(page, url, resume_text, dry_run, on_event)
            except Exception as e:
                outcome = {"url": url, "status": "failed",
                           "reason": f"exception:{e}", "qa": [],
                           "title": "", "company": ""}
                state.mark_failed(url, str(e))

            results.append(outcome)
            status = outcome["status"]
            if status == "applied":
                counts["applied"] += 1
                applied += 1
                if applied % 5 == 0:
                    state.save_session(ctx)
            elif status == "skipped":
                counts["skipped"] += 1
            else:
                counts["failed"] += 1
            _emit(on_event, "job_done", **outcome)
            _delay(2.5, 5.0)

    summary = {
        "ok": True,
        "counts": counts,
        "results": results,
        "target": target,
        "dry_run": dry_run,
    }
    _emit(on_event, "summary", **summary)
    return summary

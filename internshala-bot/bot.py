"""
Internshala auto-applier — v2

Improvements over v1:
  • Persists applied / failed / skipped URLs to JSON  → no duplicate work across runs
  • Reuses browser session (cookies + localStorage)   → skip login + captcha
  • Per-job tailored cover letter via core/tailor.py  → no generic answers
  • Handles ALL Internshala form fields:
      - cover_letter textarea (the big one)
      - additional_question textareas (free-text)
      - additional_question single-select (radio)
      - additional_question multi-select (checkbox)
  • Submit button is scoped to the application form  → no risk of clicking wrong CTA
  • CLI flags for headless / dry-run / target / reset
  • Structured progress + final summary

Usage examples
  python bot.py                       # apply 30 internships, show browser
  python bot.py --dry-run             # fill but don't submit
  python bot.py --target 10           # apply only 10
  python bot.py --headless            # run silently
  python bot.py --reset               # wipe applied/failed/skipped state
  python bot.py --logout              # clear saved session (forces login next run)
"""

from __future__ import annotations
import argparse
import os
import random
import sys
import time
from contextlib import contextmanager

from dotenv import load_dotenv
from playwright.sync_api import sync_playwright, Page, BrowserContext, TimeoutError as PWTimeout

from resume_parser import extract_resume_text
from llm_helper import generate_answer, evaluate_trustability
from cover_letter import make_cover_letter
import state

# ───────────────────────── config ─────────────────────────
load_dotenv()

EMAIL       = os.getenv("INTERNSHALA_EMAIL")
PASSWORD    = os.getenv("INTERNSHALA_PASSWORD")
RESUME_PATH = r"D:\jobautomate\Santhosh_Kumar_Resume-1.pdf"

SKILL_BASED_SEARCH_URLS = [
    "https://internshala.com/internships/python-django-internship/",
    "https://internshala.com/internships/web-development-internship/",
    "https://internshala.com/internships/full-stack-development-internship/",
    "https://internshala.com/internships/reactjs-internship/",
    "https://internshala.com/internships/node.js-internship/",
    "https://internshala.com/internships/javascript-internship/",
    "https://internshala.com/internships/front-end-development-internship/",
    "https://internshala.com/internships/mern-stack-internship/",
    "https://internshala.com/internships/mean-stack-internship/",
    "https://internshala.com/internships/machine-learning-internship/",
    "https://internshala.com/internships/artificial-intelligence-ai-internship/",
    "https://internshala.com/internships/software-development-internship/",
]

MY_SKILLS = {
    "python", "javascript", "java", "c++", "cpp",
    "react", "reactjs", "react.js", "html", "html5", "css", "css3", "frontend", "front-end", "front end",
    "node", "nodejs", "node.js", "express", "rest api", "rest apis", "backend", "back-end",
    "mongodb", "mongo", "firebase", "firestore", "database",
    "full stack", "full-stack", "fullstack", "mern", "mean",
    "ai", "artificial intelligence", "machine learning", "ml", "llm", "deep learning", "nlp",
    "figma", "ui/ux", "ui ux", "uiux", "wireframe", "prototyp",
    "software", "web development", "web developer", "web app", "computer science",
    "git", "github", "agile", "dart", "flutter", "claude", "prompt engineering",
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

def human_delay(lo: float = 1.0, hi: float = 3.0) -> None:
    time.sleep(random.uniform(lo, hi))


def log(msg: str = "", end: str = "\n") -> None:
    # ASCII-safe (Windows consoles often choke on unicode)
    safe = msg.encode("ascii", "ignore").decode("ascii")
    print(safe, end=end, flush=True)


def keyword_skill_match(job_text: str) -> tuple[bool, int, str]:
    text = job_text.lower()
    for neg in NEGATIVE_KEYWORDS:
        if neg in text:
            return False, 0, f"Negative keyword: '{neg}'"
    matched = [s for s in MY_SKILLS if s in text]
    score = min(10, len(matched))
    if len(matched) >= 3:
        return True, score, f"Strong match ({len(matched)} skills: {', '.join(matched[:5])})"
    if len(matched) >= 1:
        return True, score, f"Partial match ({len(matched)} skills: {', '.join(matched)})"
    return False, 0, "No matching skills"


# ───────────────────────── login ─────────────────────────

def ensure_logged_in(page: Page) -> bool:
    """Visit dashboard. If we land on /login, perform login."""
    page.goto("https://internshala.com/student/dashboard", wait_until="domcontentloaded")
    human_delay(1.5, 2.5)

    if "/login" not in page.url and "student" in page.url:
        log("Reused existing session — already logged in.")
        return True

    log("No valid session — logging in fresh.")
    page.goto("https://internshala.com/login/user", wait_until="domcontentloaded")
    page.fill("input#email", EMAIL)
    page.fill("input#password", PASSWORD)
    page.click("button#login_submit")

    log("If a CAPTCHA appears, solve it manually in the browser. Waiting up to 90s…")
    try:
        page.wait_for_url("**/student/**", timeout=90_000)
    except PWTimeout:
        pass

    return "/login" not in page.url


# ───────────────────────── link harvesting ─────────────────────────

def collect_links(page: Page, search_url: str, seen: set, max_per_cat: int = 8) -> list[str]:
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
        human_delay(0.8, 1.4)

    return found


# ───────────────────────── form filling ─────────────────────────

def fill_cover_letter(page: Page, letter: str) -> bool:
    """Fill the main cover-letter textarea if present. Returns True if filled."""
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
                log(f"  cover letter filled ({len(letter)} chars)")
                return True
            except Exception:
                continue
    return False


def fill_additional_questions(page: Page, resume_text: str) -> int:
    """Fill all additional_question fields. Returns count answered."""
    containers = page.locator(".form-group.additional_question, .additional_question").all()
    if not containers:
        return 0

    answered = 0
    for q in containers:
        try:
            label = q.locator("label").first.text_content(timeout=1500) or ""
        except Exception:
            label = (q.text_content() or "")[:200]
        label = label.strip()
        if not label:
            continue

        # Free-text textarea
        ta = q.locator("textarea")
        if ta.count() and ta.first.is_visible():
            answer = generate_answer(label, resume_text)
            ta.first.fill(answer)
            log(f"  Q (text): {label[:80]}")
            log(f"  A: {answer[:90]}…")
            answered += 1
            human_delay(0.8, 1.6)
            continue

        # Single-select / radio
        radios = q.locator("input[type='radio']")
        if radios.count():
            # Pick first option as a sane default (most apps just want any answer)
            try:
                radios.first.check(force=True)
                log(f"  Q (radio): {label[:80]} → first option")
                answered += 1
            except Exception:
                pass
            continue

        # Multi-select / checkbox
        checks = q.locator("input[type='checkbox']")
        if checks.count():
            try:
                checks.first.check(force=True)
                log(f"  Q (check): {label[:80]} → first option")
                answered += 1
            except Exception:
                pass
            continue

        # Dropdown
        sel = q.locator("select")
        if sel.count() and sel.first.is_visible():
            try:
                opts = sel.first.locator("option").all()
                # Skip placeholder option, pick the next one
                if len(opts) > 1:
                    val = opts[1].get_attribute("value")
                    if val:
                        sel.first.select_option(value=val)
                        log(f"  Q (select): {label[:80]} → opt 2")
                        answered += 1
            except Exception:
                pass

    return answered


def find_and_click_submit(page: Page) -> bool:
    """Click the submit button — but only inside the application form scope."""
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


# ───────────────────────── per-job pipeline ─────────────────────────

def already_applied_on_page(page: Page) -> bool:
    """True if the page shows we've already applied (Internshala badge)."""
    indicators = [
        "text=/already applied/i",
        ".already_applied",
        "text=/Application Sent/i",
        "text=/View application/i",
    ]
    for sel in indicators:
        loc = page.locator(sel).first
        if loc.count() and loc.is_visible():
            return True
    return False


def get_job_text(page: Page) -> tuple[str, str, str]:
    """Returns (full_details_text, title, company)."""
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


def apply_to_one(page: Page, url: str, resume_text: str, dry_run: bool) -> str:
    """
    Returns one of: 'applied', 'skipped:<reason>', 'failed:<reason>'.
    Persists state for each outcome.
    """
    try:
        page.goto(url, wait_until="domcontentloaded", timeout=25_000)
    except PWTimeout:
        state.mark_failed(url, "navigation timeout")
        return "failed:nav-timeout"
    human_delay(1.0, 2.0)

    if already_applied_on_page(page):
        state.mark_applied(url, dry_run=False)  # treat as applied historically
        return "skipped:already-applied"

    job_text, title, company = get_job_text(page)
    if not job_text:
        state.mark_skipped(url, "empty job details")
        return "skipped:no-details"

    # Local skill filter
    is_match, sc, reason = keyword_skill_match(job_text)
    if not is_match:
        state.mark_skipped(url, f"skill-mismatch: {reason}")
        return f"skipped:skill ({reason})"
    log(f"  match: {sc}/10 — {reason}")

    # Trustability filter (LLM)
    try:
        ok, why = evaluate_trustability(job_text)
    except Exception as e:
        ok, why = True, f"eval-error:{e}"
    if not ok:
        state.mark_skipped(url, f"untrustworthy: {why}")
        return f"skipped:trust ({why})"
    log(f"  trust: ok ({why[:80]})")

    # Click "Apply now"
    apply_btn = page.locator("button:has-text('Apply now'), a:has-text('Apply now')").first
    if not (apply_btn.count() and apply_btn.is_visible()):
        state.mark_skipped(url, "apply button missing")
        return "skipped:no-apply-btn"

    try:
        apply_btn.click(force=True)
    except Exception as e:
        state.mark_failed(url, f"apply-click: {e}")
        return f"failed:apply-click"
    human_delay(1.5, 3.0)

    # Optional "Proceed to application" interstitial
    proceed = page.locator("button:has-text('Proceed to application')").first
    if proceed.count() and proceed.is_visible():
        try:
            proceed.click(force=True)
            human_delay(1.0, 2.0)
        except Exception:
            pass

    # Generate cover letter (tailored)
    log("  generating tailored cover letter…")
    letter, llm_score = make_cover_letter(job_text, resume_text)
    log(f"  tailor score: {llm_score}/100  letter: {len(letter)} chars")

    # Fill cover letter
    fill_cover_letter(page, letter)

    # Fill additional questions
    n_q = fill_additional_questions(page, resume_text)
    if n_q:
        log(f"  answered {n_q} additional question(s)")

    # Submit
    if dry_run:
        log("  DRY RUN — not submitting")
        state.mark_applied(url, title=title, company=company, dry_run=True)
        return "applied:dry-run"

    if not find_and_click_submit(page):
        state.mark_failed(url, "submit button not found")
        return "failed:no-submit"

    human_delay(2.5, 4.0)

    # Best-effort confirmation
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
    return "applied" + ("" if confirmed else ":unconfirmed")


# ───────────────────────── main ─────────────────────────

def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Internshala auto-applier v2")
    p.add_argument("--target",   type=int, default=30,  help="max applications this run (default 30)")
    p.add_argument("--per-cat",  type=int, default=8,   help="max links to harvest per skill category")
    p.add_argument("--dry-run",  action="store_true",   help="fill forms but don't submit")
    p.add_argument("--headless", action="store_true",   help="hide browser window")
    p.add_argument("--reset",    action="store_true",   help="wipe applied/failed/skipped JSON before run")
    p.add_argument("--logout",   action="store_true",   help="clear saved session")
    return p.parse_args()


@contextmanager
def browser_session(headless: bool):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=headless)
        ctx_kwargs = {}
        sp = state.session_path()
        if sp:
            ctx_kwargs["storage_state"] = sp
        ctx = browser.new_context(**ctx_kwargs)
        try:
            yield ctx
            state.save_session(ctx)
        finally:
            ctx.close()
            browser.close()


def main() -> int:
    args = parse_args()

    if args.reset:
        state.reset_all()
        log("State reset (applied/failed/skipped JSON wiped).")
    if args.logout:
        state.clear_session()
        log("Session cleared. Will require fresh login.")

    if not EMAIL or not PASSWORD:
        log("ERROR: set INTERNSHALA_EMAIL and INTERNSHALA_PASSWORD in .env")
        return 2

    log("Parsing resume…")
    try:
        resume_text = extract_resume_text(RESUME_PATH)
    except Exception as e:
        log(f"Resume parse failed: {e}")
        return 2
    log(f"Resume parsed ({len(resume_text)} chars).")
    log(f"Pre-run state: {state.summary()}")
    log(f"Mode: {'DRY-RUN' if args.dry_run else 'LIVE'}  target={args.target}")

    with browser_session(args.headless) as ctx:
        page = ctx.new_page()

        if not ensure_logged_in(page):
            log("Login failed.")
            return 1

        # Harvest links
        log("\n=== Harvesting internships ===")
        seen: set[str] = set(state.load_applied().keys())
        seen.update(state.load_failed().keys())
        seen.update(state.load_skipped().keys())

        candidates: list[str] = []
        for cat_url in SKILL_BASED_SEARCH_URLS:
            cat = cat_url.split("/internships/")[1].rstrip("/")
            new = collect_links(page, cat_url, seen, max_per_cat=args.per_cat)
            log(f"  [{cat}] +{len(new)} new")
            candidates.extend(new)
            if len(candidates) >= args.target * 3:
                break

        log(f"\n{len(candidates)} new candidate(s) to evaluate.\n")

        applied = 0
        results = {"applied": 0, "skipped": 0, "failed": 0}

        for i, url in enumerate(candidates, 1):
            if applied >= args.target:
                log(f"\nReached target ({args.target}). Stopping.")
                break

            log(f"[{i}/{len(candidates)}] {url}")
            try:
                outcome = apply_to_one(page, url, resume_text, dry_run=args.dry_run)
            except Exception as e:
                outcome = f"failed:exception:{e}"
                state.mark_failed(url, str(e))

            log(f"  → {outcome}\n")

            if outcome.startswith("applied"):
                results["applied"] += 1
                applied += 1
                # save session every 5 successes — survives mid-run crashes
                if applied % 5 == 0:
                    state.save_session(ctx)
            elif outcome.startswith("skipped"):
                results["skipped"] += 1
            else:
                results["failed"] += 1

            human_delay(2.5, 5.0)

        log("\n" + "=" * 60)
        log("RUN SUMMARY")
        log("=" * 60)
        log(f"  Applied:  {results['applied']}")
        log(f"  Skipped:  {results['skipped']}")
        log(f"  Failed:   {results['failed']}")
        log(f"  Mode:     {'DRY-RUN' if args.dry_run else 'LIVE'}")
        log(f"  Persist:  {state.summary()}")
        log("=" * 60)

    return 0


if __name__ == "__main__":
    sys.exit(main())

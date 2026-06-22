"""
Multi-platform job scraper
Searches LinkedIn, Indeed, Naukri, Internshala for relevant positions.

All scrapers are best-effort — sites change DOM and may rate-limit.
On error, the scraper logs and returns what it has so far.
"""

from __future__ import annotations
import re
import time
from typing import List
from playwright.sync_api import Page, TimeoutError as PWTimeout


# ───────────────────────── data model ─────────────────────────

class JobListing:
    def __init__(
        self,
        title: str,
        company: str,
        location: str,
        url: str,
        description: str = "",
        recruiter_email: str = "",
        platform: str = "",
    ):
        self.title = title.strip() if title else ""
        self.company = company.strip() if company else ""
        self.location = location.strip() if location else ""
        self.url = url
        self.description = description
        self.recruiter_email = recruiter_email
        self.platform = platform
        self.relevance_score = 0

    def to_dict(self) -> dict:
        return {
            "title": self.title,
            "company": self.company,
            "location": self.location,
            "url": self.url,
            "description": (self.description or "")[:600],
            "recruiter_email": self.recruiter_email,
            "platform": self.platform,
            "relevance_score": self.relevance_score,
        }


# ───────────────────────── helpers ─────────────────────────

_EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")


def extract_emails_from_text(text: str) -> List[str]:
    """Extract email addresses, drop obvious non-recruiter ones."""
    if not text:
        return []
    raw = set(_EMAIL_RE.findall(text))
    bad = ("noreply", "no-reply", "support", "info@", "admin@", "donotreply",
           "newsletter", "marketing", "privacy", "abuse", "sentry.io",
           "wixpress", "sentry-next.wixpress", "example.com")
    return [e for e in raw if not any(b in e.lower() for b in bad)]


def _safe_text(loc, timeout: int = 1500) -> str:
    try:
        if loc.count():
            return (loc.first.text_content(timeout=timeout) or "").strip()
    except Exception:
        pass
    return ""


def _safe_attr(loc, attr: str) -> str:
    try:
        if loc.count():
            return (loc.first.get_attribute(attr) or "").strip()
    except Exception:
        pass
    return ""


# ───────────────────────── Internshala ─────────────────────────

def scrape_internshala(page: Page, search_query: str, max_jobs: int = 20) -> List[JobListing]:
    jobs: List[JobListing] = []
    slug = search_query.lower().strip().replace(" ", "-")
    url = f"https://internshala.com/internships/{slug}-internship/"
    try:
        page.goto(url, wait_until="domcontentloaded", timeout=15000)
        time.sleep(3)
        cards = page.locator(".individual_internship").all()[:max_jobs]
        for card in cards:
            try:
                title = _safe_text(card.locator("a.job-title-href, h2.job-internship-name a"))
                company = _safe_text(card.locator("p.company-name, .company_name p"))
                location = _safe_text(card.locator(".row-1-item.locations span a, .row-1-item.locations span")) or "Remote"
                href = _safe_attr(card.locator("a.job-title-href, a[href*='/internship/detail/']"), "href")
                if not (title and href):
                    continue
                full_url = ("https://internshala.com" + href) if href.startswith("/") else href
                jobs.append(JobListing(title, company, location, full_url, platform="Internshala"))
            except Exception:
                continue
    except Exception as e:
        print(f"[Internshala] scrape error: {e}")
    return jobs


# ───────────────────────── LinkedIn (public guest search) ─────────────────────────

def scrape_linkedin(page: Page, search_query: str, max_jobs: int = 20) -> List[JobListing]:
    """LinkedIn's public guest endpoint — works without login."""
    jobs: List[JobListing] = []
    q = search_query.replace(" ", "%20")
    url = (
        "https://www.linkedin.com/jobs/search?"
        f"keywords={q}&location=India&f_E=1&position=1&pageNum=0"
    )
    try:
        page.goto(url, wait_until="domcontentloaded", timeout=15000)
        time.sleep(3)
        for _ in range(3):
            page.evaluate("window.scrollBy(0, 1200)")
            time.sleep(1)
        cards = page.locator("div.job-search-card, div.base-card").all()[:max_jobs]
        for card in cards:
            try:
                title = _safe_text(card.locator(".base-search-card__title, h3"))
                company = _safe_text(card.locator(".base-search-card__subtitle, h4"))
                location = _safe_text(card.locator(".job-search-card__location"))
                href = _safe_attr(card.locator("a.base-card__full-link, a"), "href")
                if not (title and href):
                    continue
                jobs.append(JobListing(title, company, location, href, platform="LinkedIn"))
            except Exception:
                continue
    except Exception as e:
        print(f"[LinkedIn] scrape error: {e}")
    return jobs


# ───────────────────────── Indeed ─────────────────────────

def scrape_indeed(page: Page, search_query: str, location: str = "India",
                  max_jobs: int = 20) -> List[JobListing]:
    jobs: List[JobListing] = []
    q = search_query.replace(" ", "+")
    url = f"https://in.indeed.com/jobs?q={q}&l={location}"
    try:
        page.goto(url, wait_until="domcontentloaded", timeout=15000)
        time.sleep(3)
        cards = page.locator("div.job_seen_beacon, div.cardOutline, li div.cardOutline").all()[:max_jobs]
        for card in cards:
            try:
                title = _safe_text(card.locator("h2.jobTitle, h2"))
                company = _safe_text(card.locator(".companyName, [data-testid='company-name']"))
                loc_text = _safe_text(card.locator(".companyLocation, [data-testid='text-location']"))
                href = _safe_attr(card.locator("a.jcs-JobTitle, h2 a"), "href")
                if not (title and href):
                    continue
                full = href if href.startswith("http") else f"https://in.indeed.com{href}"
                jobs.append(JobListing(title, company, loc_text or location, full, platform="Indeed"))
            except Exception:
                continue
    except Exception as e:
        print(f"[Indeed] scrape error: {e}")
    return jobs


# ───────────────────────── Naukri ─────────────────────────

def scrape_naukri(page: Page, search_query: str, max_jobs: int = 20) -> List[JobListing]:
    """
    Naukri.com public search.
    URL shape: https://www.naukri.com/<slug>-jobs
    e.g. python-developer-jobs, full-stack-developer-jobs
    """
    jobs: List[JobListing] = []
    slug = search_query.lower().strip().replace(" ", "-")
    # Drop trailing 'internship' to broaden Naukri results (Naukri is mostly jobs)
    slug = re.sub(r"-internship$", "", slug)
    url = f"https://www.naukri.com/{slug}-jobs"
    try:
        page.goto(url, wait_until="domcontentloaded", timeout=20000)
        time.sleep(3)
        # Naukri renders job tiles inside .srp-jobtuple-wrapper / .jobTuple
        cards = page.locator(
            "div.srp-jobtuple-wrapper, .jobTuple, article.jobTuple"
        ).all()[:max_jobs]
        for card in cards:
            try:
                title = _safe_text(card.locator("a.title, a[data-id]"))
                company = _safe_text(card.locator("a.subTitle, span.companyName, .comp-name"))
                location = _safe_text(card.locator(".locWdth, .location, span.loc"))
                href = _safe_attr(card.locator("a.title, a[data-id]"), "href")
                if not (title and href):
                    continue
                jobs.append(JobListing(title, company, location, href, platform="Naukri"))
            except Exception:
                continue
    except Exception as e:
        print(f"[Naukri] scrape error: {e}")
    return jobs


# ───────────────────────── Wellfound (formerly AngelList) ─────────────────────────

def scrape_wellfound(page: Page, search_query: str, max_jobs: int = 15) -> List[JobListing]:
    """Best-effort Wellfound (AngelList Talent) public search."""
    jobs: List[JobListing] = []
    q = search_query.replace(" ", "%20")
    url = f"https://wellfound.com/role/r/{q.lower()}"
    try:
        page.goto(url, wait_until="domcontentloaded", timeout=15000)
        time.sleep(3)
        cards = page.locator("[data-test='StartupResult'], div.styles_component__uPJhe").all()[:max_jobs]
        for card in cards:
            try:
                title = _safe_text(card.locator("a[href*='/jobs/']"))
                company = _safe_text(card.locator("h2, .styles_name__"))
                location = _safe_text(card.locator("[data-test='LocationTag']"))
                href = _safe_attr(card.locator("a[href*='/jobs/']"), "href")
                if not (title and href):
                    continue
                full = href if href.startswith("http") else f"https://wellfound.com{href}"
                jobs.append(JobListing(title, company, location, full, platform="Wellfound"))
            except Exception:
                continue
    except Exception as e:
        print(f"[Wellfound] scrape error: {e}")
    return jobs


# ───────────────────────── job detail fetch ─────────────────────────

def get_job_details(page: Page, job: JobListing) -> JobListing:
    """Fetch full description + try to extract a recruiter email."""
    try:
        page.goto(job.url, wait_until="domcontentloaded", timeout=15000)
        time.sleep(2)
        desc_selectors = [
            ".detail_view", ".job-description", ".jobsearch-jobDescriptionText",
            ".description", "#job-details", ".show-more-less-html__markup",
            ".styles_JDC__dang-inner-html", ".styles_jhc__jdSec",
        ]
        for sel in desc_selectors:
            if page.locator(sel).count():
                t = _safe_text(page.locator(sel), timeout=3000)
                if t:
                    job.description = t
                    break
        try:
            html = page.content()
        except Exception:
            html = ""
        emails = extract_emails_from_text(html)
        if emails:
            job.recruiter_email = emails[0]
    except Exception as e:
        print(f"  [details] {job.url[:80]}… → {e}")
    return job


# ───────────────────────── orchestrator ─────────────────────────

PLATFORM_FNS = {
    "Internshala": scrape_internshala,
    "LinkedIn":    scrape_linkedin,
    "Indeed":      scrape_indeed,
    "Naukri":      scrape_naukri,
    # Wellfound is opt-in (often gated behind login)
}


def search_all_platforms(
    page: Page,
    search_query: str,
    max_per_platform: int = 10,
    platforms: list[str] | None = None,
) -> List[JobListing]:
    """
    Search the given platforms (defaults to all in PLATFORM_FNS) for `search_query`
    and return the union of results.
    """
    pls = platforms or list(PLATFORM_FNS.keys())
    out: List[JobListing] = []
    for name in pls:
        fn = PLATFORM_FNS.get(name)
        if not fn:
            continue
        print(f"[search] {name}: '{search_query}'")
        try:
            out.extend(fn(page, search_query, max_per_platform))
        except Exception as e:
            print(f"[search] {name} failed: {e}")
    print(f"[search] total: {len(out)} listings from {len(pls)} platform(s)")
    return out

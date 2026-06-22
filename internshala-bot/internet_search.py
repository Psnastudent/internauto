"""
Internet-based internship finder using Gemini + Google Search grounding.

Instead of scraping search engines (which block headless browsers),
we use Gemini's built-in search capabilities to find real internships
from any platform worldwide, then verify company legitimacy.
"""

from __future__ import annotations
import json
import os
import re
from typing import List
from google import genai
from job_scraper import JobListing


def search_internet_internships(
    query: str,
    max_results: int = 15,
    api_key: str = "",
) -> List[JobListing]:
    """
    Use Gemini to search the internet for real internship listings.
    Returns structured JobListing objects.
    """
    key = api_key or os.getenv("GEMINI_API_KEY", "")
    if not key:
        return []

    client = genai.Client(api_key=key)

    prompt = f"""Search the internet for real, currently-active internship listings matching: "{query}"

Find internships from ANY platform worldwide (Indeed, Naukri, Glassdoor, LinkedIn, Internshala, Wellfound, Unstop, SimplyHired, company career pages, etc.).

Return EXACTLY a JSON array of objects. Each object must have:
- "title": the job/internship title
- "company": company name
- "location": city/country or "Remote"
- "url": the actual application URL (must be a real working URL)
- "platform": which platform/site it's from
- "description": 1-2 sentence description of the role

Return {max_results} internships maximum. Only include REAL listings you found. Do NOT invent fake ones.
Respond with ONLY the JSON array, no other text."""

    try:
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt,
            config={
                "tools": [{"google_search": {}}],
            },
        )
        text = response.text.strip()
        # Extract JSON array from response
        match = re.search(r"\[.*\]", text, re.DOTALL)
        if not match:
            print(f"[Internet] No JSON array in response: {text[:200]}")
            return []

        data = json.loads(match.group())
        jobs = []
        for item in data[:max_results]:
            if not isinstance(item, dict):
                continue
            if not item.get("title") or not item.get("url"):
                continue
            jobs.append(JobListing(
                title=item.get("title", ""),
                company=item.get("company", ""),
                location=item.get("location", "Not specified"),
                url=item.get("url", ""),
                description=item.get("description", ""),
                platform=f"Internet ({item.get('platform', 'Web')})",
            ))
        return jobs
    except Exception as e:
        print(f"[Internet] search error: {e}")
        return []


def verify_company_trust(company: str, api_key: str = "") -> dict:
    """
    Use Gemini + Google Search to verify if a company is legitimate.
    Returns {trusted: bool, reason: str, signals: list, score: int}
    """
    key = api_key or os.getenv("GEMINI_API_KEY", "")
    if not key or not company:
        return {"trusted": False, "reason": "Cannot verify", "signals": [], "score": 0}

    client = genai.Client(api_key=key)

    prompt = f"""Search the internet and verify if "{company}" is a legitimate, trustworthy company for internships.

Check for:
1. Does it have a real website?
2. Does it have LinkedIn/Glassdoor presence?
3. Are there employee reviews?
4. Any scam reports or red flags?
5. Is it a registered company?

Respond with ONLY this JSON (no other text):
{{
  "trusted": true/false,
  "score": 0-10,
  "reason": "one sentence explanation",
  "signals": ["signal 1", "signal 2", ...]
}}"""

    try:
        response = client.models.generate_content(
            model="gemini-2.0-flash-lite",
            contents=prompt,
            config={
                "tools": [{"google_search": {}}],
            },
        )
        text = response.text.strip()
        match = re.search(r"\{.*\}", text, re.DOTALL)
        if match:
            data = json.loads(match.group())
            return {
                "trusted": bool(data.get("trusted", False)),
                "reason": data.get("reason", ""),
                "signals": data.get("signals", []),
                "score": int(data.get("score", 0)),
            }
    except Exception as e:
        print(f"[Internet] trust verify error for '{company}': {e}")

    return {"trusted": True, "reason": "Verification inconclusive", "signals": [], "score": 5}


def search_and_verify(
    query: str,
    max_results: int = 15,
    verify: bool = True,
    api_key: str = "",
) -> List[dict]:
    """
    Search for internships via internet AND verify each company.
    Returns list of dicts with job info + trust data.
    """
    jobs = search_internet_internships(query, max_results, api_key)
    results = []

    for job in jobs:
        trust = {"trusted": True, "reason": "Not verified", "signals": [], "score": 5}
        if verify and job.company:
            trust = verify_company_trust(job.company, api_key)

        job_dict = job.to_dict()
        job_dict["trust"] = trust
        job_dict["verified"] = verify
        results.append(job_dict)

    return results

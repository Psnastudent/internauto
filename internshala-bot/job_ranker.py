"""
Job relevance ranking system
Scores and ranks jobs based on resume match
"""

from typing import List
from job_scraper import JobListing
from core.tailor import generate_tailored_application


def rank_jobs_by_relevance(jobs: List[JobListing], resume_text: str) -> List[JobListing]:
    """
    Score each job against the resume and sort by relevance.
    Uses the tailor.py match scoring system.
    """
    print(f"Ranking {len(jobs)} jobs...")
    
    for i, job in enumerate(jobs, 1):
        try:
            # Use the existing match scoring from tailor.py
            result = generate_tailored_application(job.description or job.title, resume_text)
            job.relevance_score = result.match_score
            print(f"  [{i}/{len(jobs)}] {job.title[:50]} - Score: {job.relevance_score}")
        except Exception as e:
            print(f"  [{i}/{len(jobs)}] {job.title[:50]} - Error: {e}")
            job.relevance_score = 0
    
    # Sort by relevance score (highest first)
    jobs.sort(key=lambda x: x.relevance_score, reverse=True)
    
    return jobs


def filter_relevant_jobs(jobs: List[JobListing], min_score: int = 60) -> List[JobListing]:
    """Filter jobs above a minimum relevance threshold."""
    return [j for j in jobs if j.relevance_score >= min_score]

import os
import json
from google import genai
from pydantic import BaseModel
from dotenv import load_dotenv

load_dotenv()

class TailoredContent(BaseModel):
    match_score: int
    rationale: str
    tailored_bullets: list[str]
    cover_letter: str

def generate_tailored_application(job_description: str, base_resume: str) -> TailoredContent:
    """
    Evaluates the job description against the base resume and generates
    a tailored CV (bullets) and cover letter.
    
    WARNING: Strict no-fabrication guardrails are enforced by the prompt.
    """
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise ValueError("GEMINI_API_KEY not found in environment.")
        
    client = genai.Client(api_key=api_key)
    
    prompt = f"""
    You are an expert career advisor and technical recruiter.
    I will provide you with a Candidate's Base Resume and a Job Description.
    Your task is to analyze them and provide tailored content for an application.

    CRITICAL NO-FABRICATION RULE:
    You MUST NOT invent, fabricate, or exaggerate any skills, experiences, or degrees that are not explicitly mentioned or clearly implied by the Base Resume. If the job requires a skill the candidate does not have, you may highlight their ability to learn quickly or point to adjacent/transferable skills they DO have, but NEVER claim they have a skill they don't. A wrongly-tailored CV with fake skills is a failure condition.

    Candidate's Base Resume:
    {base_resume}

    Target Job Description:
    {job_description}

    Tasks:
    1. match_score: Calculate an honest match score from 1 to 100 based on overlapping skills and requirements.
    2. rationale: Provide a 1-2 sentence explanation for the score.
    3. tailored_bullets: Rewrite or select the top 3-5 bullet points from the candidate's resume that are MOST relevant to this job description. Optimize the phrasing for ATS keywords found in the job description, BUT DO NOT ADD FAKE SKILLS.
    4. cover_letter: Draft a concise, punchy cover letter (under 200 words) tailored to this specific role, referencing real experiences from the resume that align with the job's needs.
    """

    response = client.models.generate_content(
        model='gemini-2.5-flash',
        contents=prompt,
        config={
            "response_mime_type": "application/json",
            "response_schema": list[TailoredContent],
        },
    )
    
    # Parse the response
    try:
        data = json.loads(response.text)
        # Handle if it returns a list or a single object based on schema
        if isinstance(data, list):
            data = data[0]
        return TailoredContent(**data)
    except Exception as e:
        print(f"Error parsing tailored content: {e}")
        print(f"Raw response: {response.text}")
        raise

if __name__ == "__main__":
    # Test execution
    dummy_resume = "Software Engineering student. Knows Python, React, Node.js. Built a weather app."
    dummy_job = "Looking for a Python developer with experience in Django. Bonus if you know React."
    
    try:
        result = generate_tailored_application(dummy_job, dummy_resume)
        print(f"Score: {result.match_score}/100")
        print(f"Rationale: {result.rationale}")
        print(f"Bullets: {result.tailored_bullets}")
        print(f"Cover Letter:\n{result.cover_letter}")
    except Exception as ex:
        print(f"Test failed: {ex}")

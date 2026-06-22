import os
from google import genai
from dotenv import load_dotenv

load_dotenv()

def draft_outreach_email(job_description: str, base_resume: str) -> str:
    """
    Drafts a short, specific recruiter outreach email referencing the role 
    and the candidate's relevant background.
    
    WARNING: Strict no-fabrication guardrails are enforced.
    """
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise ValueError("GEMINI_API_KEY not found in environment.")
        
    client = genai.Client(api_key=api_key)
    
    prompt = f"""
    You are an expert career advisor drafting a cold outreach email to a recruiter or hiring manager.
    I will provide you with a Candidate's Base Resume and a Job Description.

    CRITICAL NO-FABRICATION RULE:
    You MUST NOT invent, fabricate, or exaggerate any skills, experiences, or degrees that are not explicitly mentioned or clearly implied by the Base Resume. If the job requires a skill the candidate does not have, focus on the skills they DO have that are transferable. A fake claim in an outreach email is a failure condition.

    Candidate's Base Resume:
    {base_resume}

    Target Job Description:
    {job_description}

    Task:
    Draft a concise, polite, and highly specific outreach email (under 150 words).
    - It should mention the candidate's interest in the role.
    - It should highlight 1-2 actual experiences from the resume that make them a good fit.
    - It should end with a polite call to action (e.g., asking for a brief chat or pointing them to the attached application).
    - Do not use placeholders like [Insert Link] if not necessary, but keep [Hiring Manager Name] or similar where appropriate.
    
    Respond ONLY with the email text. Do not include any meta-commentary.
    """

    response = client.models.generate_content(
        model='gemini-2.5-flash',
        contents=prompt
    )
    
    return response.text.strip()

if __name__ == "__main__":
    # Test execution
    dummy_resume = "Software Engineering student. Knows Python, React, Node.js. Built a weather app."
    dummy_job = "Looking for a Python developer with experience in Django. Bonus if you know React."
    
    try:
        email = draft_outreach_email(dummy_job, dummy_resume)
        print("Outreach Email:")
        print("-" * 40)
        print(email)
        print("-" * 40)
    except Exception as ex:
        print(f"Test failed: {ex}")

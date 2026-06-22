from google import genai
import os
import time
from dotenv import load_dotenv

load_dotenv()

def generate_answer(question, resume_text):
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise ValueError("GEMINI_API_KEY not found in .env file.")
    
    client = genai.Client(api_key=api_key)
    
    prompt = f"""
    You are an applicant applying for a software engineering internship. 
    Based on the following resume text, please answer the internship application question below.
    The answer should be professional, concise (under 150 words), and directly highlight relevant skills and experiences from the resume. If the resume does not contain exact matching experience, focus on related transferable skills or eagerness to learn. Do not include placeholders or generic advice, just write the answer as if you were the applicant.

    Resume Text:
    {resume_text}

    Application Question:
    {question}
    
    Answer:
    """
    
    for attempt in range(4):
        try:
            response = client.models.generate_content(
                model='gemini-2.0-flash-lite',
                contents=prompt
            )
            return response.text.strip()
        except Exception as e:
            if "429" in str(e) or "503" in str(e):
                print(f"Rate limited or unavailable ({e}). Sleeping 60s and retrying (attempt {attempt+1}/4)...")
                time.sleep(60)
            else:
                raise e
    raise Exception("Max retries exceeded")

def evaluate_trustability(job_description_text):
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise ValueError("GEMINI_API_KEY not found in .env file.")
    
    client = genai.Client(api_key=api_key)
    
    prompt = f"""
    You are a job security analyst. Your task is to evaluate the following internship posting and determine if it is trustworthy or potentially a scam/untrustworthy.
    
    Red flags to watch out for:
    - Asking for money, security deposits, or "training fees"
    - Multi-Level Marketing (MLM) schemes or "commission-only" jobs disguised as internships
    - Extremely vague job descriptions with unrealistic promises
    - Unpaid internships that demand unreasonable full-time hours for core business work with no clear learning value (use your judgement here, some unpaid internships are okay if they are genuine learning experiences).

    Job Posting Details:
    {job_description_text}
    
    Respond STRICTLY in the following format. Do not add any other text.
    TRUSTABLE: True or False
    REASON: A one-sentence explanation of why.
    """
    
    for attempt in range(4):
        try:
            response = client.models.generate_content(
                model='gemini-2.0-flash-lite',
                contents=prompt
            )
            text = response.text.strip().upper()
            
            is_trustable = True
            if "TRUSTABLE: FALSE" in text:
                is_trustable = False
                
            reason_start = text.find("REASON:")
            if reason_start != -1:
                reason = text[reason_start + 7:].strip()
            else:
                reason = "No reason provided."
                
            return is_trustable, reason
        except Exception as e:
            if "429" in str(e) or "503" in str(e):
                print(f"Rate limited or unavailable ({e}). Sleeping 60s and retrying (attempt {attempt+1}/4)...")
                time.sleep(60)
            else:
                # If the LLM fails for other reasons, default to True so we don't block legitimate applications
                return True, f"Error evaluating: {e}"
    
    return True, "Error evaluating: Max retries exceeded"

def evaluate_skill_match(job_description_text, resume_text):
    """Uses Gemini to evaluate if the internship matches the applicant's skills."""
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise ValueError("GEMINI_API_KEY not found in .env file.")
    
    client = genai.Client(api_key=api_key)
    
    prompt = f"""
    You are a career advisor evaluating whether an internship posting is a good match for the applicant based on their resume.
    
    Consider these factors:
    - Do the required skills overlap with the applicant's skills? (e.g., Python, React, Node.js, JavaScript, MongoDB, Firebase, Figma, etc.)
    - Is the role related to the applicant's field? (Computer Science, Web Development, Full-Stack, Frontend, Backend, UI/UX, AI/ML)
    - Could the applicant realistically perform well based on their experience and projects?
    
    Be reasonably flexible — if the applicant has 50%+ of the required skills or strong transferable skills, consider it a MATCH.
    Only mark as NOT a match if the role is clearly unrelated (e.g., mechanical engineering, sales, content writing with no tech component, HR).

    Applicant's Resume:
    {resume_text}

    Internship Posting:
    {job_description_text}
    
    Respond STRICTLY in the following format. Do not add any other text.
    MATCH: True or False
    SCORE: A number from 1-10 indicating how well the skills match
    REASON: A one-sentence explanation
    """
    
    for attempt in range(4):
        try:
            response = client.models.generate_content(
                model='gemini-2.0-flash-lite',
                contents=prompt
            )
            text = response.text.strip().upper()
            
            is_match = True
            if "MATCH: FALSE" in text:
                is_match = False
            
            score = 5  # default
            import re
            score_match = re.search(r'SCORE:\s*(\d+)', text)
            if score_match:
                score = int(score_match.group(1))
                
            reason_start = text.find("REASON:")
            if reason_start != -1:
                reason = text[reason_start + 7:].strip()
            else:
                reason = "No reason provided."
                
            return is_match, score, reason
        except Exception as e:
            if "429" in str(e) or "503" in str(e):
                print(f"Rate limited or unavailable ({e}). Sleeping 15s and retrying (attempt {attempt+1}/4)...")
                time.sleep(15)
            else:
                # Default to match if LLM fails
                return True, 5, f"Error evaluating: {e}"
    
    return True, 5, "Error evaluating: Max retries exceeded"


if __name__ == "__main__":
    # Test script
    print("LLM Helper loaded with modern SDK.")

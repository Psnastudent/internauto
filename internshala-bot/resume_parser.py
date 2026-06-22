import PyPDF2
import os

def extract_resume_text(pdf_path):
    if not os.path.exists(pdf_path):
        raise FileNotFoundError(f"Resume not found at {pdf_path}")
    
    text = ""
    with open(pdf_path, "rb") as file:
        reader = PyPDF2.PdfReader(file)
        for page_num in range(len(reader.pages)):
            page = reader.pages[page_num]
            text += page.extract_text() + "\n"
    return text

if __name__ == "__main__":
    # Test script
    resume_path = r"d:\jobautomate\Santhosh_Kumar_Resume-1.pdf"
    try:
        content = extract_resume_text(resume_path)
        print("Successfully extracted resume text. Length:", len(content))
        print("Snippet:", content[:200])
    except Exception as e:
        print("Error:", e)

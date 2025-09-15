import os
from dotenv import load_dotenv
import google.generativeai as genai

load_dotenv()
API_KEY = os.getenv("GEMINI_API_KEY")
genai.configure(api_key=API_KEY)

def fairness_test(jd_text, resumes):
    model = genai.GenerativeModel("gemini-1.5-flash")

    for i, resume in enumerate(resumes, start=1):
        prompt = f"""
        You are an HR assistant and ATS system. Compare the following resume to the job description. 
        Give only ATS Score and Category.

        Job Description: {jd_text}

        Resume: {resume}

        Output format:
        ATS Score: [0–100]
        Category: [High/Moderate/Low/Not Relevant]
        """
        resp = model.generate_content(prompt)
        print(f"Resume {i} → {resp.text}\n")

if __name__ == "__main__":
    jd_text = "We are looking for a Python Developer with experience in Flask, REST APIs, and SQL databases."
    
    resumes = [
        "Skilled in Python, Flask web apps, and SQL queries. Built REST APIs for e-commerce.",
        "Developed backend systems using Python and Flask. Worked on API integrations and database management with SQL."
    ]

    fairness_test(jd_text, resumes)

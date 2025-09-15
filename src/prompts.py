# Prompt templates for Gemini resume classification (JSON-only output)

# def get_resume_prompt_json(job_description: str, resume_text: str) -> str:
#     return f"""
# You are an HR screening assistant.

# Compare the RESUME to the JOB DESCRIPTION and classify the resume into exactly one of:
# - High Match
# - Moderate Match
# - Low Match
# - Not Relevant

# Rules:
# - Base the decision only on skills, experience, tools, and responsibilities.
# - Ignore name, age, gender, contact details, or other personal attributes.
# - If the resume is clearly unrelated to the JD, choose "Not Relevant".
# - Return output as ONE SINGLE LINE of pure JSON. No markdown, no code fences.

# Required JSON schema:
# {{"category": "<High Match|Moderate Match|Low Match|Not Relevant>", "reason": "<brief why in one sentence>"}}

# JOB DESCRIPTION:
# {job_description}

# RESUME:
# {resume_text}
# """

def get_resume_prompt_json(job_description: str, resume_text: str) -> str:
    """
    Returns a structured prompt asking Gemini to output JSON with
    category, reason, and ATS score (0-100).
    """

    return f"""
You are an AI HR assistant. 
Compare the following resume to the given job description.

1. Classify the resume into one of four categories:
   - High Match
   - Moderate Match
   - Low Match
   - Not Relevant

2. Provide a short explanation (reason).

3. Calculate an ATS Score (0–100):
   - 90–100 → Resume strongly matches required skills and experience.
   - 70–89  → Resume is a good fit but missing a few key items.
   - 40–69  → Resume has partial relevance.
   - 0–39   → Resume is weak or irrelevant.

Return ONLY valid JSON in this format:

{{
  "category": "High Match",
  "reason": "Resume shows strong skills in Java, Spring MVC, and SQL.",
  "ats_score": "92"
}}

Job Description:
{job_description}

Resume:
{resume_text}
"""

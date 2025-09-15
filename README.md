# 📄 HR Resume Screening Assistant (Gemini)

An AI-powered Streamlit app for classifying resumes against job descriptions and generating ATS scores.

## 🚀 Features
- Upload Job Description (TXT, PDF, DOCX, DOC)
- Upload multiple resumes (TXT, PDF, DOCX, DOC)
- Gemini AI evaluates resumes with:
  - **ATS Score (0–100)** + progress bar visualization
  - **Match Category** (High/Moderate/Low/Not Relevant)
  - **Short Reasoning** for transparency
- **Human Review Flag**:
  - If ATS Score between 40–60 → ⚠ Human review required
  - If output Category = Unknown → ⚠ Human review required
- **Ethical Disclaimer**:  
  > ⚠ This tool is an AI assistant. Final screening decisions must be made by HR professionals.
- Logs results in `results/classified_log.csv`
- Download results as CSV
- Preview uploaded job descriptions and resumes
- Fairness check script (`src/fairness_check.py`) to test consistent scoring across different phrasings

## 🛠️ Installation

```bash
# Clone repository
git clone <repo_url>
cd hr_resume_screening_poc

# Install dependencies
pip install -r requirements.txt

# (Optional: ensure Python 3.13 deps are up to date)
py -3.13 -m pip install -U streamlit pypdf python-docx google-generativeai python-dotenv pandas

# Run with default interpreter
# streamlit run app/streamlit_app.py

# Or run explicitly with Python 3.13
py -3.13 -m streamlit run app/streamlit_app.py


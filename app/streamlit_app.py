import os
import re
import streamlit as st
import google.generativeai as genai
from dotenv import load_dotenv
import pandas as pd
from datetime import datetime
from pypdf import PdfReader
from docx import Document

# -------------------- ENV SETUP --------------------
load_dotenv()
API_KEY = os.getenv("GEMINI_API_KEY")

if not API_KEY:
    st.error("No GEMINI_API_KEY found. Please set it in your .env file.")
    st.stop()

genai.configure(api_key=API_KEY)
LOG_PATH = "results/classified_log.csv"

# -------------------- SUPERCHARGED FRONTEND --------------------
st.set_page_config(page_title="HR Resume Screening Assistant", page_icon="📄", layout="wide")

st.markdown("""
    <!-- Bootstrap -->
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
    <!-- Tailwind -->
    <script src="https://cdn.tailwindcss.com"></script>

    <style>
        body {background-color: #f9fafb; font-family: 'Inter', sans-serif;}
        .navbar {
            background: linear-gradient(90deg, #1e3a8a, #2563eb);
            padding: 1rem 2rem;
            border-radius: 0 0 16px 16px;
            box-shadow: 0 4px 10px rgba(0,0,0,0.2);
        }
        .navbar-brand {
            color: white !important;
            font-size: 1.6rem;
            font-weight: 800;
            letter-spacing: 0.8px;
        }
        .nav-link {
            color: #e0e7ff !important;
            margin-left: 20px;
            font-weight: 600;
            transition: 0.3s;
        }
        .nav-link:hover {
            color: #ffffff !important;
            text-decoration: underline;
        }
        .hero {
            padding: 5rem 2rem;
            text-align: center;
            background: linear-gradient(135deg, #2563eb, #1e3a8a);
            color: white;
            border-radius: 16px;
            margin: 2rem auto;
            max-width: 1100px;
            box-shadow: 0 12px 20px rgba(0,0,0,0.25);
            animation: fadeIn 1s ease-in-out;
        }
        .hero h1 {
            font-size: 3rem;
            font-weight: 900;
            line-height: 1.2;
            letter-spacing: -0.5px;
        }
        .hero p {
            font-size: 1.3rem;
            margin-top: 1.2rem;
            opacity: 0.95;
        }
        .btn-cta {
            margin-top: 2rem;
            padding: 0.85rem 1.8rem;
            font-size: 1.2rem;
            font-weight: 700;
            background: linear-gradient(90deg, #facc15, #fbbf24);
            color: #1e3a8a;
            border-radius: 12px;
            box-shadow: 0 4px 10px rgba(0,0,0,0.2);
            transition: 0.3s;
        }
        .btn-cta:hover {
            background: linear-gradient(90deg, #fbbf24, #f59e0b);
            color: #111827;
            transform: scale(1.05);
        }
        .features {
            margin: 3rem auto;
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
            gap: 1.5rem;
            max-width: 1100px;
        }
        .feature-card {
            background: white;
            border-radius: 14px;
            padding: 2rem;
            text-align: center;
            box-shadow: 0 6px 12px rgba(0,0,0,0.1);
            transition: 0.3s;
        }
        .feature-card:hover {
            transform: translateY(-5px);
            box-shadow: 0 12px 20px rgba(0,0,0,0.15);
        }
        .feature-card h3 {
            font-size: 1.5rem;
            font-weight: 700;
            color: #1e3a8a;
            margin-bottom: 1rem;
        }
        .feature-card p {
            color: #374151;
            font-size: 1rem;
        }
        .footer {
            margin-top: 3rem;
            padding: 1.5rem;
            background: #1e3a8a;
            color: #cbd5e1;
            text-align: center;
            border-radius: 12px 12px 0 0;
        }
        @keyframes fadeIn {
            from {opacity: 0; transform: translateY(20px);}
            to {opacity: 1; transform: translateY(0);}
        }
    </style>

    <!-- Navbar -->
    <nav class="navbar d-flex justify-content-between align-items-center">
      <a class="navbar-brand" href="#">📄 HR Screening Pro</a>
      <div>
        <a class="nav-link d-inline" href="#">Home</a>
        <a class="nav-link d-inline" href="#">Upload JD</a>
        <a class="nav-link d-inline" href="#">Resumes</a>
        <a class="nav-link d-inline" href="#">Logs</a>
        <a class="nav-link d-inline" href="#">About</a>
      </div>
    </nav>

    <!-- Hero Section -->
    <div class="hero">
        <h1 class="drop-shadow-lg">AI-Powered Resume Screening</h1>
        <p class="mt-3">Upload Job Descriptions & Resumes → Get ATS Scores, Match Categories, and Insights</p>
        <button class="btn-cta shadow-md">🚀 Get Started</button>
    </div>

    <!-- Features Section -->
    <div class="features">
        <div class="feature-card">
            <h3>⚡ Fast Screening</h3>
            <p>Classify resumes within seconds using Gemini AI.</p>
        </div>
        <div class="feature-card">
            <h3>📊 ATS Score</h3>
            <p>Get detailed ATS scoring to measure resume relevance.</p>
        </div>
        <div class="feature-card">
            <h3>🔍 Human Review</h3>
            <p>Auto-flag mid-range results for HR manual checks.</p>
        </div>
        <div class="feature-card">
            <h3>📥 Export Results</h3>
            <p>Download CSV reports of ATS matches and categories.</p>
        </div>
    </div>

    <!-- Footer -->
    <div class="footer">
        <p>© 2025 HR Screening Assistant | Built with using Streamlit, Bootstrap & Tailwind</p>
    </div>
""", unsafe_allow_html=True)


# -------------------- FILE EXTRACTION --------------------
def extract_text(file):
    """Extract text from TXT, PDF, DOCX, DOC"""
    file_type = file.name.split(".")[-1].lower()
    if file_type == "txt":
        return file.read().decode("utf-8", errors="ignore")
    elif file_type == "pdf":
        reader = PdfReader(file)
        text = ""
        for page in reader.pages:
            if page.extract_text():
                text += page.extract_text() + "\n"
        return text
    elif file_type in ["docx", "doc"]:
        doc = Document(file)
        return "\n".join([p.text for p in doc.paragraphs])
    else:
        return None

# -------------------- BIAS CONTROL --------------------
def clean_resume_text(text: str) -> str:
    """Remove PII and sensitive terms from resume text"""
    if not text:
        return ""
    # Emails
    text = re.sub(r'\b[\w\.-]+?@\w+?\.\w+?\b', '[EMAIL]', text)
    # Phone numbers
    text = re.sub(r'\+?\d[\d\s\-\(\)]{7,}\d', '[PHONE]', text)
    # Gender, DOB, etc.
    text = re.sub(r'\b(male|female|gender|dob|birth)\b', '[REDACTED]', text, flags=re.I)
    return text

# -------------------- CLASSIFICATION --------------------
def classify_resume(jd_text, resume_text):
    prompt = f"""
    You are an HR assistant and ATS system. Compare the following resume to the given job description. 
    Perform two tasks:

    1. Give an ATS score between 0 and 100, reflecting how well the resume matches the job description.
    2. Classify the resume into one of four categories: High Match, Moderate Match, Low Match, or Not Relevant. 
    3. Briefly explain the reasoning.

    Job Description: {jd_text}

    Resume: {resume_text}

    Output format:
    ATS Score: [0–100]
    Category: [High/Moderate/Low/Not Relevant]
    Reason: [Short explanation]
    """
    model = genai.GenerativeModel("gemini-1.5-flash")
    response = model.generate_content(prompt)
    return response.text

# -------------------- LOGGING --------------------
def log_result(filename, ats_score, category, reason, jd_text, human_review_required):
    log_entry = {
        "filename": filename,
        "ats_score": ats_score,
        "category": category,
        "reason": reason,
        "human_review_required": human_review_required,
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "job_description": jd_text[:150] + "..."
    }
    df_new = pd.DataFrame([log_entry])

    if os.path.exists(LOG_PATH):
        df_old = pd.read_csv(LOG_PATH)
        df_all = pd.concat([df_old, df_new], ignore_index=True)
    else:
        df_all = df_new

    df_all.to_csv(LOG_PATH, index=False)

# -------------------- STREAMLIT UI --------------------
st.set_page_config(page_title="HR Resume Screening Assistant", page_icon="📄", layout="centered")
st.title("HR Resume Screening Assistant")
st.caption("AI-powered classification of resumes against your uploaded job description")

# --- Step 1: Upload Job Description ---
st.header("Upload Job Description")
jd_file = st.file_uploader(
    "Upload Job Description (TXT, PDF, DOCX, DOC)",
    type=["txt", "pdf", "docx", "doc"],
    key="jd_uploader"
)

jd_text = None
if jd_file:
    jd_text = extract_text(jd_file)
    if jd_text:
        with st.expander("Preview Job Description"):
            st.text_area("Job Description Content", jd_text[:2000], height=200)

# --- Step 2: Upload Multiple Resumes ---
if jd_text:
    st.header("Upload Resume(s)")
    resume_files = st.file_uploader(
        "Upload one or more Resumes (TXT, PDF, DOCX, DOC)",
        type=["txt", "pdf", "docx", "doc"],
        accept_multiple_files=True,
        key="resume_uploader"
    )

    if resume_files and st.button("Classify All Resumes"):
        all_results = []

        for resume_file in resume_files:
            resume_text = extract_text(resume_file)
            resume_text = clean_resume_text(resume_text or "")

            if resume_text.strip() == "":
                st.error(f"⚠ Could not extract text from {resume_file.name}. Skipping.")
                continue

            with st.spinner(f"Analyzing {resume_file.name}..."):
                result = classify_resume(jd_text, resume_text)

            # Parse response
            lines = result.split("\n")
            ats_score, category, reason = "", "", ""
            for line in lines:
                if line.strip().lower().startswith("ats score:"):
                    ats_score = line.split(":", 1)[1].strip()
                if line.strip().lower().startswith("category:"):
                    category = line.split(":", 1)[1].strip()
                if line.strip().lower().startswith("reason:"):
                    reason = line.split(":", 1)[1].strip()

            # -------- Safety fallback --------
            category = category or "Unknown"
            reason = reason or "Model returned incomplete output"
            try:
                _ = int(ats_score)
            except:
                ats_score = ""

            # Human review flag
            human_review_required = False
            try:
                score_val = int(ats_score)
                if (40 <= score_val <= 60) or category.lower() == "unknown":
                    st.warning("⚠ Human review required.")
                    human_review_required = True
            except:
                if category.lower() == "unknown":
                    st.warning("⚠ Human review required.")
                    human_review_required = True

            # Styled result per resume
            st.success(f"Classification Complete for **{resume_file.name}**")
            st.subheader("Result")
            if ats_score:
                st.markdown(f"**ATS Score:** {ats_score}/100")
                try:
                    st.progress(int(ats_score))
                except:
                    pass
            st.markdown(f"**Category:** {category}")
            st.markdown(f"**Reason:** {reason}")

            # Save log
            log_result(resume_file.name, ats_score, category, reason, jd_text, human_review_required)

            # Collect for download
            all_results.append({
                "filename": resume_file.name,
                "ats_score": ats_score,
                "category": category,
                "reason": reason,
                "human_review_required": human_review_required,
                "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            })

        # Convert to dataframe for download
        df_results = pd.DataFrame(all_results)
        csv = df_results.to_csv(index=False).encode("utf-8")
        st.download_button(
            label="Download All Results as CSV",
            data=csv,
            file_name="resume_screening_results.csv",
            mime="text/csv"
        )

        # Show log preview
        if st.checkbox("Show past results log"):
            df_log = pd.read_csv(LOG_PATH)
            st.dataframe(df_log.tail(10))

# --- Ethical Disclaimer ---
st.markdown("---")
st.markdown("⚠ **Disclaimer:** This tool is an AI assistant. Final screening decisions must be made by HR professionals.")


# import os
# import re
# import streamlit as st
# import google.generativeai as genai
# from dotenv import load_dotenv
# import pandas as pd
# from datetime import datetime
# from pypdf import PdfReader
# from docx import Document

# # -------------------- ENV SETUP --------------------
# load_dotenv()
# API_KEY = os.getenv("GEMINI_API_KEY")

# if not API_KEY:
#     st.error("❌ No GEMINI_API_KEY found. Please set it in your .env file.")
#     st.stop()

# genai.configure(api_key=API_KEY)

# LOG_PATH = "results/classified_log.csv"

# # -------------------- FILE EXTRACTION --------------------
# def extract_text(file):
#     """Extract text from TXT, PDF, DOCX, DOC"""
#     file_type = file.name.split(".")[-1].lower()

#     if file_type == "txt":
#         return file.read().decode("utf-8", errors="ignore")

#     elif file_type == "pdf":
#         reader = PdfReader(file)
#         text = ""
#         for page in reader.pages:
#             if page.extract_text():
#                 text += page.extract_text() + "\n"
#         return text

#     elif file_type in ["docx", "doc"]:
#         doc = Document(file)
#         return "\n".join([p.text for p in doc.paragraphs])

#     else:
#         return None

# # -------------------- CLASSIFICATION --------------------
# def classify_resume(jd_text, resume_text):
#     prompt = f"""
#     You are an HR assistant and ATS system. Compare the following resume to the given job description. 
#     Perform two tasks:

#     1. Give an ATS score between 0 and 100, reflecting how well the resume matches the job description.
#     2. Classify the resume into one of four categories: High Match, Moderate Match, Low Match, or Not Relevant. 
#     3. Briefly explain the reasoning.

#     Job Description: {jd_text}

#     Resume: {resume_text}

#     Output format:
#     ATS Score: [0–100]
#     Category: [High/Moderate/Low/Not Relevant]
#     Reason: [Short explanation]
#     """
#     model = genai.GenerativeModel("gemini-1.5-flash")
#     response = model.generate_content(prompt)
#     return response.text

# # -------------------- LOGGING --------------------
# def log_result(filename, ats_score, category, reason, jd_text, human_review_required):
#     log_entry = {
#         "filename": filename,
#         "ats_score": ats_score,
#         "category": category,
#         "reason": reason,
#         "human_review_required": human_review_required,
#         "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
#         "job_description": jd_text[:150] + "..."
#     }
#     df_new = pd.DataFrame([log_entry])

#     if os.path.exists(LOG_PATH):
#         df_old = pd.read_csv(LOG_PATH)
#         df_all = pd.concat([df_old, df_new], ignore_index=True)
#     else:
#         df_all = df_new

#     df_all.to_csv(LOG_PATH, index=False)

# # -------------------- STREAMLIT UI --------------------
# st.set_page_config(page_title="HR Resume Screening Assistant", page_icon="📄", layout="centered")
# st.title("📄 HR Resume Screening Assistant (Gemini)")
# st.caption("AI-powered classification of resumes against your uploaded job description")

# # --- Step 1: Upload Job Description ---
# st.header("Step 1: Upload Job Description")
# jd_file = st.file_uploader(
#     "📂 Upload Job Description (TXT, PDF, DOCX, DOC)",
#     type=["txt", "pdf", "docx", "doc"],
#     key="jd_uploader"
# )

# jd_text = None
# if jd_file:
#     jd_text = extract_text(jd_file)
#     if jd_text:
#         with st.expander("👀 Preview Job Description"):
#             st.text_area("Job Description Content", jd_text[:2000], height=200)

# # --- Step 2: Upload Multiple Resumes ---
# if jd_text:
#     st.header("Step 2: Upload Resume(s)")
#     resume_files = st.file_uploader(
#         "📂 Upload one or more Resumes (TXT, PDF, DOCX, DOC)",
#         type=["txt", "pdf", "docx", "doc"],
#         accept_multiple_files=True,
#         key="resume_uploader"
#     )

#     if resume_files and st.button("🔎 Classify All Resumes"):
#         all_results = []

#         for resume_file in resume_files:
#             resume_text = extract_text(resume_file)

#             if resume_text is None or resume_text.strip() == "":
#                 st.error(f"⚠ Could not extract text from {resume_file.name}. Skipping.")
#                 continue

#             with st.spinner(f"Analyzing {resume_file.name}..."):
#                 result = classify_resume(jd_text, resume_text)

#             # Parse response
#             lines = result.split("\n")
#             ats_score, category, reason = "", "", ""
#             for line in lines:
#                 if line.strip().lower().startswith("ats score:"):
#                     ats_score = line.split(":", 1)[1].strip()
#                 if line.strip().lower().startswith("category:"):
#                     category = line.split(":", 1)[1].strip()
#                 if line.strip().lower().startswith("reason:"):
#                     reason = line.split(":", 1)[1].strip()

#             # Human Review Flag
#             human_review_required = False
#             try:
#                 score_val = int(ats_score)
#                 if (40 <= score_val <= 60) or category.lower() == "unknown":
#                     st.warning("⚠ Human review required.")
#                     human_review_required = True
#             except:
#                 if category.lower() == "unknown":
#                     st.warning("⚠ Human review required.")
#                     human_review_required = True

#             # Styled result per resume
#             st.success(f"✅ Classification Complete for **{resume_file.name}**")
#             st.subheader("📊 Result")
#             if ats_score:
#                 st.markdown(f"**ATS Score:** {ats_score}/100")
#                 try:
#                     st.progress(int(ats_score))
#                 except:
#                     pass
#             st.markdown(f"**Category:** {category}")
#             st.markdown(f"**Reason:** {reason}")

#             # Save log
#             log_result(resume_file.name, ats_score, category, reason, jd_text, human_review_required)

#             # Collect for download
#             all_results.append({
#                 "filename": resume_file.name,
#                 "ats_score": ats_score,
#                 "category": category,
#                 "reason": reason,
#                 "human_review_required": human_review_required,
#                 "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
#             })

#         # Convert to dataframe for download
#         df_results = pd.DataFrame(all_results)
#         csv = df_results.to_csv(index=False).encode("utf-8")
#         st.download_button(
#             label="📥 Download All Results as CSV",
#             data=csv,
#             file_name="resume_screening_results.csv",
#             mime="text/csv"
#         )

#         # Show log preview
#         if st.checkbox("📑 Show past results log"):
#             df_log = pd.read_csv(LOG_PATH)
#             st.dataframe(df_log.tail(10))

# # --- Ethical Disclaimer ---
# st.markdown("---")
# st.markdown("⚠ **Disclaimer:** This tool is an AI assistant. Final screening decisions must be made by HR professionals.")






# import os
# import streamlit as st
# import google.generativeai as genai
# from dotenv import load_dotenv
# import pandas as pd
# from datetime import datetime
# from pypdf import PdfReader
# from docx import Document

# # -------------------- ENV SETUP --------------------
# load_dotenv()
# API_KEY = os.getenv("GEMINI_API_KEY")

# if not API_KEY:
#     st.error("❌ No GEMINI_API_KEY found. Please set it in your .env file.")
#     st.stop()

# genai.configure(api_key=API_KEY)

# LOG_PATH = "results/classified_log.csv"

# # -------------------- FILE EXTRACTION --------------------
# def extract_text(file):
#     """Extract text from TXT, PDF, DOCX, DOC"""
#     file_type = file.name.split(".")[-1].lower()

#     if file_type == "txt":
#         return file.read().decode("utf-8", errors="ignore")

#     elif file_type == "pdf":
#         reader = PdfReader(file)
#         text = ""
#         for page in reader.pages:
#             if page.extract_text():
#                 text += page.extract_text() + "\n"
#         return text

#     elif file_type in ["docx", "doc"]:
#         doc = Document(file)
#         return "\n".join([p.text for p in doc.paragraphs])

#     else:
#         return None

# # -------------------- CLASSIFICATION --------------------
# def classify_resume(jd_text, resume_text):
#     prompt = f"""
#     You are an HR assistant and ATS system. Compare the following resume to the given job description. 
#     Perform two tasks:

#     1. Give an ATS score between 0 and 100, reflecting how well the resume matches the job description.
#     2. Classify the resume into one of four categories: High Match, Moderate Match, Low Match, or Not Relevant. 
#     3. Briefly explain the reasoning.

#     Job Description: {jd_text}

#     Resume: {resume_text}

#     Output format:
#     ATS Score: [0–100]
#     Category: [High/Moderate/Low/Not Relevant]
#     Reason: [Short explanation]
#     """
#     model = genai.GenerativeModel("gemini-1.5-flash")
#     response = model.generate_content(prompt)
#     return response.text

# # -------------------- LOGGING --------------------
# def log_result(filename, ats_score, category, reason, jd_text):
#     log_entry = {
#         "filename": filename,
#         "ats_score": ats_score,
#         "category": category,
#         "reason": reason,
#         "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
#         "job_description": jd_text[:150] + "..."
#     }
#     df_new = pd.DataFrame([log_entry])

#     if os.path.exists(LOG_PATH):
#         df_old = pd.read_csv(LOG_PATH)
#         df_all = pd.concat([df_old, df_new], ignore_index=True)
#     else:
#         df_all = df_new

#     df_all.to_csv(LOG_PATH, index=False)

# # -------------------- STREAMLIT UI --------------------
# st.set_page_config(page_title="HR Resume Screening Assistant", page_icon="📄", layout="centered")
# st.title("📄 HR Resume Screening Assistant (Gemini)")
# st.caption("AI-powered classification of resumes against your uploaded job description")

# # --- Step 1: Upload Job Description ---
# st.header("Step 1: Upload Job Description")
# jd_file = st.file_uploader(
#     "📂 Upload Job Description (TXT, PDF, DOCX, DOC)",
#     type=["txt", "pdf", "docx", "doc"],
#     key="jd_uploader"
# )

# jd_text = None
# if jd_file:
#     jd_text = extract_text(jd_file)
#     if jd_text:
#         with st.expander("👀 Preview Job Description"):
#             st.text_area("Job Description Content", jd_text[:2000], height=200)

# # --- Step 2: Upload Multiple Resumes ---
# if jd_text:
#     st.header("Step 2: Upload Resume(s)")
#     resume_files = st.file_uploader(
#         "📂 Upload one or more Resumes (TXT, PDF, DOCX, DOC)",
#         type=["txt", "pdf", "docx", "doc"],
#         accept_multiple_files=True,
#         key="resume_uploader"
#     )

#     if resume_files and st.button("🔎 Classify All Resumes"):
#         all_results = []

#         for resume_file in resume_files:
#             resume_text = extract_text(resume_file)

#             if resume_text is None or resume_text.strip() == "":
#                 st.error(f"⚠ Could not extract text from {resume_file.name}. Skipping.")
#                 continue

#             with st.spinner(f"Analyzing {resume_file.name}..."):
#                 result = classify_resume(jd_text, resume_text)

#             # Parse response
#             lines = result.split("\n")
#             ats_score, category, reason = "", "", ""
#             for line in lines:
#                 if line.strip().lower().startswith("ats score:"):
#                     ats_score = line.split(":", 1)[1].strip()
#                 if line.strip().lower().startswith("category:"):
#                     category = line.split(":", 1)[1].strip()
#                 if line.strip().lower().startswith("reason:"):
#                     reason = line.split(":", 1)[1].strip()

#             # Styled result per resume
#             st.success(f"✅ Classification Complete for **{resume_file.name}**")
#             st.subheader("📊 Result")
#             if ats_score:
#                 st.markdown(f"**ATS Score:** {ats_score}/100")
#                 try:
#                     st.progress(int(ats_score))
#                 except:
#                     pass

#             st.markdown(f"**Category:** {category}")
#             st.markdown(f"**Reason:** {reason}")

#             # ⚠ Human Review Flag
#             try:
#                 score_val = int(ats_score)
#                 if (40 <= score_val <= 60) or category.lower() == "unknown":
#                     st.warning("⚠ Human review required.")
#             except:
#                 if category.lower() == "unknown":
#                     st.warning("⚠ Human review required.")

#             # Save log
#             log_result(resume_file.name, ats_score, category, reason, jd_text)

#             # Collect for download
#             all_results.append({
#                 "filename": resume_file.name,
#                 "ats_score": ats_score,
#                 "category": category,
#                 "reason": reason,
#                 "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
#             })

#         # Convert to dataframe for download
#         df_results = pd.DataFrame(all_results)
#         csv = df_results.to_csv(index=False).encode("utf-8")
#         st.download_button(
#             label="📥 Download All Results as CSV",
#             data=csv,
#             file_name="resume_screening_results.csv",
#             mime="text/csv"
#         )

#         # Show log preview
#         if st.checkbox("📑 Show past results log"):
#             df_log = pd.read_csv(LOG_PATH)
#             st.dataframe(df_log.tail(10))

# # --- Ethical Disclaimer ---
# st.markdown("---")
# st.markdown("⚠ **Disclaimer:** This tool is an AI assistant. Final screening decisions must be made by HR professionals.")





# import os
# import re
# import streamlit as st
# import google.generativeai as genai
# from dotenv import load_dotenv
# import pandas as pd
# from datetime import datetime
# from pypdf import PdfReader
# from docx import Document

# # -------------------- ENV SETUP --------------------
# load_dotenv()
# API_KEY = os.getenv("GEMINI_API_KEY")

# if not API_KEY:
#     st.error("❌ No GEMINI_API_KEY found. Please set it in your .env file.")
#     st.stop()

# genai.configure(api_key=API_KEY)

# LOG_PATH = "results/classified_log.csv"

# # -------------------- FILE EXTRACTION --------------------
# def extract_text(file):
#     """Extract text from TXT, PDF, DOCX, DOC"""
#     file_type = file.name.split(".")[-1].lower()

#     try:
#         if file_type == "txt":
#             return file.read().decode("utf-8", errors="ignore")

#         elif file_type == "pdf":
#             reader = PdfReader(file)
#             text = ""
#             for page in reader.pages:
#                 if page.extract_text():
#                     text += page.extract_text() + "\n"
#             return text

#         elif file_type in ["docx", "doc"]:
#             doc = Document(file)
#             return "\n".join([p.text for p in doc.paragraphs])

#     except Exception as e:
#         return f"⚠ Error extracting text: {str(e)}"

#     return None

# # -------------------- CLEANING (Bias Control) --------------------
# def clean_resume_text(text):
#     """Remove personal identifiers before sending to Gemini"""
#     text = re.sub(r'\b[\w.-]+?@\w+?\.\w+?\b', '[EMAIL]', text)   # emails
#     text = re.sub(r'\b\d{10}\b', '[PHONE]', text)                 # phone numbers
#     text = re.sub(r'\b(?:male|female|gender|dob|birth)\b', '[REDACTED]', text, flags=re.I)  # gender/DOB
#     return text

# # -------------------- CLASSIFICATION --------------------
# def classify_resume(jd_text, resume_text):
#     prompt = f"""
#     You are an HR assistant and ATS system. Compare the following resume to the given job description. 
#     Perform two tasks:

#     1. Give an ATS score between 0 and 100, reflecting how well the resume matches the job description.
#     2. Classify the resume into one of four categories: High Match, Moderate Match, Low Match, or Not Relevant. 
#     3. Briefly explain the reasoning.

#     Job Description: {jd_text}

#     Resume: {resume_text}

#     Output format:
#     ATS Score: [0–100]
#     Category: [High/Moderate/Low/Not Relevant]
#     Reason: [Short explanation]
#     """
#     model = genai.GenerativeModel("gemini-1.5-flash")
#     response = model.generate_content(prompt)
#     return response.text

# # -------------------- LOGGING --------------------
# def log_result(filename, ats_score, category, reason, jd_text):
#     log_entry = {
#         "filename": filename,
#         "ats_score": ats_score,
#         "category": category,
#         "reason": reason,
#         "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
#         "job_description": jd_text[:150] + "...",
#         "log_status": "Pending Human Review"
#     }
#     df_new = pd.DataFrame([log_entry])

#     if os.path.exists(LOG_PATH):
#         df_old = pd.read_csv(LOG_PATH)
#         df_all = pd.concat([df_old, df_new], ignore_index=True)
#     else:
#         df_all = df_new

#     df_all.to_csv(LOG_PATH, index=False)

# # -------------------- STREAMLIT UI --------------------
# st.set_page_config(page_title="HR Resume Screening Assistant", page_icon="📄", layout="centered")
# st.title("📄 HR Resume Screening Assistant (Gemini)")
# st.caption("AI-powered classification of resumes against your uploaded job description with Responsible AI checks")

# # --- Step 1: Upload Job Description ---
# st.header("Step 1: Upload Job Description")
# jd_file = st.file_uploader(
#     "📂 Upload Job Description (TXT, PDF, DOCX, DOC)",
#     type=["txt", "pdf", "docx", "doc"],
#     key="jd_uploader"
# )

# jd_text = None
# if jd_file:
#     jd_text = extract_text(jd_file)
#     if jd_text:
#         with st.expander("👀 Preview Job Description"):
#             st.text_area("Job Description Content", jd_text[:2000], height=200)

# # --- Step 2: Upload Multiple Resumes ---
# if jd_text:
#     st.header("Step 2: Upload Resume(s)")
#     resume_files = st.file_uploader(
#         "📂 Upload one or more Resumes (TXT, PDF, DOCX, DOC)",
#         type=["txt", "pdf", "docx", "doc"],
#         accept_multiple_files=True,
#         key="resume_uploader"
#     )

#     if resume_files and st.button("🔎 Classify All Resumes"):
#         all_results = []

#         for resume_file in resume_files:
#             resume_text = extract_text(resume_file)
#             resume_text = clean_resume_text(resume_text or "")

#             if not resume_text.strip():
#                 st.error(f"⚠ Could not extract text from {resume_file.name}. Skipping.")
#                 continue

#             with st.spinner(f"Analyzing {resume_file.name}..."):
#                 result = classify_resume(jd_text, resume_text)

#             # Parse response
#             lines = result.split("\n")
#             ats_score, category, reason = "", "", ""
#             for line in lines:
#                 if line.strip().lower().startswith("ats score:"):
#                     ats_score = line.split(":", 1)[1].strip()
#                 if line.strip().lower().startswith("category:"):
#                     category = line.split(":", 1)[1].strip()
#                 if line.strip().lower().startswith("reason:"):
#                     reason = line.split(":", 1)[1].strip()

#             # Safety fallback
#             if not category:
#                 category = "Unknown"
#             if not reason:
#                 reason = "Model returned incomplete output"

#             # Styled result per resume
#             st.success(f"✅ Classification Complete for **{resume_file.name}**")
#             st.subheader("📊 Result")
#             if ats_score:
#                 st.markdown(f"**ATS Score:** {ats_score}/100")
#                 try:
#                     st.progress(int(ats_score))
#                 except:
#                     pass
#             st.markdown(f"**Category:** {category}")
#             st.markdown(f"**Reason:** {reason}")

#             # Fairness check (flag borderline cases)
#             try:
#                 if ats_score and category.lower() in ["low match", "moderate match"]:
#                     if 65 <= int(ats_score) <= 75:
#                         st.warning("⚠ This resume may need human review due to borderline ATS score.")
#             except:
#                 pass

#             # Transparency: Show raw Gemini output
#             with st.expander("🔍 Raw Gemini Output"):
#                 st.text(result)

#             # Save log
#             log_result(resume_file.name, ats_score, category, reason, jd_text)

#             # Collect for download
#             all_results.append({
#                 "filename": resume_file.name,
#                 "ats_score": ats_score,
#                 "category": category,
#                 "reason": reason,
#                 "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
#                 "log_status": "Pending Human Review"
#             })

#         # Convert to dataframe for download
#         df_results = pd.DataFrame(all_results)
#         csv = df_results.to_csv(index=False).encode("utf-8")
#         st.download_button(
#             label="📥 Download All Results as CSV",
#             data=csv,
#             file_name="resume_screening_results.csv",
#             mime="text/csv"
#         )

#         # Show log preview
#         if st.checkbox("📑 Show past results log"):
#             df_log = pd.read_csv(LOG_PATH)
#             st.dataframe(df_log.tail(10))
# else:
#     st.info("⬆ Please upload a Job Description to continue.")





# import os
# import streamlit as st
# import google.generativeai as genai
# from dotenv import load_dotenv
# import pandas as pd
# from datetime import datetime
# from pypdf import PdfReader
# from docx import Document

# # -------------------- ENV SETUP --------------------
# load_dotenv()
# API_KEY = os.getenv("GEMINI_API_KEY")

# if not API_KEY:
#     st.error("❌ No GEMINI_API_KEY found. Please set it in your .env file.")
#     st.stop()

# genai.configure(api_key=API_KEY)

# LOG_PATH = "results/classified_log.csv"

# # -------------------- FILE EXTRACTION --------------------
# def extract_text(file):
#     """Extract text from TXT, PDF, DOCX, DOC"""
#     file_type = file.name.split(".")[-1].lower()

#     if file_type == "txt":
#         return file.read().decode("utf-8", errors="ignore")

#     elif file_type == "pdf":
#         reader = PdfReader(file)
#         text = ""
#         for page in reader.pages:
#             if page.extract_text():
#                 text += page.extract_text() + "\n"
#         return text

#     elif file_type in ["docx", "doc"]:
#         doc = Document(file)
#         return "\n".join([p.text for p in doc.paragraphs])

#     else:
#         return None

# # -------------------- CLASSIFICATION --------------------
# def classify_resume(jd_text, resume_text):
#     prompt = f"""
#     You are an HR assistant and ATS system. Compare the following resume to the given job description. 
#     Perform two tasks:

#     1. Give an ATS score between 0 and 100, reflecting how well the resume matches the job description.
#     2. Classify the resume into one of four categories: High Match, Moderate Match, Low Match, or Not Relevant. 
#     3. Briefly explain the reasoning.

#     Job Description: {jd_text}

#     Resume: {resume_text}

#     Output format:
#     ATS Score: [0–100]
#     Category: [High/Moderate/Low/Not Relevant]
#     Reason: [Short explanation]
#     """
#     model = genai.GenerativeModel("gemini-1.5-flash")
#     response = model.generate_content(prompt)
#     return response.text

# # -------------------- LOGGING --------------------
# def log_result(filename, ats_score, category, reason, jd_text):
#     log_entry = {
#         "filename": filename,
#         "ats_score": ats_score,
#         "category": category,
#         "reason": reason,
#         "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
#         "job_description": jd_text[:150] + "..."
#     }
#     df_new = pd.DataFrame([log_entry])

#     if os.path.exists(LOG_PATH):
#         df_old = pd.read_csv(LOG_PATH)
#         df_all = pd.concat([df_old, df_new], ignore_index=True)
#     else:
#         df_all = df_new

#     df_all.to_csv(LOG_PATH, index=False)

# # -------------------- STREAMLIT UI --------------------
# st.set_page_config(page_title="HR Resume Screening Assistant", page_icon="📄", layout="centered")
# st.title("📄 HR Resume Screening Assistant (Gemini)")
# st.caption("AI-powered classification of resumes against your uploaded job description")

# # --- Step 1: Upload Job Description ---
# st.header("Step 1: Upload Job Description")
# jd_file = st.file_uploader(
#     "📂 Upload Job Description (TXT, PDF, DOCX, DOC)",
#     type=["txt", "pdf", "docx", "doc"],
#     key="jd_uploader"
# )

# jd_text = None
# if jd_file:
#     jd_text = extract_text(jd_file)
#     if jd_text:
#         with st.expander("👀 Preview Job Description"):
#             st.text_area("Job Description Content", jd_text[:2000], height=200)

# # --- Step 2: Upload Multiple Resumes ---
# if jd_text:
#     st.header("Step 2: Upload Resume(s)")
#     resume_files = st.file_uploader(
#         "📂 Upload one or more Resumes (TXT, PDF, DOCX, DOC)",
#         type=["txt", "pdf", "docx", "doc"],
#         accept_multiple_files=True,
#         key="resume_uploader"
#     )

#     if resume_files and st.button("🔎 Classify All Resumes"):
#         all_results = []

#         for resume_file in resume_files:
#             resume_text = extract_text(resume_file)

#             if resume_text is None or resume_text.strip() == "":
#                 st.error(f"⚠ Could not extract text from {resume_file.name}. Skipping.")
#                 continue

#             with st.spinner(f"Analyzing {resume_file.name}..."):
#                 result = classify_resume(jd_text, resume_text)

#             # Parse response
#             lines = result.split("\n")
#             ats_score, category, reason = "", "", ""
#             for line in lines:
#                 if line.strip().lower().startswith("ats score:"):
#                     ats_score = line.split(":", 1)[1].strip()
#                 if line.strip().lower().startswith("category:"):
#                     category = line.split(":", 1)[1].strip()
#                 if line.strip().lower().startswith("reason:"):
#                     reason = line.split(":", 1)[1].strip()

#             # Styled result per resume
#             st.success(f"✅ Classification Complete for **{resume_file.name}**")
#             st.subheader("📊 Result")
#             if ats_score:
#                 st.markdown(f"**ATS Score:** {ats_score}/100")
#                 try:
#                     st.progress(int(ats_score))
#                 except:
#                     pass
#             st.markdown(f"**Category:** {category}")
#             st.markdown(f"**Reason:** {reason}")

#             # Save log
#             log_result(resume_file.name, ats_score, category, reason, jd_text)

#             # Collect for download
#             all_results.append({
#                 "filename": resume_file.name,
#                 "ats_score": ats_score,
#                 "category": category,
#                 "reason": reason,
#                 "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
#             })

#         # Convert to dataframe for download
#         df_results = pd.DataFrame(all_results)
#         csv = df_results.to_csv(index=False).encode("utf-8")
#         st.download_button(
#             label="📥 Download All Results as CSV",
#             data=csv,
#             file_name="resume_screening_results.csv",
#             mime="text/csv"
#         )

#         # Show log preview
#         if st.checkbox("📑 Show past results log"):
#             df_log = pd.read_csv(LOG_PATH)
#             st.dataframe(df_log.tail(10))
# else:
#     st.info("⬆ Please upload a Job Description to continue.")

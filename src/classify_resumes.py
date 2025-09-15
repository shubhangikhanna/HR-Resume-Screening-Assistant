# import os
# import re
# import json
# import pandas as pd
# from pathlib import Path
# from dotenv import load_dotenv

# # Use the official Google Generative AI SDK
# import google.generativeai as genai

# from prompts import get_resume_prompt_json

# # ---- Config ----
# RESUME_PATH = Path("data/cleaned_resumes.csv")
# JD_PATH      = Path("data/job_description.txt")
# OUTPUT_DIR   = Path("results")
# OUTPUT_PATH  = OUTPUT_DIR / "classified_output.csv"
# BATCH_SIZE   = 25   # keep small for testing; increase later

# def extract_json(text: str) -> dict:
#     """
#     Extract the first JSON object from model text and parse it safely.
#     """
#     try:
#         # Try direct parse first
#         return json.loads(text)
#     except Exception:
#         pass
#     # Fallback: grab {...} block
#     m = re.search(r"\{.*\}", text, flags=re.S)
#     if not m:
#         return {"category": "Unknown", "reason": "Could not parse model output."}
#     try:
#         return json.loads(m.group(0))
#     except Exception:
#         return {"category": "Unknown", "reason": "Invalid JSON from model."}

# def main():
#     load_dotenv()
#     api_key = os.getenv("GEMINI_API_KEY")
#     if not api_key:
#         print("No GEMINI_API_KEY found in .env")
#         return

#     # Ensure paths
#     if not RESUME_PATH.exists():
#         print(f"Missing file: {RESUME_PATH}")
#         return
#     if not JD_PATH.exists():
#         print(f"Missing file: {JD_PATH}")
#         return
#     OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

#     # Init model
#     genai.configure(api_key=api_key)
#     model = genai.GenerativeModel("gemini-1.5-flash")

#     # Load data
#     df = pd.read_csv(RESUME_PATH)
#     if "Cleaned_Resume" not in df.columns:
#         print("Column 'Cleaned_Resume' not found in data/cleaned_resumes.csv")
#         print("Run:  python src\\preprocessing.py")
#         return

#     with open(JD_PATH, "r", encoding="utf-8") as f:
#         job_description = f.read()

#     print(f"Loaded {len(df)} resumes. Processing up to {min(BATCH_SIZE, len(df))}...")

#     rows = []
#     for i, row in df.head(BATCH_SIZE).iterrows():
#         resume_text = str(row["Cleaned_Resume"])[:8000]  # keep prompt size reasonable
#         prompt = get_resume_prompt_json(job_description, resume_text)

#         try:
#             resp = model.generate_content(prompt)
#             raw_text = resp.text or ""
#         except Exception as e:
#             raw_text = f'{{"category":"Unknown","reason":"API error: {str(e)}"}}'

#         parsed = extract_json(raw_text)
#         rows.append({
#             "resume_id": i,
#             "orig_category": row.get("Category", ""),
#             "gemini_category": parsed.get("category", "Unknown"),
#             "reason": parsed.get("reason", ""),
#             "resume_snippet": resume_text[:200]
#         })

#         # Progress print
#         print(f"[{len(rows)}] -> {rows[-1]['gemini_category']} | {rows[-1]['reason']}")

#     out_df = pd.DataFrame(rows)
#     out_df.to_csv(OUTPUT_PATH, index=False, encoding="utf-8")
#     print(f"\nSaved: {OUTPUT_PATH.resolve()}")
#     print(out_df.head(3).to_string(index=False))

# if __name__ == "__main__":
#     main()

import os
import re
import json
import pandas as pd
from pathlib import Path
from dotenv import load_dotenv

# Use the official Google Generative AI SDK
import google.generativeai as genai

from prompts import get_resume_prompt_json

# ---- Config ----
RESUME_PATH = Path("data/cleaned_resumes.csv")
JD_PATH = Path("data/job_description.txt")
OUTPUT_DIR = Path("results")
OUTPUT_PATH = OUTPUT_DIR / "classified_output.csv"
BATCH_SIZE = 25   # keep small for testing; increase later


# -------------------- HELPERS --------------------
def extract_json(text: str) -> dict:
    """
    Extract the first JSON object from model text and parse it safely.
    Expected format: { "category": "...", "reason": "...", "ats_score": "85" }
    """
    try:
        return json.loads(text)
    except Exception:
        pass

    # Fallback: grab {...} block
    m = re.search(r"\{.*\}", text, flags=re.S)
    if not m:
        return {"category": "Unknown", "reason": "Could not parse model output.", "ats_score": "0"}
    try:
        return json.loads(m.group(0))
    except Exception:
        return {"category": "Unknown", "reason": "Invalid JSON from model.", "ats_score": "0"}


def redact_pii(text: str) -> str:
    """
    Simple PII scrubber for fairness:
    Removes phone numbers, emails, ages, titles like Mr/Ms/Dr.
    """
    text = re.sub(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", "[REDACTED_EMAIL]", text)
    text = re.sub(r"\+?\d[\d\-\(\) ]{7,}\d", "[REDACTED_PHONE]", text)
    text = re.sub(r"\b\d{2}\b", "[REDACTED_NUMBER]", text)  # ages like 22, 35
    text = re.sub(r"\b(Mr\.|Mrs\.|Ms\.|Dr\.)\b", "[REDACTED_TITLE]", text, flags=re.I)
    return text


# -------------------- MAIN --------------------
def main():
    load_dotenv()
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        print("❌ No GEMINI_API_KEY found in .env")
        return

    # Ensure paths
    if not RESUME_PATH.exists():
        print(f"❌ Missing file: {RESUME_PATH}")
        return
    if not JD_PATH.exists():
        print(f"❌ Missing file: {JD_PATH}")
        return
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    # Init model
    genai.configure(api_key=api_key)
    model = genai.GenerativeModel("gemini-1.5-flash")

    # Load data
    df = pd.read_csv(RESUME_PATH)
    if "Cleaned_Resume" not in df.columns:
        print("❌ Column 'Cleaned_Resume' not found in data/cleaned_resumes.csv")
        print("👉 Run:  python src\\preprocessing.py")
        return

    with open(JD_PATH, "r", encoding="utf-8") as f:
        job_description = f.read()

    print(f"✅ Loaded {len(df)} resumes. Processing up to {min(BATCH_SIZE, len(df))}...\n")

    rows = []
    for i, row in df.head(BATCH_SIZE).iterrows():
        resume_text = str(row["Cleaned_Resume"])[:8000]  # truncate to avoid exceeding limits
        resume_text = redact_pii(resume_text)  # fairness layer

        prompt = get_resume_prompt_json(job_description, resume_text)

        try:
            resp = model.generate_content(prompt)
            raw_text = resp.text or ""
        except Exception as e:
            raw_text = f'{{"category":"Unknown","reason":"API error: {str(e)}","ats_score":"0"}}'

        parsed = extract_json(raw_text)
        rows.append({
            "resume_id": i,
            "orig_category": row.get("Category", ""),
            "gemini_category": parsed.get("category", "Unknown"),
            "ats_score": parsed.get("ats_score", "0"),
            "reason": parsed.get("reason", ""),
            "resume_snippet": resume_text[:200]
        })

        # Progress print
        print(f"[{len(rows)}] -> {rows[-1]['gemini_category']} "
              f"(ATS: {rows[-1]['ats_score']}) | {rows[-1]['reason']}")

    out_df = pd.DataFrame(rows)
    out_df.to_csv(OUTPUT_PATH, index=False, encoding="utf-8")

    print(f"\n💾 Saved results: {OUTPUT_PATH.resolve()}")
    print(out_df.head(5).to_string(index=False))


if __name__ == "__main__":
    main()

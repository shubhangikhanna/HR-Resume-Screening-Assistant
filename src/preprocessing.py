import pandas as pd
import re
import random

# File paths
RAW_DATA_PATH = "data/UpdatedResumeDataSet.csv"
OUTPUT_PATH = "data/cleaned_resumes.csv"

def clean_text(text):
    """Basic cleaning of resume text."""
    text = re.sub(r'\n+', ' ', text)         # remove newlines
    text = re.sub(r'[^a-zA-Z0-9\s]', '', text)  # remove special chars
    text = re.sub(r'\s+', ' ', text)         # normalize spaces
    return text.strip().lower()

def main():
    # Load dataset
    df = pd.read_csv(RAW_DATA_PATH)

    print("Original dataset shape:", df.shape)
    print("Columns:", df.columns)

    # Clean resumes
    df['Cleaned_Resume'] = df['Resume'].apply(clean_text)

    # Sample ~40 resumes for PoC
    sampled_df = df.sample(40, random_state=42).reset_index(drop=True)

    # Save subset
    sampled_df.to_csv(OUTPUT_PATH, index=False)

    print(f"Saved cleaned and sampled resumes to {OUTPUT_PATH}")

if __name__ == "__main__":
    main()

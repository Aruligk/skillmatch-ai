
import pandas as pd
import re
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

df = pd.read_csv(BASE_DIR / "dataset/resume_dataset.csv")

print("Original Dataset:")
print(df.head())

# Remove duplicate records
df = df.drop_duplicates()

# Handle missing values
df = df.dropna(subset=["job_role", "skills"])

# Clean text
def clean_text(text):
    text = str(text).lower()
    text = re.sub(r"[^a-z0-9+#.\-\s]", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text

df["cleaned_skills"] = df["skills"].apply(clean_text)

# Combine relevant features
df["combined_features"] = (
    df["job_role"].apply(clean_text) + " " +
    df["cleaned_skills"]
)

# Save processed dataset
df.to_csv(
    BASE_DIR / "dataset/processed_dataset.csv",
    index=False
)

print("\nProcessed Dataset:")
print(df.head())

print("\nTotal Records:", len(df))
print("Data preprocessing completed successfully!")

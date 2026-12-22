
from resume_parser import extract_text
from matcher import analyze_resume

resume = extract_text("uploads/resume.pdf")

job_description = """
We are looking for a Python Developer with
knowledge of Python, Flask, SQL, HTML, CSS,
JavaScript, Git, Docker and AWS.

The candidate should have good Communication,
Teamwork and Problem Solving skills.
"""

result = analyze_resume(resume, job_description)

print("\n===== SKILLMATCH AI =====\n")

print("TF-IDF Score:", result["tfidf_score"], "%")
print("BM25 Score:", result["bm25_score"], "%")
print("Semantic Score:", result["semantic_score"], "%")
print("Skill Coverage:", result["skill_coverage"], "%")

print("\nFinal Match Score:", result["final_score"], "%")

print("\nMatched Skills:")
print(", ".join(result["matched_skills"]))

print("\nMissing Skills:")
print(", ".join(result["missing_skills"]))

print("\nAdditional Skills:")
print(", ".join(result["additional_skills"]))

print("\nAnalysis completed successfully!")

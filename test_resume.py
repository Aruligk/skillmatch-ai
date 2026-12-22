
from resume_parser import extract_text
from skill_extractor import extract_skills

file_path = input("Enter resume file path: ").strip('"')

try:
    text = extract_text(file_path)

    print("\n===== RESUME CONTENT =====\n")
    print(text)

    skills = extract_skills(text)

    print("\n===== DETECTED SKILLS =====\n")

    for category, items in skills.items():
        print(f"{category}:")
        print(", ".join(items))
        print()

    total = sum(len(items) for items in skills.values())

    print("Total Skills Detected:", total)
    print("Resume analysis completed successfully!")

except Exception as error:
    print("Error:", error)

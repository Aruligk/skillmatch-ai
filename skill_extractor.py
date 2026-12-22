
import re

SKILLS = {
    "Programming": [
        "Python", "Java", "C", "C++", "C#",
        "JavaScript", "TypeScript", "PHP",
        "Ruby", "Kotlin", "Dart", "Go"
    ],

    "Web Development": [
        "HTML", "CSS", "React", "Angular",
        "Vue", "Node.js", "Flask", "Django",
        "Spring Boot", "REST API", "Bootstrap"
    ],

    "AI and Data Science": [
        "Machine Learning", "Deep Learning",
        "Artificial Intelligence", "NLP",
        "TensorFlow", "PyTorch", "Scikit-learn",
        "Pandas", "NumPy", "Computer Vision",
        "Data Analysis", "Generative AI"
    ],

    "Database": [
        "SQL", "MySQL", "PostgreSQL",
        "MongoDB", "SQLite", "Firebase",
        "Oracle", "Redis"
    ],

    "Cloud and DevOps": [
        "AWS", "Azure", "Google Cloud",
        "Docker", "Kubernetes", "Jenkins",
        "Git", "GitHub", "Linux", "Terraform"
    ],

    "Data Visualization": [
        "Excel", "Power BI", "Tableau",
        "Matplotlib", "Seaborn"
    ],

    "Testing and Security": [
        "Selenium", "Manual Testing",
        "Automation Testing", "Cybersecurity",
        "Networking", "Ethical Hacking"
    ],

    "Design": [
        "Figma", "Adobe XD", "Photoshop",
        "UI Design", "UX Design",
        "Wireframing", "Prototyping"
    ],

    "Soft Skills": [
        "Communication", "Teamwork",
        "Leadership", "Problem Solving",
        "Time Management", "Adaptability",
        "Critical Thinking", "Creativity"
    ]
}


def extract_skills(text):
    text = text.lower()
    text = re.sub(r"[-_]", " ", text)

    detected_skills = {}

    for category, skills in SKILLS.items():
        found = []

        for skill in skills:
            normalized = skill.lower().replace("-", " ")
            pattern = (
                r"(?<![\w+#])"
                + re.escape(normalized)
                + r"(?![\w+#])"
            )

            if re.search(pattern, text):
                found.append(skill)

        if found:
            detected_skills[category] = found

    return detected_skills


def get_all_skills(text):
    categories = extract_skills(text)

    return sorted({
        skill
        for skills in categories.values()
        for skill in skills
    })

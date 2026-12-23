"""Live job discovery and local, explainable skill ranking."""
import json
import os
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, urlopen

from skill_extractor import get_all_skills

ROLES = {
    "Machine Learning Engineer": {"Machine Learning", "Deep Learning", "TensorFlow", "PyTorch", "NLP", "Computer Vision", "Scikit-learn", "Artificial Intelligence", "Generative AI"},
    "Data Analyst": {"Data Analysis", "Power BI", "Tableau", "Pandas", "Excel", "SQL", "NumPy", "Matplotlib"},
    "Web Developer": {"HTML", "CSS", "JavaScript", "TypeScript", "React", "Angular", "Vue", "Node.js", "Flask", "Django", "PHP", "Bootstrap"},
    "Software Developer": {"Python", "Java", "C++", "C#", "C", "Go", "Ruby", "Kotlin", "Dart", "Spring Boot", "REST API"},
    "DevOps Engineer": {"AWS", "Azure", "Google Cloud", "Docker", "Kubernetes", "Jenkins", "Terraform", "Linux"},
    "QA Engineer": {"Selenium", "Manual Testing", "Automation Testing"},
    "Cybersecurity Analyst": {"Cybersecurity", "Networking", "Ethical Hacking"},
    "UI UX Designer": {"Figma", "Adobe XD", "Photoshop", "UI Design", "UX Design", "Wireframing", "Prototyping"},
    "Database Developer": {"SQL", "MySQL", "PostgreSQL", "MongoDB", "SQLite", "Firebase", "Oracle", "Redis"},
}
EMPLOYMENT_TYPES = {"", "FULLTIME", "PARTTIME", "CONTRACTOR", "INTERN"}


class JobSearchError(Exception):
    pass


def infer_role(skills):
    skills = set(skills)
    role = max(ROLES, key=lambda role: len(skills & ROLES[role]))
    return role if skills & ROLES[role] else ""


def safe_url(value):
    if not isinstance(value, str):
        return ""
    try:
        parsed = urlsplit(value)
        return value if parsed.scheme in ("http", "https") and parsed.hostname and not parsed.username and not parsed.password else ""
    except ValueError:
        return ""


def rank_jobs(rows, skills):
    resume_skills = set(skills)
    jobs, seen = [], set()
    for row in rows:
        if not isinstance(row, dict):
            continue
        title = str(row.get("job_title") or "").strip()
        link = safe_url(row.get("job_apply_link")) or safe_url(row.get("job_google_link"))
        if not title or not link:
            continue
        key = str(row.get("job_id") or link)
        if key in seen:
            continue
        seen.add(key)
        description = str(row.get("job_description") or "")
        mentioned = set(get_all_skills(title + " " + description))
        matched = sorted(resume_skills & mentioned)
        missing = sorted(mentioned - resume_skills)
        score = round(100 * len(matched) / len(mentioned)) if mentioned else None
        location = row.get("job_location") or ", ".join(
            str(row[k]) for k in ("job_city", "job_state", "job_country") if row.get(k)
        )
        jobs.append({
            "title": title, "company": str(row.get("employer_name") or "Company not listed"),
            "publisher": str(row.get("job_publisher") or "Job listing"),
            "location": str(location or "Location not listed"),
            "employment": str(row.get("job_employment_type") or "Type not listed"),
            "remote": row.get("job_is_remote") is True,
            "posted": str(row.get("job_posted_at") or ""),
            "description": description[:380] + ("…" if len(description) > 380 else ""),
            "url": link, "matched": matched, "missing": missing, "score": score,
        })
    return sorted(jobs, key=lambda job: (job["score"] is not None, job["score"] or 0, len(job["matched"])), reverse=True)


def search_jobs(skills, role, location, employment="", remote=False):
    key = os.environ.get("JSEARCH_API_KEY", "").strip()
    if not key:
        raise JobSearchError("Live job search is not configured yet. The site administrator needs to add the JSearch API key.")
    role = role.strip() or infer_role(skills)
    if not role:
        raise JobSearchError("No suitable job role was detected. Enter a preferred job title and try again.")
    query = f"{role} jobs in {location}"
    params = {
        "query": query,
        "country": "in",
        "num_pages": 1,
        "date_posted": "month"
    }
    if employment:
        params["employment_types"] = employment
    if remote:
        params["work_from_home"] = "true"
    req = Request("https://jsearch.p.rapidapi.com/search-v2?" + urlencode(params),
                  headers={"X-RapidAPI-Key": key, "X-RapidAPI-Host": "jsearch.p.rapidapi.com", "Accept": "application/json"})
    try:
        with urlopen(req, timeout=45) as response:
            payload = json.load(response)
    except HTTPError as exc:
        if exc.code == 429:
            raise JobSearchError("The live search quota or rate limit has been reached. Please try again later.") from None
        if exc.code in (401, 403):
            raise JobSearchError("Live search authorization failed. Ask the administrator to check the API key and subscription.") from None
        raise JobSearchError("The job provider is temporarily unavailable. Please try again.") from None
    except (URLError, TimeoutError, ValueError, OSError):
        raise JobSearchError("Could not retrieve live jobs. Please try again.") from None
    if not isinstance(payload, dict) or payload.get("status", "OK") != "OK":
        raise JobSearchError("The job provider returned an error. Please try again.")
    data = payload.get("data")
    if isinstance(data, dict):
        data = data.get("jobs")
    if not isinstance(data, list):
        raise JobSearchError("The job provider returned an unexpected response. Please try again.")
    rows = []
    for item in data:
        if isinstance(item, dict) and isinstance(item.get("jobs"), list):
            rows.extend(item["jobs"])
        else:
            rows.append(item)
    return query, rank_jobs(rows, skills)

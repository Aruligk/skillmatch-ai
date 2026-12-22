
import re
import numpy as np

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from rank_bm25 import BM25Okapi
from sentence_transformers import SentenceTransformer
from skill_extractor import get_all_skills


model = SentenceTransformer("all-MiniLM-L6-v2")


def tokenize(text):
    return re.findall(r"\b\w+\b", text.lower())


# Algorithm 1: TF-IDF
def tfidf_match(resume, job_description):
    vectorizer = TfidfVectorizer()

    try:
        vectors = vectorizer.fit_transform(
            [resume, job_description]
        )

        score = cosine_similarity(
            vectors[0], vectors[1]
        )[0][0]

        return round(float(score) * 100, 2)

    except ValueError:
        return 0.0


# Algorithm 2: BM25
def bm25_match(resume, job_description):
    resume_tokens = tokenize(resume)
    job_tokens = tokenize(job_description)

    if not resume_tokens or not job_tokens:
        return 0.0

    corpus = [
        resume_tokens,
        job_tokens,
        ["placeholder"],
        ["unrelated"],
        ["reference"]
    ]

    bm25 = BM25Okapi(corpus)

    scores = bm25.get_scores(job_tokens)

    reference_score = float(scores[1])

    if reference_score <= 0:
        return 0.0

    score = float(scores[0]) / reference_score

    return round(np.clip(score, 0, 1) * 100, 2)


# Algorithm 3: Sentence-BERT
def semantic_match(resume, job_description):
    embeddings = model.encode(
        [resume, job_description]
    )

    score = cosine_similarity(
        [embeddings[0]],
        [embeddings[1]]
    )[0][0]

    return round(float(np.clip(score, 0, 1)) * 100, 2)


# Skill gap analysis
def skill_gap_analysis(resume, job_description):
    resume_skills = set(get_all_skills(resume))
    required_skills = set(get_all_skills(job_description))

    matched = resume_skills & required_skills
    missing = required_skills - resume_skills
    additional = resume_skills - required_skills

    coverage = (
        len(matched) / len(required_skills) * 100
        if required_skills else 0
    )

    return {
        "matched_skills": sorted(matched),
        "missing_skills": sorted(missing),
        "additional_skills": sorted(additional),
        "skill_coverage": round(coverage, 2)
    }


# Final matching engine
def analyze_resume(resume, job_description):

    if not resume.strip() or not job_description.strip():
        raise ValueError(
            "Resume and job description cannot be empty."
        )

    tfidf = tfidf_match(resume, job_description)
    bm25 = bm25_match(resume, job_description)
    semantic = semantic_match(resume, job_description)

    skills = skill_gap_analysis(
        resume, job_description
    )

    final_score = (
        tfidf * 0.20
        + bm25 * 0.15
        + semantic * 0.35
        + skills["skill_coverage"] * 0.30
    )

    return {
        "tfidf_score": tfidf,
        "bm25_score": bm25,
        "semantic_score": semantic,
        "final_score": round(float(final_score), 2),
        **skills
    }

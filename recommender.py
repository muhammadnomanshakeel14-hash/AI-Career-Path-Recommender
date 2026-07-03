"""
recommender.py
Core recommendation engine.

Two layers, by design:
1. A deterministic, explainable matching layer (TF-IDF + cosine similarity
   over skills/interests). This always works, needs no API key, and is
   the part that's actually "your ML" for a coursework/portfolio story.
2. An optional generative layer (OpenAI API) that turns the top match(es)
   into a personalized, natural-language roadmap. If no API key is set,
   the app still works end-to-end using a template-based explanation.
"""

import json
import os
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

DATA_PATH = Path(__file__).parent / "data" / "careers.json"


def load_careers():
    with open(DATA_PATH, "r") as f:
        return json.load(f)


def _career_document(career: dict) -> str:
    """Flatten a career's skills+interests into a text blob for vectorization."""
    return " ".join(career["skills"] + career["interests"])


def _user_document(skills: list[str], interests: str) -> str:
    return " ".join(skills) + " " + interests


def rank_careers(user_skills: list[str], user_interests: str, top_n: int = 3):
    """
    Returns the top_n careers ranked by cosine similarity between the
    user's skills/interests and each career's skill/interest profile.
    """
    careers = load_careers()
    corpus = [_career_document(c) for c in careers]
    user_doc = _user_document(user_skills, user_interests)

    vectorizer = TfidfVectorizer()
    tfidf_matrix = vectorizer.fit_transform(corpus + [user_doc])

    career_vectors = tfidf_matrix[:-1]
    user_vector = tfidf_matrix[-1]

    similarities = cosine_similarity(user_vector, career_vectors).flatten()

    ranked_indices = similarities.argsort()[::-1][:top_n]

    results = []
    for idx in ranked_indices:
        career = careers[idx]
        score = float(similarities[idx])
        matched_skills = sorted(set(s.lower() for s in user_skills) & set(career["skills"]))
        results.append({
            "id": career["id"],
            "title": career["title"],
            "description": career["description"],
            "tools": career["tools"],
            "learning_path": career["learning_path"],
            "score": round(score, 4),
            "matched_skills": matched_skills,
        })
    return results


def _template_roadmap(match: dict, user_skills: list[str]) -> str:
    """Fallback explanation used when no OpenAI API key is configured."""
    matched = ", ".join(match["matched_skills"]) if match["matched_skills"] else "none yet"
    steps = "\n".join(f"{i+1}. {step}" for i, step in enumerate(match["learning_path"]))
    return (
        f"Based on your current skills, you already overlap with this role in: {matched}.\n\n"
        f"Suggested learning roadmap:\n{steps}\n\n"
        f"(Add an OpenAI API key in your .env file to get a fully personalized, "
        f"AI-generated narrative roadmap instead of this template.)"
    )


def generate_personalized_roadmap(match: dict, user_skills: list[str], user_interests: str) -> str:
    """
    Uses the OpenAI API to generate a personalized roadmap narrative for the
    top career match. Falls back to a template if no API key is set or the
    call fails for any reason (e.g. no internet, invalid key).
    """
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        return _template_roadmap(match, user_skills)

    try:
        from openai import OpenAI
        client = OpenAI(api_key=api_key)

        prompt = f"""A student has these skills: {', '.join(user_skills) or 'none listed'}.
Their stated interests: {user_interests or 'not specified'}.

They've been matched to the career path: "{match['title']}" - {match['description']}
Baseline learning path for this career: {json.dumps(match['learning_path'])}

Write a short (150-200 words), encouraging, personalized roadmap for this student.
Reference their specific existing skills where relevant, note what to learn next,
and suggest one concrete first project. Keep it practical and specific, no fluff."""

        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": prompt}],
            max_tokens=350,
        )
        return response.choices[0].message.content.strip()
    except Exception as e:
        return _template_roadmap(match, user_skills) + f"\n\n(Note: AI generation failed, showing template instead. Error: {e})"

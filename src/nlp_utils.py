# src/nlp_utils.py

from typing import List, Tuple
from langchain_google_genai import ChatGoogleGenerativeAI


def _llm() -> ChatGoogleGenerativeAI:
    return ChatGoogleGenerativeAI(model="gemini-2.5-flash", temperature=0.5)


def extract_genre_tags(text: str, max_tags: int = 5) -> List[str]:
    """
    Ask Gemini to produce 3–5 short genre/theme tags.
    """
    if not text:
        return []

    prompt = f"""
Text about a book:

{text}

Extract {max_tags} short genre or theme tags.
Return them as a comma-separated list only. No explanations.
"""
    resp = _llm().invoke(prompt)
    raw = resp.content
    tags = [t.strip() for t in raw.split(",") if t.strip()]
    return tags[:max_tags]


def classify_mood_and_sentiment(text: str) -> Tuple[str, str]:
    """
    Ask Gemini for overall mood (e.g., dark, uplifting) and sentiment (positive/neutral/negative).
    """
    if not text:
        return "unknown", "unknown"

    prompt = f"""
Text about a book:

{text}

1. What is the overall mood? (e.g., dark, hopeful, cozy, intense, whimsical)
2. What is the overall sentiment? (positive, neutral, or negative)

Answer in the format:
Mood: <one word>
Sentiment: <one word>
"""
    resp = _llm().invoke(prompt)
    lines = resp.content.splitlines()
    mood = "unknown"
    sentiment = "unknown"
    for line in lines:
        line_lower = line.lower()
        if "mood:" in line_lower:
            mood = line.split(":", 1)[1].strip()
        elif "sentiment:" in line_lower:
            sentiment = line.split(":", 1)[1].strip()
    return mood, sentiment

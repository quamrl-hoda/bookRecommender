# src/llm_utils.py

from typing import Optional
import pandas as pd
from langchain_google_genai import ChatGoogleGenerativeAI


def get_llm(model_name: str = "gemini-2.5-flash") -> ChatGoogleGenerativeAI:
    """Create a Gemini chat model instance."""
    return ChatGoogleGenerativeAI(
        model=model_name,
        temperature=0.4,
    )

import pandas as pd

# ------------------------------
# Markdown Table Conversion
# ------------------------------
def df_to_markdown(df: pd.DataFrame) -> str:
    headers = df.columns.tolist()
    md = "| " + " | ".join(headers) + " |\n"
    md += "| " + " | ".join(["---"] * len(headers)) + " |\n"
    for _, row in df.iterrows():
        md += "| " + " | ".join(str(x) for x in row.tolist()) + " |\n"
    return md


# ------------------------------
# Summarize Recommendations
# ------------------------------
def summarize_recommendations(user_prompt, recs, mode="semantic", llm=None):
    """
    Create a clean summarization prompt for LLM.

    recs: pandas DataFrame with columns:
    - title
    - authors
    - average_rating
    """

    if recs is None or recs.empty:
        return "No recommendations found to summarize."

    display_df = recs[["title", "authors", "average_rating"]].copy()
    recs_markdown = df_to_markdown(display_df)

    prompt = f"""
The user asked: 
"{user_prompt}"

Here are the recommended books:

{recs_markdown}

Please generate a helpful and warm summary for the user.
Highlight:
- themes or genres
- why these books might match the user's taste
- any patterns in the authors or ratings
- keep it natural and pleasant
    """

    if llm:
        return llm(prompt)

    return prompt


def chat_about_book(user_question: str, book_row: pd.Series) -> str:
    """
    Free-form Q&A about a specific book using its metadata.
    """
    context = f"""
Book title: {book_row.get('title')}
Author(s): {book_row.get('authors')}
Average rating: {book_row.get('average_rating')}
Number of ratings: {book_row.get('num_ratings')}
Short description (if available): {book_row.get('description', 'N/A')}
"""

    prompt = f"""
You are an expert literary assistant.

Here is some context about a book:
{context}

User question:
{user_question}

Answer clearly and helpfully. If you are not sure about some factual detail,
say that you are not sure and speak in general terms.
"""
    llm = get_llm()
    resp = llm.invoke(prompt)
    return resp.content

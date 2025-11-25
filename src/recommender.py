# src/recommender.py

from typing import Tuple, List, Dict, Any

import numpy as np
from langchain_community.vectorstores import FAISS
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_core.documents import Document
import pandas as pd


def build_vectorstore(books: pd.DataFrame) -> Tuple[FAISS, pd.DataFrame, HuggingFaceEmbeddings]:
    """
    Build FAISS vectorstore using Gemini text-embedding-004.
    Returns (vectorstore, enriched_books_df, embedding_model).
    """
    books = books.copy()
    books["text"] = books["title"].fillna("") + " by " + books["authors"].fillna("")


    embedding_model = HuggingFaceEmbeddings(
       model="BAAI/bge-base-en-v1.5"
    )


    docs = [
        Document(
            page_content=row["text"],
            metadata={
                "book_id": int(row["book_id"]),
                "title": row["title"],
                "authors": row["authors"],
                "average_rating": float(row["average_rating"]),
                "num_ratings": int(row["num_ratings"]),
            },
        )
        for _, row in books.iterrows()
    ]

    vectorstore = FAISS.from_documents(docs, embedding_model)
    return vectorstore, books, embedding_model


def semantic_popularity_recommend(
    prompt_text: str,
    books: pd.DataFrame,
    retriever,
    top_k: int = 10,
) -> pd.DataFrame:
    """
    Semantic search using FAISS, then rerank by popularity (num_ratings + rating).
    """
    results = retriever.invoke(prompt_text)

    candidate_book_ids: List[int] = []
    for doc in results:
        bid = int(doc.metadata["book_id"])
        candidate_book_ids.append(bid)

    df = books[books["book_id"].isin(candidate_book_ids)].copy()

    if df.empty:
        return df

    df["popularity_score"] = (
        0.6 * df["num_ratings"].rank(ascending=False)
        + 0.4 * df["average_rating"].rank(ascending=False)
    )
    df = df.sort_values("popularity_score", ascending=False)

    cols = ["book_id", "title", "authors", "average_rating", "num_ratings"]
    return df[cols].head(top_k).reset_index(drop=True)


def more_like_this(
    book_id: int,
    books: pd.DataFrame,
    vectorstore: FAISS,
    top_k: int = 5,
) -> pd.DataFrame:
    """
    Given a book_id, return similar books using the same FAISS index.
    """
    row = books[books["book_id"] == book_id]
    if row.empty:
        return pd.DataFrame()

    row = row.iloc[0]
    query_text = f"{row['title']} by {row['authors']}"

    docs_with_scores = vectorstore.similarity_search_with_score(query_text, k=top_k + 1)
    # skip the book itself (first hit is usually the same)
    similar_ids: List[int] = []
    for doc, _score in docs_with_scores:
        bid = int(doc.metadata["book_id"])
        if bid != book_id:
            similar_ids.append(bid)
        if len(similar_ids) >= top_k:
            break

    df = books[books["book_id"].isin(similar_ids)].copy()
    return df[["book_id", "title", "authors", "average_rating", "num_ratings"]].reset_index(drop=True)

# src/data_loader.py

import os
import pandas as pd


RATINGS_PATH = "ratings.csv"
BOOKS_PATH = "books.csv"

RATINGS_URL = "https://raw.githubusercontent.com/zygmuntz/goodbooks-10k/master/ratings.csv"
BOOKS_URL = "https://raw.githubusercontent.com/zygmuntz/goodbooks-10k/master/books.csv"


def download_if_missing(path: str, url: str) -> pd.DataFrame:
    """Download CSV from GitHub if it does not exist locally."""
    if not os.path.exists(path):
        df = pd.read_csv(url)
        df.to_csv(path, index=False)
    else:
        df = pd.read_csv(path)
    return df


def load_data():
    """Load ratings & books, downloading from GitHub if needed."""
    ratings = download_if_missing(RATINGS_PATH, RATINGS_URL)
    books = download_if_missing(BOOKS_PATH, BOOKS_URL)
    return ratings, books


def enrich_books_with_popularity(books: pd.DataFrame, ratings: pd.DataFrame) -> pd.DataFrame:
    """Add num_ratings column to books based on ratings count."""
    book_popularity = ratings.groupby("book_id")["rating"].count()
    book_popularity.name = "num_ratings"

    books = books.merge(book_popularity, on="book_id", how="left")
    books["num_ratings"] = books["num_ratings"].fillna(0)
    return books

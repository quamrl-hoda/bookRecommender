# src/openlibrary_api.py

from typing import Optional, Dict
import requests
from urllib.parse import urlencode
import pandas as pd

OPENLIBRARY_SEARCH_URL = "https://openlibrary.org/search.json"
OPENLIBRARY_WORKS_URL = "https://openlibrary.org"


def get_cover_url(row):
    """
    Returns the best available cover for a book.
    Priority:
    1. cover_i
    2. ISBN
    3. OLID
    4. fallback
    """
    # 1️⃣ cover_i (best quality)
    if "cover_i" in row and not pd.isna(row["cover_i"]):
        return f"https://covers.openlibrary.org/b/id/{int(row['cover_i'])}-L.jpg"

    # 2️⃣ isbn
    if "isbn" in row and not pd.isna(row["isbn"]):
        isbn = str(row["isbn"]).split(",")[0].strip()
        return f"https://covers.openlibrary.org/b/isbn/{isbn}-L.jpg"

    # 3️⃣ OLID
    if "olid" in row and not pd.isna(row["olid"]):
        olid = str(row["olid"])
        return f"https://covers.openlibrary.org/b/olid/{olid}-L.jpg"

    # 4️⃣ fallback
    return "assets/default_cover.jpg"


def fetch_openlibrary_metadata(title: str, authors: str = "") -> Dict[str, Optional[str]]:
    """
    Fetch metadata from OpenLibrary:
    - cover_url
    - description
    """
    params = {"title": title, "limit": 1}
    if authors:
        params["author"] = authors

    try:
        resp = requests.get(OPENLIBRARY_SEARCH_URL, params=params, timeout=10)
        resp.raise_for_status()
        data = resp.json()
    except Exception:
        return {"cover_url": None, "description": None}

    docs = data.get("docs") or []
    if not docs:
        return {"cover_url": None, "description": None}

    doc = docs[0]

    # Cover
    cover_url = None
    if "cover_i" in doc:
        cover_url = f"https://covers.openlibrary.org/b/id/{doc['cover_i']}-L.jpg"

    # Description
    description = None
    work_key = doc.get("key")

    if isinstance(work_key, str) and work_key.startswith("/works/"):
        work_url = f"{OPENLIBRARY_WORKS_URL}{work_key}.json"

        try:
            w_resp = requests.get(work_url, timeout=10)
            w_resp.raise_for_status()
            w_data = w_resp.json()

            desc = w_data.get("description")
            if isinstance(desc, dict):
                description = desc.get("value")
            elif isinstance(desc, str):
                description = desc
        except Exception:
            pass

    return {"cover_url": cover_url, "description": description}

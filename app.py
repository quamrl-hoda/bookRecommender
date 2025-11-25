# app.py

import os
import streamlit as st
from dotenv import load_dotenv
import pandas as pd

from src.data_loader import load_data, enrich_books_with_popularity
from src.recommender import build_vectorstore, semantic_popularity_recommend, more_like_this
from src.openlibrary_utils import fetch_openlibrary_metadata, get_cover_url
from src.llm_utils import summarize_recommendations, chat_about_book
from src.nlp_utils import extract_genre_tags, classify_mood_and_sentiment
# from src.auth import init_auth_state, send_otp, verify_otp, google_oauth_login_button
from src.viz import project_books_2d

# ---------- CONFIG ----------

st.set_page_config(
    page_title=" Books Recommender",
    page_icon="📚",
    layout="wide",
)

load_dotenv()  # load .env

# If env variable not set, ask user once
if not os.getenv("GOOGLE_API_KEY"):
    st.warning("No GOOGLE_API_KEY found. Please enter your Gemini API key.")
    api_key_input = st.text_input("Gemini API key", type="password")
    if api_key_input:
        os.environ["GOOGLE_API_KEY"] = api_key_input

if not os.getenv("GOOGLE_API_KEY"):
    st.stop()


# ---------- CACHED DATA / MODELS ----------

@st.cache_data(show_spinner=True)
def _load_data_cached():
    ratings, books = load_data()
    books_enriched = enrich_books_with_popularity(books, ratings)
    return ratings, books_enriched


ratings, books = _load_data_cached()


@st.cache_resource(show_spinner=True)
def _build_vectorstore_cached(books_df: pd.DataFrame):
    from src.recommender import build_vectorstore
    vs, books_vs, emb = build_vectorstore(books_df)
    return vs, books_vs, emb


vectorstore, books_vs, embedding_model = _build_vectorstore_cached(books)
retriever = vectorstore.as_retriever(search_kwargs={"k": 20})

# ---------- AUTH ----------

# init_auth_state()
# auth_state = st.session_state["auth"]

# with st.sidebar:
#     st.markdown("## 🔐 Login")
#     login_tab, google_tab = st.tabs(["Email OTP", "Google OAuth (demo)"])

#     with login_tab:
#         email = st.text_input("Email")
#         col_otp1, col_otp2 = st.columns([1, 1])
#         with col_otp1:
#             if st.button("Send OTP") and email:
#                 send_otp(email)
#         user_otp = st.text_input("Enter OTP", type="password")
#         with col_otp2:
#             if st.button("Verify OTP") and user_otp:
#                 verify_otp(user_otp)

#     with google_tab:
#         google_oauth_login_button()

#     if auth_state.get("is_authenticated"):
#         st.success(f"Logged in as {auth_state.get('email')}")
#     else:
#         st.warning("You are browsing as guest. Login to save favorites & stats.")


# ---------- FAVORITES STATE ----------

if "favorites" not in st.session_state:
    st.session_state["favorites"] = []  # store book_ids


def add_to_favorites(book_id: int):
    if book_id not in st.session_state["favorites"]:
        st.session_state["favorites"].append(book_id)


def get_favorites_df() -> pd.DataFrame:
    fav_ids = st.session_state.get("favorites", [])
    return books_vs[books_vs["book_id"].isin(fav_ids)].copy()


# ---------- MAIN NAV ----------

st.title("📚 Books Recommender")

main_tab = st.sidebar.radio(
    "Menu",
    ["🔍 Discover Books", "⭐ Favorites & Stats", "🤖 Chat About a Book"],
)


# ========== PAGE 1: DISCOVER BOOKS ==========

if main_tab == "🔍 Discover Books":
    st.subheader("Describe what you want to read")

    col_input, col_opts = st.columns([2.5, 1.5])

    with col_input:
        prompt_text = st.text_area(
            "Describe books you like (genres, themes, examples):",
            value="I love epic fantasy, magic school stories, and clever world-building.",
            height=120,
        )

    with col_opts:
        top_k = st.slider("Number of recommendations", 5, 20, 10)
        show_similarity_map = st.checkbox("Show 2D similarity map", value=True)

    if st.button("Get Recommendations"):
        if not prompt_text.strip():
            st.warning("Please enter a description first.")
        else:
            with st.spinner("Finding great books for you..."):
                recs = semantic_popularity_recommend(
                    prompt_text, books_vs, retriever, top_k=top_k
                )

                # Fetch extra info: description + tags + mood for each
                detailed_rows = []
                for _, row in recs.iterrows():
                    metadata = fetch_openlibrary_metadata(row["title"], row["authors"])
                    desc = metadata.get("description")
                    row = row.copy()
                    row["description"] = desc or ""
                    tags = extract_genre_tags(row["description"] or row["title"])
                    mood, sentiment = classify_mood_and_sentiment(row["description"] or row["title"])
                    row["tags"] = tags
                    row["mood"] = mood
                    row["sentiment"] = sentiment
                    detailed_rows.append(row)

                if detailed_rows:
                    recs = pd.DataFrame(detailed_rows)

            if recs.empty:
                st.error("No books found. Try changing your description.")
            else:
                # === Summary by LLM ===
                with st.expander(" Why these books? (Explanation)", expanded=True):
                    summary = summarize_recommendations(prompt_text, recs, mode="semantic")
                    st.markdown(summary)

                st.markdown("---")
                st.markdown("### Recommended Books")

                # Show each book in a nice card layout
                for _, row in recs.iterrows():
                    book_id = int(row["book_id"])
                    cover_url = get_cover_url(row)

                    c1, c2 = st.columns([1, 3])

                    with c1:
                        st.image(cover_url, width=120)
                        st.caption(f" {row['average_rating']:.2f} · 🗳 {int(row['num_ratings'])} ratings")
                        st.caption(f"😌 Mood: {row.get('mood', 'unknown')}")
                        st.caption(f"⚖ Sentiment: {row.get('sentiment', 'unknown')}")

                        if st.button(" Add to Favorites", key=f"fav-{book_id}"):
                            add_to_favorites(book_id)
                            st.success("Added to favorites")

                        # Audiobook search links (simple)
                        title_q = row["title"].replace(" ", "+")
                        author_q = str(row["authors"]).replace(" ", "+")
                        youtube_url = f"https://www.youtube.com/results?search_query={title_q}+{author_q}+audiobook"
                        st.markdown(f"[🎧 Search Audiobook]({youtube_url})")

                    with c2:
                        st.markdown(f"#### {row['title']}")
                        st.caption(f"by **{row['authors']}**")

                        # Tags
                        tags = row.get("tags", [])
                        if tags:
                            tag_str = " ".join([f"`{t}`" for t in tags])
                            st.markdown(f"**Genres / Themes:** {tag_str}")

                        # Description
                        if row.get("description"):
                            with st.expander("📖 Description"):
                                st.write(row["description"])
                        else:
                            st.info("No external description available.")

                        # More like this button
                        if st.button("🔥 More like this", key=f"mlt-{book_id}"):
                            with st.spinner("Finding similar books..."):
                                similar_df = more_like_this(book_id, books_vs, vectorstore, top_k=5)

                            if similar_df.empty:
                                st.warning("No similar books found.")
                            else:
                                st.markdown("**More like this:**")
                                for _, srow in similar_df.iterrows():
                                    st.markdown(
                                        f"- **{srow['title']}** by {srow['authors']} "
                                        f"(⭐ {srow['average_rating']:.2f}, 🗳 {int(srow['num_ratings'])})"
                                    )

                    st.markdown("---")

                # Similarity map
                if show_similarity_map:
                    texts = [
                        f"{row['title']} by {row['authors']}" for _, row in recs.iterrows()
                    ]
                    proj_df, fig = project_books_2d(recs, texts, embedding_model)
                    with st.expander("📊 Book Similarity Map (2D)", expanded=False):
                        st.pyplot(fig)


# ========== PAGE 2: FAVORITES & STATS ==========

elif main_tab == "⭐ Favorites & Stats":
    st.subheader("Your Favorite Books & Reading Stats")

    fav_df = get_favorites_df()

    if fav_df.empty:
        st.info("No favorites yet. Add some from the Discover page!")
    else:
        st.markdown("### ⭐ Favorite Books")
        st.dataframe(fav_df[["book_id", "title", "authors", "average_rating", "num_ratings"]])

        # Download as CSV
        csv_data = fav_df.to_csv(index=False).encode("utf-8")
        st.download_button(
            "📥 Download favorites as CSV",
            data=csv_data,
            file_name="favorites.csv",
            mime="text/csv",
        )

        # Simple reading-taste analysis via Gemini
        with st.expander("📊 Reading Taste Analysis (Gemini)", expanded=True):
            from src.llm_utils import get_llm

            sample_table = fav_df[["title", "authors", "average_rating"]].head(20).to_markdown(index=False)
            prompt = f"""
Here are some of my favourite books (title, author, rating):

{sample_table}

Analyse my reading taste:
- Favourite genres and themes
- Typical mood (light/dark, hopeful, etc.)
- What kind of new books I might enjoy next
Return in 3–5 short paragraphs.
"""
            llm = get_llm()
            resp = llm.invoke(prompt)
            st.markdown(resp.content)


# ========== PAGE 3: CHAT ABOUT A BOOK ==========

elif main_tab == "🤖 Chat About a Book":
    st.subheader("Chat with AI about a Book")

    # Select any book (for demo: dropdown by title)
    # For performance, just use a subset of titles
    subset = books_vs.sample(min(500, len(books_vs)), random_state=0)
    selected_title = st.selectbox(
        "Choose a book:",
        options=subset["title"].tolist(),
    )

    book_row = subset[subset["title"] == selected_title].iloc[0]
    cover_url = get_cover_url(book_row)

    c1, c2 = st.columns([1, 3])
    with c1:
        st.image(cover_url, width=140)
        st.caption(f"⭐ {book_row['average_rating']:.2f} · 🗳 {int(book_row['num_ratings'])}")
    with c2:
        st.markdown(f"### {book_row['title']}")
        st.caption(f"by **{book_row['authors']}**")

    user_q = st.text_area(
        "Ask anything about this book (no spoilers guaranteed as the model may not know full details):",
        value="What kind of reader would enjoy this book?",
        height=120,
    )

    if st.button("💬 Ask AI"):
        with st.spinner("Thinking..."):
            answer = chat_about_book(user_q, book_row)
        st.markdown("#### 🤖 Answer")
        st.markdown(answer)

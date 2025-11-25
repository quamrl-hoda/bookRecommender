# src/viz.py

from typing import List, Tuple
import numpy as np
import pandas as pd
from sklearn.decomposition import PCA
import matplotlib.pyplot as plt


def project_books_2d(
    df: pd.DataFrame,
    texts: List[str],
    embedding_model,
) -> Tuple[pd.DataFrame, plt.Figure]:
    """
    Project a set of books to 2D using the embedding model + PCA.
    Returns (df_with_coords, matplotlib_figure).
    """
    if df.empty:
        return df, plt.figure()

    # Get embeddings from model
    embeddings = embedding_model.embed_documents(texts)
    X = np.array(embeddings)

    # Reduce to 2D
    pca = PCA(n_components=2)
    coords = pca.fit_transform(X)

    df_proj = df.copy()
    df_proj["x"] = coords[:, 0]
    df_proj["y"] = coords[:, 1]

    # Build scatter plot
    fig, ax = plt.subplots()
    ax.scatter(df_proj["x"], df_proj["y"])

    for _, row in df_proj.iterrows():
        ax.annotate(
            row["title"][:15] + ("…" if len(row["title"]) > 15 else ""),
            (row["x"], row["y"]),
            fontsize=8,
        )

    ax.set_title("Book Similarity Map (2D Projection)")
    ax.set_xlabel("Component 1")
    ax.set_ylabel("Component 2")

    return df_proj, fig

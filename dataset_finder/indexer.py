"""
TF-IDF Indexer for Dataset Finder.

Builds and manages a TF-IDF vector index over dataset metadata text,
enabling fast cosine-similarity queries at scale (~50,000 datasets).
"""

import pickle
from pathlib import Path
from typing import List, Optional, Tuple

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


class DatasetIndex:
    """
    TF-IDF index for dataset metadata texts.

    Maintains a sparse TF-IDF matrix and supports incremental additions
    and top-k similarity queries.
    """

    def __init__(self, max_features: int = 50_000):
        """
        Args:
            max_features: Maximum vocabulary size for the TF-IDF vectorizer.
        """
        self._vectorizer = TfidfVectorizer(
            max_features=max_features,
            stop_words="english",
            ngram_range=(1, 2),
            sublinear_tf=True,
        )
        self._texts: List[str] = []
        self._matrix = None  # sparse TF-IDF matrix, built on demand

    # ------------------------------------------------------------------
    # Mutators
    # ------------------------------------------------------------------

    def add_texts(self, texts: List[str]) -> None:
        """Append metadata texts and invalidate the current matrix."""
        self._texts.extend(texts)
        self._matrix = None  # force rebuild on next query

    def build(self) -> None:
        """(Re-)build the TF-IDF matrix from all stored texts."""
        if not self._texts:
            return
        self._matrix = self._vectorizer.fit_transform(self._texts)

    # ------------------------------------------------------------------
    # Queries
    # ------------------------------------------------------------------

    def query(self, text: str, top_k: int = 5) -> List[Tuple[int, float]]:
        """
        Find the *top_k* most similar datasets for a query text.

        Args:
            text:  Flattened metadata string to search for.
            top_k: Number of results to return.

        Returns:
            List of (index, similarity_score) tuples, sorted descending.
        """
        if self._matrix is None:
            self.build()
        if self._matrix is None or self._matrix.shape[0] == 0:
            return []

        query_vec = self._vectorizer.transform([text])
        scores = cosine_similarity(query_vec, self._matrix).flatten()

        # Indices of highest scores (descending)
        top_indices = np.argsort(scores)[::-1][:top_k]
        return [(int(idx), float(scores[idx])) for idx in top_indices if scores[idx] > 0]

    # ------------------------------------------------------------------
    # Persistence
    # ------------------------------------------------------------------

    def save(self, path: str) -> None:
        """Persist the index (vectorizer + matrix + texts) to disk."""
        if self._matrix is None:
            self.build()
        data = {
            "vectorizer": self._vectorizer,
            "texts": self._texts,
            "matrix": self._matrix,
        }
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        with open(path, "wb") as fh:
            pickle.dump(data, fh)

    @classmethod
    def load(cls, path: str) -> "DatasetIndex":
        """Load a previously saved index from disk.

        Warning:
            Only load index files from trusted sources. The file is
            deserialized with ``pickle`` which can execute arbitrary code.
        """
        with open(path, "rb") as fh:
            data = pickle.load(fh)  # noqa: S301
        obj = cls.__new__(cls)
        obj._vectorizer = data["vectorizer"]
        obj._texts = data["texts"]
        obj._matrix = data["matrix"]
        return obj

    def __len__(self) -> int:
        return len(self._texts)

"""
Dataset Finder - main public API.

Wraps the TF-IDF indexer and provides a high-level interface
for registering dataset metadata and finding similar datasets.
"""

from typing import Dict, List, Optional, Tuple, Union

from dataset_finder.indexer import DatasetIndex
from dataset_finder.models import DatasetMetadata


class DatasetFinder:
    """
    High-level API for dataset similarity search.

    Usage::

        finder = DatasetFinder()

        # Register datasets
        finder.add_dataset(DatasetMetadata(name="Sales Q1", description="..."))
        finder.add_dataset(DatasetMetadata(name="Revenue Q2", description="..."))

        # Build the search index
        finder.build_index()

        # Query
        results = finder.find_similar(
            DatasetMetadata(name="Quarterly Sales", description="...")
        )
    """

    def __init__(self, max_features: int = 50_000):
        self._datasets: List[DatasetMetadata] = []
        self._index = DatasetIndex(max_features=max_features)

    # ------------------------------------------------------------------
    # Registration
    # ------------------------------------------------------------------

    def add_dataset(self, metadata: DatasetMetadata) -> int:
        """
        Register a single dataset. Returns its internal index.
        """
        idx = len(self._datasets)
        self._datasets.append(metadata)
        self._index.add_texts([metadata.to_text()])
        return idx

    def add_datasets(self, datasets: List[DatasetMetadata]) -> None:
        """Register multiple datasets at once."""
        self._datasets.extend(datasets)
        self._index.add_texts([d.to_text() for d in datasets])

    # ------------------------------------------------------------------
    # Index management
    # ------------------------------------------------------------------

    def build_index(self) -> None:
        """(Re-)build the TF-IDF index. Call after adding datasets."""
        self._index.build()

    # ------------------------------------------------------------------
    # Query
    # ------------------------------------------------------------------

    def find_similar(
        self,
        query: Union[DatasetMetadata, dict],
        top_k: int = 5,
    ) -> List[Dict]:
        """
        Find the most similar datasets to a query.

        Args:
            query:  A ``DatasetMetadata`` instance or a dict that can be
                    parsed into one.
            top_k:  Number of results to return.

        Returns:
            List of dicts with keys ``dataset``, ``score``, and ``rank``.
        """
        if isinstance(query, dict):
            query = DatasetMetadata(**query)

        matches = self._index.query(query.to_text(), top_k=top_k)
        results = []
        for rank, (idx, score) in enumerate(matches, start=1):
            results.append({
                "rank": rank,
                "score": round(score, 4),
                "dataset": self._datasets[idx],
            })
        return results

    # ------------------------------------------------------------------
    # Persistence helpers
    # ------------------------------------------------------------------

    def save(self, path: str) -> None:
        """Save the finder state (index + metadata) to disk."""
        import pickle
        from pathlib import Path

        self._index.build()
        data = {"datasets": self._datasets, "index": self._index}
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        with open(path, "wb") as fh:
            pickle.dump(data, fh)

    @classmethod
    def load(cls, path: str) -> "DatasetFinder":
        """Load a previously saved finder from disk.

        Warning:
            Only load files from trusted sources. The file is deserialized
            with ``pickle`` which can execute arbitrary code.
        """
        import pickle

        with open(path, "rb") as fh:
            data = pickle.load(fh)  # noqa: S301
        obj = cls.__new__(cls)
        obj._datasets = data["datasets"]
        obj._index = data["index"]
        return obj

    # ------------------------------------------------------------------
    # Utilities
    # ------------------------------------------------------------------

    @property
    def dataset_count(self) -> int:
        return len(self._datasets)

    def get_dataset(self, index: int) -> DatasetMetadata:
        return self._datasets[index]

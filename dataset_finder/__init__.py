"""
Dataset Finder - Find similar datasets using metadata similarity.

A Python module that takes in metadata for datasets (description, schema,
column descriptions, etc.) and finds similar datasets using TF-IDF
vectorization and cosine similarity. Designed to scale to ~50,000 datasets.
"""

from dataset_finder.models import DatasetMetadata, ColumnMetadata
from dataset_finder.finder import DatasetFinder

__all__ = ["DatasetMetadata", "ColumnMetadata", "DatasetFinder"]

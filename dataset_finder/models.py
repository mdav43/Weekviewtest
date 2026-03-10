"""
Data models for Dataset Finder.

Defines Pydantic models for dataset metadata validation.
"""

from pydantic import BaseModel, Field
from typing import List, Optional


class ColumnMetadata(BaseModel):
    """Describes a single column in a dataset."""
    name: str
    description: str = ""
    dtype: str = ""


class DatasetMetadata(BaseModel):
    """Describes a dataset's metadata for similarity matching."""
    name: str
    description: str = ""
    columns: List[ColumnMetadata] = Field(default_factory=list)
    tags: List[str] = Field(default_factory=list)
    source: str = ""

    def to_text(self) -> str:
        """
        Flatten all metadata fields into a single text string for vectorization.

        Returns:
            Combined text representation of all metadata fields.
        """
        parts = [self.name, self.description]
        for col in self.columns:
            parts.append(col.name)
            if col.description:
                parts.append(col.description)
            if col.dtype:
                parts.append(col.dtype)
        parts.extend(self.tags)
        if self.source:
            parts.append(self.source)
        return " ".join(parts)

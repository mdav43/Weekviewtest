#!/usr/bin/env python3
"""
Tests for the Dataset Finder module.

Validates models, indexing, querying, and persistence.
Can run standalone: python test_finder.py
"""

import os
import sys
import tempfile

# Ensure the repository root is on the path so imports work
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from dataset_finder.models import DatasetMetadata, ColumnMetadata
from dataset_finder.indexer import DatasetIndex
from dataset_finder.finder import DatasetFinder


# ------------------------------------------------------------------
# Model tests
# ------------------------------------------------------------------

def test_column_metadata():
    """ColumnMetadata should accept name and optional fields."""
    col = ColumnMetadata(name="age", description="Person age", dtype="int")
    assert col.name == "age"
    assert col.description == "Person age"
    assert col.dtype == "int"
    print("  ✓ test_column_metadata")


def test_dataset_metadata_to_text():
    """to_text() should combine all metadata fields into one string."""
    ds = DatasetMetadata(
        name="Census",
        description="US census data",
        columns=[
            ColumnMetadata(name="age", description="Age in years", dtype="int"),
            ColumnMetadata(name="income", description="Yearly income", dtype="float"),
        ],
        tags=["demographics", "income"],
        source="government",
    )
    text = ds.to_text()
    assert "Census" in text
    assert "US census data" in text
    assert "age" in text
    assert "Age in years" in text
    assert "int" in text
    assert "income" in text
    assert "demographics" in text
    assert "government" in text
    print("  ✓ test_dataset_metadata_to_text")


def test_dataset_metadata_from_dict():
    """DatasetMetadata should be constructable from a plain dict."""
    d = {
        "name": "Test",
        "description": "A test dataset",
        "columns": [{"name": "col1", "description": "first column", "dtype": "str"}],
        "tags": ["test"],
    }
    ds = DatasetMetadata(**d)
    assert ds.name == "Test"
    assert len(ds.columns) == 1
    assert ds.columns[0].name == "col1"
    print("  ✓ test_dataset_metadata_from_dict")


def test_dataset_metadata_validation_error():
    """DatasetMetadata should reject invalid column dicts (missing required 'name')."""
    from pydantic import ValidationError

    try:
        DatasetMetadata(
            name="Bad",
            columns=[{"description": "missing name field"}],  # 'name' is required
        )
        assert False, "Expected ValidationError"
    except ValidationError:
        pass
    print("  ✓ test_dataset_metadata_validation_error")


# ------------------------------------------------------------------
# Index tests
# ------------------------------------------------------------------

def test_index_build_and_query():
    """Index should rank the most similar text highest."""
    idx = DatasetIndex()
    idx.add_texts([
        "weather temperature precipitation daily",
        "income salary education census demographics",
        "stock market price volume trading financial",
    ])
    idx.build()

    results = idx.query("salary income prediction education", top_k=2)
    assert len(results) > 0
    # The income/salary text should be the best match
    assert results[0][0] == 1  # index 1
    assert results[0][1] > 0
    print("  ✓ test_index_build_and_query")


def test_index_empty():
    """Querying an empty index should return no results."""
    idx = DatasetIndex()
    results = idx.query("anything")
    assert results == []
    print("  ✓ test_index_empty")


def test_index_scores_are_descending():
    """Results should be sorted by score descending."""
    idx = DatasetIndex()
    idx.add_texts([
        "alpha beta gamma",
        "delta epsilon zeta",
        "alpha beta delta epsilon",
    ])
    idx.build()

    results = idx.query("alpha beta gamma", top_k=3)
    scores = [s for _, s in results]
    assert scores == sorted(scores, reverse=True)
    print("  ✓ test_index_scores_are_descending")


# ------------------------------------------------------------------
# Finder tests
# ------------------------------------------------------------------

def test_finder_add_and_search():
    """DatasetFinder should find the correct most-similar dataset."""
    finder = DatasetFinder()

    finder.add_dataset(DatasetMetadata(
        name="Weather Daily",
        description="Daily weather observations with temperature and precipitation",
        columns=[{"name": "temp", "description": "Temperature", "dtype": "float"}],
        tags=["weather", "time-series"],
    ))
    finder.add_dataset(DatasetMetadata(
        name="Employee Salaries",
        description="Salary data for employees with education and experience",
        columns=[{"name": "salary", "description": "Annual salary", "dtype": "float"}],
        tags=["salary", "income"],
    ))
    finder.add_dataset(DatasetMetadata(
        name="House Prices",
        description="Residential house sale prices",
        columns=[{"name": "price", "description": "Sale price", "dtype": "float"}],
        tags=["regression", "real-estate"],
    ))

    finder.build_index()

    results = finder.find_similar(
        DatasetMetadata(
            name="Income Prediction",
            description="Predict income from education level",
            tags=["income"],
        ),
        top_k=2,
    )

    assert len(results) > 0
    assert results[0]["dataset"].name == "Employee Salaries"
    assert results[0]["rank"] == 1
    assert results[0]["score"] > 0
    print("  ✓ test_finder_add_and_search")


def test_finder_dict_query():
    """find_similar should accept a plain dict as the query."""
    finder = DatasetFinder()
    finder.add_dataset(DatasetMetadata(name="Alpha", description="first dataset"))
    finder.build_index()

    results = finder.find_similar({"name": "Alpha", "description": "first dataset"})
    assert len(results) > 0
    print("  ✓ test_finder_dict_query")


def test_finder_persistence():
    """Saving and loading should preserve the finder state."""
    finder = DatasetFinder()
    finder.add_dataset(DatasetMetadata(name="Persist Test", description="data about testing persistence"))
    finder.build_index()

    with tempfile.NamedTemporaryFile(suffix=".pkl", delete=False) as tmp:
        tmp_path = tmp.name

    try:
        finder.save(tmp_path)
        loaded = DatasetFinder.load(tmp_path)
        assert loaded.dataset_count == 1
        assert loaded.get_dataset(0).name == "Persist Test"

        results = loaded.find_similar(
            DatasetMetadata(name="Testing", description="persistence testing")
        )
        assert len(results) > 0
        print("  ✓ test_finder_persistence")
    finally:
        os.unlink(tmp_path)


def test_finder_bulk_add():
    """add_datasets should register multiple datasets at once."""
    finder = DatasetFinder()
    datasets = [
        DatasetMetadata(name=f"Dataset {i}", description=f"Description {i}")
        for i in range(100)
    ]
    finder.add_datasets(datasets)
    assert finder.dataset_count == 100
    print("  ✓ test_finder_bulk_add")


def test_finder_top_k_limit():
    """Results should never exceed top_k."""
    finder = DatasetFinder()
    for i in range(10):
        finder.add_dataset(DatasetMetadata(name=f"DS-{i}", description="common words shared text"))
    finder.build_index()

    results = finder.find_similar(
        DatasetMetadata(name="DS-query", description="common words"),
        top_k=3,
    )
    assert len(results) <= 3
    print("  ✓ test_finder_top_k_limit")


# ------------------------------------------------------------------
# Runner
# ------------------------------------------------------------------

def run_all():
    print("=" * 60)
    print("Dataset Finder Tests")
    print("=" * 60)

    print("\n--- Model Tests ---")
    test_column_metadata()
    test_dataset_metadata_to_text()
    test_dataset_metadata_from_dict()
    test_dataset_metadata_validation_error()

    print("\n--- Index Tests ---")
    test_index_build_and_query()
    test_index_empty()
    test_index_scores_are_descending()

    print("\n--- Finder Tests ---")
    test_finder_add_and_search()
    test_finder_dict_query()
    test_finder_persistence()
    test_finder_bulk_add()
    test_finder_top_k_limit()

    print("\n" + "=" * 60)
    print("✅ All tests passed!")
    print("=" * 60)


if __name__ == "__main__":
    run_all()

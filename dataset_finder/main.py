#!/usr/bin/env python3
"""
Dataset Finder CLI

Command-line interface for the dataset similarity search module.
Supports adding datasets from JSON and querying for similar datasets.

Usage:
    # Index datasets from a JSON file
    python -m dataset_finder.main index --input datasets.json --output index.pkl

    # Find similar datasets
    python -m dataset_finder.main search --index index.pkl --query query.json --top-k 5

    # Run a quick demo
    python -m dataset_finder.main demo
"""

import argparse
import json
import sys
from pathlib import Path

from dataset_finder.finder import DatasetFinder
from dataset_finder.models import DatasetMetadata


def cmd_index(args: argparse.Namespace) -> None:
    """Build an index from a JSON file of dataset metadata."""
    input_path = Path(args.input)
    if not input_path.exists():
        print(f"Error: input file not found: {input_path}", file=sys.stderr)
        sys.exit(1)

    with open(input_path) as fh:
        raw = json.load(fh)

    datasets = [DatasetMetadata(**item) for item in raw]
    print(f"Loaded {len(datasets)} datasets from {input_path}")

    finder = DatasetFinder()
    finder.add_datasets(datasets)
    finder.build_index()

    output_path = args.output or "dataset_index.pkl"
    finder.save(output_path)
    print(f"Index saved to {output_path}")


def cmd_search(args: argparse.Namespace) -> None:
    """Search for similar datasets using a saved index."""
    index_path = Path(args.index)
    if not index_path.exists():
        print(f"Error: index file not found: {index_path}", file=sys.stderr)
        sys.exit(1)

    finder = DatasetFinder.load(str(index_path))
    print(f"Loaded index with {finder.dataset_count} datasets")

    query_path = Path(args.query)
    if not query_path.exists():
        print(f"Error: query file not found: {query_path}", file=sys.stderr)
        sys.exit(1)

    with open(query_path) as fh:
        query_data = json.load(fh)

    query = DatasetMetadata(**query_data)
    results = finder.find_similar(query, top_k=args.top_k)

    print(f"\nTop {len(results)} similar datasets for: '{query.name}'")
    print("=" * 60)
    for r in results:
        ds = r["dataset"]
        print(f"  #{r['rank']}  score={r['score']:.4f}  {ds.name}")
        if ds.description:
            print(f"       {ds.description[:80]}")
        if ds.columns:
            col_names = ", ".join(c.name for c in ds.columns[:5])
            print(f"       columns: {col_names}")
        print()


def cmd_demo(_args: argparse.Namespace) -> None:
    """Run a quick demonstration of the dataset finder."""
    print("🔍 Dataset Finder Demo")
    print("=" * 60)

    finder = DatasetFinder()

    sample_datasets = [
        DatasetMetadata(
            name="US Census Income",
            description="Predict whether income exceeds $50K/yr based on census data",
            columns=[
                {"name": "age", "description": "Age of the individual", "dtype": "int"},
                {"name": "education", "description": "Highest education level", "dtype": "str"},
                {"name": "income", "description": "Income class >50K or <=50K", "dtype": "str"},
            ],
            tags=["census", "income", "classification"],
        ),
        DatasetMetadata(
            name="Titanic Survival",
            description="Predict survival on the Titanic based on passenger attributes",
            columns=[
                {"name": "survived", "description": "Survival indicator", "dtype": "int"},
                {"name": "pclass", "description": "Passenger class", "dtype": "int"},
                {"name": "name", "description": "Passenger name", "dtype": "str"},
                {"name": "age", "description": "Age in years", "dtype": "float"},
            ],
            tags=["classification", "survival"],
        ),
        DatasetMetadata(
            name="House Prices",
            description="Predict residential house sale prices from property features",
            columns=[
                {"name": "sqft", "description": "Square footage of the property", "dtype": "int"},
                {"name": "bedrooms", "description": "Number of bedrooms", "dtype": "int"},
                {"name": "price", "description": "Sale price in dollars", "dtype": "float"},
            ],
            tags=["regression", "real-estate", "prices"],
        ),
        DatasetMetadata(
            name="Employee Salaries",
            description="Salary data for employees including education and experience",
            columns=[
                {"name": "years_experience", "description": "Years of work experience", "dtype": "float"},
                {"name": "education_level", "description": "Highest education attained", "dtype": "str"},
                {"name": "salary", "description": "Annual salary in USD", "dtype": "float"},
            ],
            tags=["regression", "salary", "income"],
        ),
        DatasetMetadata(
            name="Weather Daily Records",
            description="Daily weather observations with temperature and precipitation",
            columns=[
                {"name": "date", "description": "Date of observation", "dtype": "datetime"},
                {"name": "temp_max", "description": "Maximum temperature", "dtype": "float"},
                {"name": "precipitation", "description": "Precipitation in mm", "dtype": "float"},
            ],
            tags=["time-series", "weather"],
        ),
    ]

    print(f"\n1. Adding {len(sample_datasets)} sample datasets...")
    finder.add_datasets(sample_datasets)
    finder.build_index()
    print("   ✓ Index built\n")

    # Query: find datasets similar to a salary/income dataset
    query = DatasetMetadata(
        name="Income Prediction",
        description="Predict annual income based on education and demographic data",
        columns=[
            {"name": "education", "description": "Education level", "dtype": "str"},
            {"name": "age", "description": "Person age", "dtype": "int"},
            {"name": "income", "description": "Annual income", "dtype": "float"},
        ],
        tags=["income", "prediction"],
    )

    print(f"2. Querying: '{query.name}'")
    print(f"   Description: {query.description}")
    print(f"   Columns: {[c.name for c in query.columns]}")
    print()

    results = finder.find_similar(query, top_k=3)
    print(f"   Top {len(results)} matches:")
    print("   " + "-" * 50)
    for r in results:
        ds = r["dataset"]
        print(f"   #{r['rank']}  score={r['score']:.4f}  {ds.name}")
        print(f"       {ds.description[:70]}")
    print()

    print("=" * 60)
    print("✅ Demo complete!")
    print("\nFor full usage, see: python -m dataset_finder.main --help")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Dataset Finder – find similar datasets by metadata"
    )
    sub = parser.add_subparsers(dest="command")

    # index
    p_index = sub.add_parser("index", help="Build a search index from a JSON file")
    p_index.add_argument("--input", required=True, help="Path to JSON file with dataset metadata")
    p_index.add_argument("--output", default="dataset_index.pkl", help="Output index file path")

    # search
    p_search = sub.add_parser("search", help="Search for similar datasets")
    p_search.add_argument("--index", required=True, help="Path to saved index file")
    p_search.add_argument("--query", required=True, help="Path to JSON query file")
    p_search.add_argument("--top-k", type=int, default=5, help="Number of results (default: 5)")

    # demo
    sub.add_parser("demo", help="Run a quick demo")

    args = parser.parse_args()

    if args.command == "index":
        cmd_index(args)
    elif args.command == "search":
        cmd_search(args)
    elif args.command == "demo":
        cmd_demo(args)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()

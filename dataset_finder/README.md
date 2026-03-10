# Dataset Finder

A Python module that takes in metadata for datasets (description, schema, column descriptions, etc.) and finds similar datasets using **TF-IDF vectorization** and **cosine similarity**.

Designed to handle **~50,000 datasets** efficiently using sparse matrix representations.

## Features

- **Metadata-driven**: Match datasets by name, description, column info, tags, and source
- **Scalable**: TF-IDF with sparse matrices handles 50k+ datasets in memory
- **Persistable**: Save and load indices to disk for reuse
- **CLI & API**: Use from the command line or import as a Python module

## Installation

```bash
cd dataset_finder
pip install -r requirements.txt
```

## Quick Start

### Python API

```python
from dataset_finder import DatasetFinder, DatasetMetadata

finder = DatasetFinder()

# Add datasets with metadata
finder.add_dataset(DatasetMetadata(
    name="US Census Income",
    description="Predict whether income exceeds $50K/yr based on census data",
    columns=[
        {"name": "age", "description": "Age of the individual", "dtype": "int"},
        {"name": "education", "description": "Highest education level", "dtype": "str"},
        {"name": "income", "description": "Income class", "dtype": "str"},
    ],
    tags=["census", "income", "classification"],
))

# Add more datasets...

# Build the search index
finder.build_index()

# Find similar datasets
results = finder.find_similar(
    DatasetMetadata(
        name="Salary Prediction",
        description="Predict salary from education and experience",
    ),
    top_k=5,
)

for r in results:
    print(f"#{r['rank']} score={r['score']:.4f}  {r['dataset'].name}")
```

### CLI

```bash
# Run a quick demo
python -m dataset_finder.main demo

# Build an index from a JSON file
python -m dataset_finder.main index --input datasets.json --output index.pkl

# Search for similar datasets
python -m dataset_finder.main search --index index.pkl --query query.json --top-k 5
```

### JSON Format

**datasets.json** — array of dataset metadata objects:

```json
[
  {
    "name": "US Census Income",
    "description": "Predict whether income exceeds $50K/yr",
    "columns": [
      {"name": "age", "description": "Age of individual", "dtype": "int"},
      {"name": "income", "description": "Income class", "dtype": "str"}
    ],
    "tags": ["census", "income"],
    "source": "UCI ML Repository"
  }
]
```

**query.json** — a single dataset metadata object:

```json
{
  "name": "Salary Prediction",
  "description": "Predict salary from education and experience",
  "columns": [
    {"name": "education", "description": "Education level", "dtype": "str"},
    {"name": "salary", "description": "Annual salary", "dtype": "float"}
  ],
  "tags": ["income", "prediction"]
}
```

## How It Works

1. **Metadata → Text**: Each dataset's metadata (name, description, columns, tags) is flattened into a single text string
2. **TF-IDF Vectorization**: All texts are converted into sparse TF-IDF vectors using bigrams and sublinear term-frequency scaling
3. **Cosine Similarity**: Query vectors are compared against all indexed vectors to find the closest matches
4. **Ranking**: Results are returned sorted by similarity score (highest first)

## Running Tests

```bash
python dataset_finder/test_finder.py
```

## Module Structure

```
dataset_finder/
├── __init__.py        # Package exports
├── models.py          # Pydantic models (DatasetMetadata, ColumnMetadata)
├── indexer.py         # TF-IDF index (build, query, save/load)
├── finder.py          # High-level DatasetFinder API
├── main.py            # CLI entry point
├── requirements.txt   # Python dependencies
├── test_finder.py     # Test suite
└── README.md          # This file
```

# Flower Tools

This repository packages reusable data loading, cleaning, Spotify API,
filesystem, image, and plotting helpers extracted from the notebooks in this
project. Notebook-specific analysis and orchestration remain in the notebooks.

## Structure

```text
.
├── notebooks/          # Refactored Colab/Jupyter notebooks
├── src/flower_tools/   # Installable Python package
├── tests/              # Deterministic package tests
└── pyproject.toml
```

## Installation

For editable local development, run from the repository root:

```bash
python -m pip install -e .
```

The repository also provides Bash helper scripts. The install script includes
the test dependency:

```bash
./scripts/install.sh
./scripts/test.sh
```

In Colab, replace the placeholder with this repository's GitHub path:

```python
!pip install -q git+https://github.com/USERNAME/REPO.git
```

To force Colab to reinstall the newest repository version during development:

```python
!pip install -q --upgrade --force-reinstall \
    git+https://github.com/USERNAME/REPO.git
```

For reproducible notebooks, pin a release tag:

```python
!pip install -q \
    git+https://github.com/USERNAME/REPO.git@v0.1.0
```

An exact commit SHA can replace `v0.1.0` for stricter pinning. Unpinned installs
follow the repository's current default branch and may change over time.

## Usage

```python
from flower_tools import read_glob_pd, safe_filename

history = read_glob_pd("data", "Streaming_History_*.json")
filename = safe_filename("Artist / Album")
```

After installation, restart the Colab runtime if an already-imported module
does not reflect a reinstall.

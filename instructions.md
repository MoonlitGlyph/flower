# Codex Instructions: Extract Shared Colab Code into a GitHub-Installable Python Package

You are given a ZIP containing several Google Colab/Jupyter notebooks (`.ipynb` files).

Your task is to inspect the notebooks, identify duplicated or broadly reusable Python functionality, extract that functionality into a clean Python package, and update the notebooks to import that package instead of defining the shared code inline.

## Goal

Create a repository structure like:

```text
shared-code/
├── pyproject.toml
├── README.md
├── .gitignore
├── src/
│   └── shared_code/
│       ├── __init__.py
│       ├── utils.py
│       └── ...
└── notebooks/
    ├── notebook_1.ipynb
    ├── notebook_2.ipynb
    └── ...
```

The package should be installable directly from GitHub in Google Colab with:

```python
!pip install -q git+https://github.com/USERNAME/REPO.git
```

and usable with normal imports such as:

```python
from shared_code import some_function
```

## What to do

1. Unzip and inspect every notebook.

2. Identify code that is:

   * duplicated across notebooks;
   * nearly duplicated with only small parameter differences;
   * generic utility functionality;
   * common data loading, transformation, validation, API, formatting, plotting, file-handling, or helper logic;
   * substantial enough that keeping it inline makes the notebooks harder to maintain.

3. Do **not** extract notebook-specific orchestration merely for the sake of moving code. Keep code inline when it is:

   * unique to one notebook;
   * tightly tied to that notebook's narrative or workflow;
   * a small one-off operation that would be less readable if hidden behind a helper.

4. Where similar implementations differ slightly, consolidate them into one reusable implementation using clear parameters rather than maintaining several near-duplicates.

5. Preserve existing behavior unless there is an obvious bug. Do not perform unrelated refactoring.

6. Create a proper Python package under `src/shared_code/`.

7. Split the package into sensible modules based on responsibility. For example:

```text
src/shared_code/
├── __init__.py
├── data.py
├── io.py
├── text.py
├── plotting.py
└── utils.py
```

Do not create modules unnecessarily. Prefer a small, understandable package over excessive abstraction.

8. Expose the most commonly used public functions from `shared_code/__init__.py` where that makes imports cleaner.

9. Add type hints and concise docstrings to extracted public functions where practical.

10. Avoid hidden global state. Shared functions should receive their required inputs explicitly whenever possible.

## Packaging

Create a minimal modern `pyproject.toml` using setuptools.

It should support:

```bash
pip install .
```

and:

```bash
pip install git+https://github.com/USERNAME/REPO.git
```

Use a reasonable initial version such as:

```text
0.1.0
```

Include runtime dependencies in `pyproject.toml` when they are genuinely required by the shared package.

Do not add notebook-only dependencies to the package unless the shared package itself imports them.

## Update the notebooks

Move the supplied notebooks into a `notebooks/` directory and modify them so the extracted functions are imported from `shared_code`.

At the beginning of each Colab notebook, add an installation cell similar to:

```python
!pip install -q git+https://github.com/USERNAME/REPO.git
```

Because the final GitHub repository URL may not yet be known, use a clearly searchable placeholder:

```python
!pip install -q git+https://github.com/USERNAME/REPO.git
```

Add a comment immediately above it:

```python
# Replace USERNAME/REPO with the GitHub repository containing the shared package.
```

Then replace duplicated inline implementations with imports, for example:

```python
from shared_code import clean_data, load_records
```

Do not remove notebook-specific explanatory Markdown.

Preserve cell order and outputs where practical.

## Local-development support

Because the notebooks will live in the same repository during development, also make it straightforward to test them before the repo is pushed to GitHub.

Document this local installation command:

```bash
pip install -e .
```

Do not make the notebooks depend permanently on fragile `sys.path` hacks.

## Verification

After refactoring:

1. Verify that the package imports successfully:

```python
import shared_code
```

2. Verify each extracted public function can be imported.

3. Run appropriate lightweight tests or representative calls against the extracted functions.

4. Check every notebook for references to functions, variables, or imports that were removed.

5. Ensure no duplicated implementation remains in notebooks where the shared function should now be used.

6. Confirm `pip install .` succeeds from a clean environment if feasible.

7. If notebook execution requires credentials, external APIs, proprietary data, or unavailable files, do not fabricate them. Instead verify everything possible without those resources and clearly note what could not be executed.

## Tests

Create a `tests/` directory if the extracted functionality is substantial enough to justify it.

Prefer small tests for deterministic shared functions, especially functions used by several notebooks.

Example:

```text
tests/
└── test_utils.py
```

Do not create meaningless tests solely to increase test count.

## README

Create a concise `README.md` containing:

* what this repository is for;
* repository structure;
* how to install locally;
* how to install from GitHub in Colab;
* basic import examples;
* how to update/reinstall the package in Colab;
* a brief explanation of version pinning.

Include examples:

```python
!pip install -q git+https://github.com/USERNAME/REPO.git
```

For forcing Colab to pick up new changes during development:

```python
!pip install -q --upgrade --force-reinstall \
    git+https://github.com/USERNAME/REPO.git
```

For reproducible notebooks, document pinning to a release/tag:

```python
!pip install -q \
    git+https://github.com/USERNAME/REPO.git@v0.1.0
```

Also mention that pinning to an exact commit is possible.

## Important constraints

* Do not rewrite the notebooks from scratch.
* Do not change analytical/business logic unnecessarily.
* Do not move every function into the package automatically.
* Optimize for maintainability and readability.
* Shared abstractions should represent genuine common behavior.
* Prefer explicit parameters over configuration hidden in module globals.
* Do not commit secrets, tokens, credentials, `.env` files, or notebook outputs containing secrets.
* If credentials are currently hard-coded in a notebook, flag this clearly and replace them with environment-variable or Colab-secret access only if doing so can be done without changing intended behavior.
* Preserve compatibility with Google Colab.
* Use standard Python package conventions.

## Deliverables

When finished, provide:

1. The completed repository structure.
2. A summary of the shared functionality you identified.
3. A list of which notebook functions/code blocks were replaced by package imports.
4. Any duplicated code you intentionally left inline, with a short reason.
5. Any behavior changes or bug fixes you made.
6. Any notebooks or sections you could not fully verify and why.
7. The exact commands I should run to:

   * install the package locally;
   * install it from GitHub in Colab;
   * reinstall the latest GitHub version;
   * install a pinned tagged version.

Make the actual file changes, not merely recommendations.

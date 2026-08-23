"""Small data-loading and cleaning helpers."""

from pathlib import Path
from typing import Any

import pandas as pd


def read_glob_pd(path: Path | str, pattern: str) -> pd.DataFrame:
    """Read matching JSON files into one frame with source metadata."""
    directory = Path(path)
    files = sorted(directory.glob(pattern))
    if not files:
        raise FileNotFoundError(
            f"No files matching {pattern!r} found in {directory}"
        )

    frames = []
    for file_index, file in enumerate(files):
        frame = pd.read_json(file)
        frame["file_index"] = file_index
        frame["source_file"] = file.name
        frames.append(frame)
    return pd.concat(frames, ignore_index=True)


def worksheet_to_pandas(spreadsheet: Any, title: str) -> pd.DataFrame:
    """Load a gspread worksheet and normalize blank cells to ``pd.NA``."""
    worksheet = spreadsheet.worksheet(title)
    columns, *data = worksheet.get_all_values()
    frame = pd.DataFrame.from_records(data, columns=columns)
    return frame.replace(r"^\s*$", pd.NA, regex=True)


def string_to_bool(column: pd.Series) -> pd.Series:
    """Convert case-insensitive TRUE/FALSE strings to booleans."""
    return (
        column.astype("string")
        .str.strip()
        .str.upper()
        .map({"TRUE": 1, "FALSE": 0})
        .astype(bool)
    )


def clean_categories(labels: str | list[str] | None) -> list[str]:
    """Normalize a comma-separated string or list of category labels."""
    if isinstance(labels, str):
        labels = labels.split(",")
    elif not isinstance(labels, list):
        return []
    return [item for item in (item.strip() for item in labels) if item]

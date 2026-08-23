"""Filesystem naming helpers."""

import re
import unicodedata


def safe_filename(value: object, *, casefold: bool = True) -> str:
    """Return a cross-platform-safe filename component."""
    name = unicodedata.normalize("NFKC", str(value)).strip()
    name = re.sub(r'[<>:"/\\|?*#]', "_", name)
    name = re.sub(r"\s+", " ", name).rstrip(" .") or "_"
    return name.casefold() if casefold else name

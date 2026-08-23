"""Build the listen-count-driven Spotify track collage notebook."""

import copy
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
NOTEBOOKS = ROOT / "notebooks"


def source(cell: dict) -> str:
    return "".join(cell.get("source", []))


def find_cell(cells: list[dict], needle: str) -> dict:
    return copy.deepcopy(next(cell for cell in cells if needle in source(cell)))


def code_cell(value: str) -> dict:
    return {
        "cell_type": "code", "execution_count": None, "metadata": {},
        "outputs": [], "source": value.splitlines(keepends=True),
    }


def markdown_cell(value: str) -> dict:
    return {
        "cell_type": "markdown", "metadata": {},
        "source": value.splitlines(keepends=True),
    }


song_flower = json.loads(
    (NOTEBOOKS / "Song Flower.ipynb").read_text(encoding="utf-8")
)
spotify_api = json.loads(
    (NOTEBOOKS / "Spotify API.ipynb").read_text(encoding="utf-8")
)

install = find_cell(song_flower["cells"], "github.com/MoonlitGlyph/flower")
history_setup = find_cell(song_flower["cells"], "my_spotify_data.zip")
history_load = find_cell(song_flower["cells"], "Streaming_History_*.json")
api_auth = find_cell(spotify_api["cells"], "SpotifyOAuth")
artwork_download = find_cell(spotify_api["cells"], "def download_spotify_artwork")
api_collage = find_cell(spotify_api["cells"], "sorted_tracks =")

collage_source = source(api_collage)
marker = "# Download track artwork once, then build collages entirely from disk."
collage_source = (
    "from flower_tools import sort_spotify_tracks_by_listen_count\n\n"
    "sorted_tracks = sort_spotify_tracks_by_listen_count(\n"
    "    top_tracks, song_summary\n"
    ")\n\n"
    + marker
    + collage_source.split(marker, 1)[1]
)
api_collage["source"] = collage_source.splitlines(keepends=True)

combined = {
    "nbformat": song_flower["nbformat"],
    "nbformat_minor": song_flower["nbformat_minor"],
    "metadata": copy.deepcopy(song_flower["metadata"]),
    "cells": [
        install,
        markdown_cell(
            "# Spotify listening collage\n\n"
            "Rank Spotify API top tracks using listen counts from extended history.\n"
        ),
        history_setup,
        history_load,
        code_cell(
            "from flower_tools import (\n"
            "    dump_song_listen_counts, read_song_listen_counts,\n"
            ")\n\n"
            "summary_path = Path(\"spotify_song_listen_counts.json\")\n"
            "dump_song_listen_counts(df, summary_path)\n"
            "song_summary = read_song_listen_counts(summary_path)\n"
            "song_summary.head()\n"
        ),
        markdown_cell("# Spotify API and collage\n"),
        api_auth,
        code_cell(
            "from flower_tools import safe_filename, spotify_collage, spotify_items\n\n"
            "top_tracks = spotify_items(sp, \"current_user_top_tracks\")\n"
            "print(f\"Found {len(top_tracks)} top tracks\")\n"
        ),
        artwork_download,
        api_collage,
    ],
}

(NOTEBOOKS / "Spotify Combined.ipynb").write_text(
    json.dumps(combined, ensure_ascii=False, indent=1) + "\n",
    encoding="utf-8",
)

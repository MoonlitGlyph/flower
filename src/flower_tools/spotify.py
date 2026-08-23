"""Helpers for transforming and paging through Spotify API responses."""

from collections.abc import Callable
from typing import Any

import pandas as pd


def spotify_items(client: Any, method_name: str, *, limit: int = 50) -> list[dict]:
    """Fetch items from a Spotipy method with a top-level paging response."""
    method: Callable[..., dict] = getattr(client, method_name)
    page = method(limit=limit)
    items: list[dict] = []
    while page:
        items.extend(page.get("items", []))
        page = client.next(page) if page.get("next") else None
    return items


def current_user_followed_artists(client: Any, *, limit: int = 50) -> list[dict]:
    """Fetch every followed artist from Spotipy's nested artists pages."""
    response = client.current_user_followed_artists(limit=limit)
    artists: list[dict] = []
    while response:
        page = response["artists"]
        artists.extend(page.get("items", []))
        response = client.next(page) if page.get("next") else None
    return artists


def liked_to_dataframe(liked: list[dict]) -> pd.DataFrame:
    """Convert Spotipy saved-track objects to a compact DataFrame."""
    rows = []
    for item in liked:
        track = item["track"]
        rows.append(
            {
                "track_name": track["name"],
                "artists": ", ".join(a["name"] for a in track["artists"]),
                "album": track["album"]["name"],
                "added_at": item["added_at"],
                "duration_ms": track["duration_ms"],
                "explicit": track["explicit"],
                "track_id": track["id"],
            }
        )
    return pd.DataFrame(rows)

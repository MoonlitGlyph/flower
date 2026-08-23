"""Helpers for transforming and paging through Spotify API responses."""

from collections.abc import Callable
from pathlib import Path
from typing import Any

import pandas as pd


SONG_SUMMARY_COLUMNS = [
    "spotify_track_uri",
    "track_name",
    "artist_name",
    "album_name",
    "artwork_urls",
    "listen_count",
    "ms_played",
]


def summarize_song_listens(
    history: pd.DataFrame, spotify_tracks: list[dict] | None = None
) -> pd.DataFrame:
    """Aggregate history and optionally add artwork from API track objects."""
    columns = {
        "spotify_track_uri": "spotify_track_uri",
        "master_metadata_track_name": "track_name",
        "master_metadata_album_artist_name": "artist_name",
        "master_metadata_album_album_name": "album_name",
    }
    required = [*columns, "ms_played"]
    missing = sorted(set(required) - set(history.columns))
    if missing:
        raise KeyError(f"History is missing required columns: {', '.join(missing)}")

    songs = history.dropna(subset=["master_metadata_track_name"]).copy()
    summary = (
        songs.groupby(list(columns), observed=True, dropna=False)
        .agg(listen_count=("master_metadata_track_name", "size"),
             ms_played=("ms_played", "sum"))
        .reset_index()
        .rename(columns=columns)
    )
    summary["listen_count"] = summary["listen_count"].astype("int64")
    summary["ms_played"] = summary["ms_played"].fillna(0).astype("int64")
    artwork_by_uri = _spotify_artwork_urls(spotify_tracks or [])
    summary["artwork_urls"] = [
        artwork_by_uri.get(uri, {})
        for uri in summary["spotify_track_uri"].astype("object")
    ]
    return summary[SONG_SUMMARY_COLUMNS].sort_values(
        ["listen_count", "artist_name", "track_name"],
        ascending=[False, True, True],
        na_position="last",
        ignore_index=True,
    )


def dump_song_listen_counts(
    history: pd.DataFrame,
    path: Path | str,
    spotify_tracks: list[dict] | None = None,
) -> pd.DataFrame:
    """Write a JSON song-listen summary and return the summarized frame."""
    summary = summarize_song_listens(history, spotify_tracks=spotify_tracks)
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(
        summary.to_json(orient="records", indent=2), encoding="utf-8"
    )
    return summary


def read_song_listen_counts(path: Path | str) -> pd.DataFrame:
    """Read a JSON song-listen summary produced by the dump helper."""
    summary = pd.read_json(Path(path), orient="records")
    missing = sorted(set(SONG_SUMMARY_COLUMNS) - set(summary.columns))
    if missing:
        raise ValueError(f"Summary is missing required columns: {', '.join(missing)}")
    return summary[SONG_SUMMARY_COLUMNS]


def _spotify_artwork_urls(tracks: list[dict]) -> dict[str, dict[str, str]]:
    """Index every album-art size already present in API track objects."""
    artwork: dict[str, dict[str, str]] = {}
    for track in tracks:
        uri = track.get("uri")
        if not uri and track.get("id"):
            uri = f'spotify:track:{track["id"]}'
        if not uri:
            continue
        images = track.get("album", {}).get("images", [])
        artwork[uri] = {
            f'{image.get("width")}x{image.get("height")}': image["url"]
            for image in images
            if image.get("url")
        }
    return artwork


def sort_spotify_tracks_by_listen_count(
    tracks: list[dict], summary: pd.DataFrame
) -> list[dict]:
    """Copy and sort API tracks by history listens, adding ``listen_count``."""
    uri_counts = (
        summary.dropna(subset=["spotify_track_uri"])
        .groupby("spotify_track_uri")["listen_count"]
        .sum()
        .to_dict()
    )
    name_counts = (
        summary.dropna(subset=["track_name", "artist_name"])
        .assign(
            _track=lambda frame: frame["track_name"].str.casefold(),
            _artist=lambda frame: frame["artist_name"].str.casefold(),
        )
        .groupby(["_track", "_artist"])["listen_count"]
        .sum()
        .to_dict()
    )

    def count(track: dict) -> int:
        uri = track.get("uri")
        if not uri and track.get("id"):
            uri = f'spotify:track:{track["id"]}'
        if uri in uri_counts:
            return int(uri_counts[uri])
        artists = track.get("artists", [])
        artist = artists[0].get("name", "") if artists else ""
        return int(name_counts.get(
            (str(track.get("name", "")).casefold(), artist.casefold()), 0
        ))

    counted_tracks = [dict(track, listen_count=count(track)) for track in tracks]
    return sorted(
        counted_tracks,
        key=lambda track: (
            -track["listen_count"],
            track.get("artists", [{}])[0].get("name", "").casefold(),
            track.get("name", "").casefold(),
        ),
    )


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

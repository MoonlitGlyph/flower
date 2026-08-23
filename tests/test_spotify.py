import pandas as pd

from flower_tools import (
    current_user_followed_artists,
    dump_song_listen_counts,
    liked_to_dataframe,
    read_song_listen_counts,
    sort_spotify_tracks_by_listen_count,
    spotify_items,
)


class FakeClient:
    def current_user_playlists(self, limit):
        assert limit == 50
        return {"items": [{"id": "one"}], "next": "next-page"}

    def next(self, page):
        return {"items": [{"id": "two"}], "next": None}


class FakeFollowedArtistsClient:
    def current_user_followed_artists(self, limit):
        assert limit == 50
        return {"artists": {"items": [{"id": "one"}], "next": "next-page"}}

    def next(self, page):
        return {"artists": {"items": [{"id": "two"}], "next": None}}


def test_spotify_items_follows_pages():
    assert spotify_items(FakeClient(), "current_user_playlists") == [
        {"id": "one"}, {"id": "two"}
    ]


def test_current_user_followed_artists_handles_nested_pages():
    assert current_user_followed_artists(FakeFollowedArtistsClient()) == [
        {"id": "one"}, {"id": "two"}
    ]


def test_liked_to_dataframe_flattens_tracks():
    frame = liked_to_dataframe([{"added_at": "now", "track": {
        "name": "Song", "artists": [{"name": "Artist"}],
        "album": {"name": "Album"}, "duration_ms": 123,
        "explicit": False, "id": "track-id",
    }}])
    assert frame.loc[0, "artists"] == "Artist"
    assert frame.loc[0, "track_id"] == "track-id"


def test_song_listen_summary_round_trip_and_track_sorting(tmp_path):
    history = pd.DataFrame({
        "spotify_track_uri": ["spotify:track:b", "spotify:track:a", "spotify:track:b"],
        "master_metadata_track_name": ["Second", "First", "Second"],
        "master_metadata_album_artist_name": ["Artist", "Artist", "Artist"],
        "master_metadata_album_album_name": ["Album", "Album", "Album"],
        "ms_played": [100, 200, 300],
    })
    path = tmp_path / "song-listens.json"
    dumped = dump_song_listen_counts(history, path)
    loaded = read_song_listen_counts(path)
    assert loaded.to_dict("records") == dumped.to_dict("records")
    assert loaded.loc[0, "spotify_track_uri"] == "spotify:track:b"
    assert loaded.loc[0, "listen_count"] == 2

    tracks = [
        {"uri": "spotify:track:a", "name": "First", "artists": [{"name": "Artist"}]},
        {"uri": "spotify:track:b", "name": "Second", "artists": [{"name": "Artist"}]},
    ]
    sorted_tracks = sort_spotify_tracks_by_listen_count(tracks, loaded)
    assert sorted_tracks[0]["name"] == "Second"
    assert sorted_tracks[0]["listen_count"] == 2
    assert sorted_tracks[1]["listen_count"] == 1
    assert "listen_count" not in tracks[0]


def test_song_summary_can_include_every_artwork_size(tmp_path):
    history = pd.DataFrame({
        "spotify_track_uri": ["spotify:track:a"],
        "master_metadata_track_name": ["First"],
        "master_metadata_album_artist_name": ["Artist"],
        "master_metadata_album_album_name": ["Album"],
        "ms_played": [200],
    })
    history["spotify_track_uri"] = history["spotify_track_uri"].astype("category")
    spotify_tracks = [{
        "uri": "spotify:track:a",
        "album": {"images": [
            {"url": "https://images/a/large", "width": 640, "height": 640},
            {"url": "https://images/a/small", "width": 64, "height": 64},
        ]},
    }]
    summary = dump_song_listen_counts(
        history, tmp_path / "summary.json", spotify_tracks=spotify_tracks
    )
    assert summary.loc[0, "artwork_urls"] == {
        "640x640": "https://images/a/large",
        "64x64": "https://images/a/small",
    }

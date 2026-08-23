from flower_tools import current_user_followed_artists, liked_to_dataframe, spotify_items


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

import numpy as np
import pytest

from flower_tools import save_spotify_collages, spotify_collage


def test_spotify_collage_builds_expected_canvas_without_artwork():
    collage = spotify_collage(
        [(None, "First"), (None, "Second")],
        columns=2,
        tile_size=40,
        gap=2,
    )
    assert collage.shape == (44, 86, 3)
    assert collage.dtype == np.uint8


def test_spotify_collage_rejects_invalid_layout():
    with pytest.raises(ValueError, match="at least one"):
        spotify_collage([])
    with pytest.raises(ValueError, match="columns"):
        spotify_collage([(None, "Cover")], columns=0)


def test_save_spotify_collages_writes_full_and_preview(tmp_path):
    full_path = tmp_path / "full.png"
    preview_path = tmp_path / "preview.png"
    full, preview = save_spotify_collages(
        [(None, "First"), (None, "Second")],
        full_path,
        preview_path,
        tile_size=40,
        gap=2,
    )
    assert full.shape == (86, 44, 3)
    assert preview.shape == (44, 212, 3)
    assert full_path.exists()
    assert preview_path.exists()

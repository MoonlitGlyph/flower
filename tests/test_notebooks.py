import ast
import json
import re
from pathlib import Path


REMOVED_DEFINITIONS = {
    "clean_categories", "compute_month_hour_heatmap", "liked_to_dataframe",
    "plot_artist_barh", "plot_hourly_bars", "plot_month_heatmap_grid",
    "plot_monthly_series", "rainbow", "rainbow_colors", "read_glob_pd",
    "safe_filename", "spotify_collage", "spotify_items", "string_to_bool",
    "worksheet_to_pandas",
}


def test_notebook_code_is_parseable_and_shared_definitions_are_removed():
    notebooks = sorted(Path("notebooks").glob("*.ipynb"))
    assert len(notebooks) == 7
    for path in notebooks:
        notebook = json.loads(path.read_text(encoding="utf-8"))
        assert all(
            "".join(cell.get("source", [])).strip() or cell.get("outputs")
            for cell in notebook["cells"]
        )
        assert all(
            not "".join(cell.get("source", [])).endswith("\n")
            for cell in notebook["cells"]
        )
        flower_import_cells = []
        for cell_index, cell in enumerate(notebook["cells"]):
            if cell["cell_type"] != "code":
                continue
            source = "".join(cell.get("source", []))
            assert not re.search(r"\n[ \t]*\n(?:[ \t]*\n)+", source)
            parseable = "\n".join(
                "pass" if line.lstrip().startswith(("!", "%")) else line
                for line in source.splitlines()
            )
            tree = ast.parse(parseable, filename=f"{path}:cell")
            if any(isinstance(node, ast.ImportFrom) and node.module == "flower_tools"
                   for node in tree.body):
                flower_import_cells.append(cell_index)
            definitions = {
                node.name for node in tree.body if isinstance(node, ast.FunctionDef)
            }
            assert not definitions & REMOVED_DEFINITIONS
        notebook_source = "".join(
            "".join(cell.get("source", [])) for cell in notebook["cells"]
        )
        if flower_import_cells:
            first_source = "".join(notebook["cells"][0]["source"])
            assert flower_import_cells == [0]
            assert "git+https://github.com/MoonlitGlyph/flower.git" in first_source
            assert not first_source.endswith("\n")
        else:
            assert "git+https://github.com/MoonlitGlyph/flower.git" not in notebook_source
        if path.name == "Analysis.ipynb":
            assert "cat_cols =" in notebook_source
            assert "cdf = one_hot" in notebook_source
        if path.name == "Spotify API.ipynb":
            assert "dump_song_listen_counts(df, summary_path)" in notebook_source
            assert "song_summary = read_song_listen_counts(summary_path)" in notebook_source
            assert "sort_spotify_tracks_by_listen_count(" in notebook_source
            assert 'spotify_items(sp, "current_user_top_tracks")' in notebook_source
            assert 'spotify_items(sp, "current_user_top_artists")' in notebook_source
            assert "artist_artwork = download_spotify_artwork(" in notebook_source
            assert "track_artwork = download_spotify_artwork(" in notebook_source
            assert notebook_source.count("save_spotify_collages(") == 3
            downloader_position = notebook_source.index("def download_spotify_artwork")
            assert downloader_position < notebook_source.index("track_artwork =")
            assert downloader_position < notebook_source.index("sorted_artwork =")
            assert downloader_position < notebook_source.index("artist_artwork =")
            assert 'collage_zip_path = Path("spotify_collages.zip")' in notebook_source
            for collage_name in (
                "tracks_collage.png", "tracks_preview.png",
                "sorted_collage.png", "sorted_preview.png",
                "artists_collage.png", "artists_preview.png",
            ):
                assert collage_name in notebook_source
            assert "listens_by_month" not in notebook_source
            assert "liked_to_dataframe" not in notebook_source
        if path.name == "Song Flower.ipynb":
            assert "COVERS_DIR" not in notebook_source
            assert "download_cover" not in notebook_source
            assert "download_covers" not in notebook_source
            assert "make_cover_grid" not in notebook_source

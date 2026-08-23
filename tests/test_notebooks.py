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

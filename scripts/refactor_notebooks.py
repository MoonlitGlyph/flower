"""Apply the repeatable Flower Tools refactor to the supplied notebooks."""

import ast
import json
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
NOTEBOOKS = ROOT / "notebooks"
INSTALL_SOURCE = [
    "# Install Flower Tools from its GitHub repository.\n",
    "!pip install -q git+https://github.com/MoonlitGlyph/flower.git",
]
ANALYSIS_CATEGORY_SOURCE = """print(df[base_cols].dtypes)
print(df.shape, end='\\n\\n')

# Infer all category names from Content
content = df["Content"]
cat_cols = sorted({label for labels in content for label in labels})
print(f"Category Count:", len(cat_cols))
print(f"Categories:", *cat_cols)

# Create fresh one-hot / multi-hot columns from Content
one_hot = (
    pd.get_dummies(content.explode())
    .groupby(level=0)
    .max()
    .astype(bool)
    .reindex(df.index, fill_value=0)
)

assert df.index.equals(one_hot.index)
cdf = one_hot"""


def source(cell):
    return "".join(cell.get("source", []))


def set_source(cell, value):
    cell["source"] = value.splitlines(keepends=True)


def add_import(value, statement):
    """Add an import block once, including on repeated script runs."""
    while value.startswith(statement + "\n" + statement):
        value = value[len(statement) + 1:]
    return value if value.startswith(statement) else statement + "\n" + value


def remove_defs(value, names):
    lines = value.splitlines(keepends=True)
    parseable = "".join(
        ("pass\n" if line.lstrip().startswith(("!", "%")) else line)
        for line in lines
    )
    tree = ast.parse(parseable)
    ranges = [(node.lineno - 1, node.end_lineno)
              for node in tree.body
              if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
              and node.name in names]
    for start, end in reversed(ranges):
        del lines[start:end]
    return "".join(lines).lstrip("\n")


def consolidate_shared_imports(cells):
    """Move every flower_tools import into the initial installation cell."""
    imported_names = set()
    for cell in cells:
        if cell.get("cell_type") != "code":
            continue
        value = source(cell)
        lines = value.splitlines(keepends=True)
        parseable = "".join(
            ("pass\n" if line.lstrip().startswith(("!", "%")) else line)
            for line in lines
        )
        tree = ast.parse(parseable)
        ranges = []
        for node in tree.body:
            if isinstance(node, ast.ImportFrom) and node.module == "flower_tools":
                imported_names.update(alias.name for alias in node.names)
                ranges.append((node.lineno - 1, node.end_lineno))
        for start, end in reversed(ranges):
            del lines[start:end]
        set_source(cell, "".join(lines).lstrip("\n"))

    consolidated = ""
    if imported_names:
        consolidated = (
            "\nfrom flower_tools import (\n"
            + "".join(f"    {name},\n" for name in sorted(imported_names))
            + ")"
        )
    else:
        if cells and "git+https://github.com/MoonlitGlyph/flower.git" in source(cells[0]):
            del cells[0]
        return
    cells[0]["source"] = [*INSTALL_SOURCE, *consolidated.splitlines(keepends=True)]


def install_cell():
    return {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": INSTALL_SOURCE,
    }


def find_cell(cells, needle):
    return next((cell for cell in cells if needle in source(cell)), None)


def remove_added_drive_mounts(cells):
    """Remove mount cells previously inserted by this refactor."""
    cells[:] = [cell for cell in cells if "colab_drive.mount" not in source(cell)]


def refactor(path):
    notebook = json.loads(path.read_text(encoding="utf-8"))
    cells = notebook["cells"]
    if (not cells
            or "pip install -q git+https://github.com/" not in source(cells[0])):
        cells.insert(0, install_cell())

    name = path.name
    if name == "Analysis.ipynb":
        cell = find_cell(cells, "def worksheet_to_pandas")
        if cell:
            statement = ("from flower_tools import (\n"
                         "    clean_categories, string_to_bool, worksheet_to_pandas,\n"
                         ")\n")
            set_source(cell, add_import(remove_defs(source(cell),
                       {"clean_categories", "string_to_bool", "worksheet_to_pandas"}),
                       statement))
        cell = find_cell(cells, "def rainbow_colors")
        if cell:
            set_source(cell, "from flower_tools import rainbow, rainbow_colors\n")
        if not find_cell(cells, "cat_cols ="):
            cell = next(
                (candidate for candidate in cells
                 if candidate.get("metadata", {}).get("id") == "AK8dFuPbOJxx"),
                None,
            )
            if cell:
                set_source(cell, ANALYSIS_CATEGORY_SOURCE)

    elif name == "Song Flower.ipynb":
        cell = find_cell(cells, "def read_glob_pd")
        if cell:
            set_source(cell, "from flower_tools import read_glob_pd\n\n" +
                       remove_defs(source(cell), {"read_glob_pd"}))
        cell = find_cell(cells, "def safe_filename")
        if cell:
            set_source(cell, "from flower_tools import safe_filename\n\n" +
                       remove_defs(source(cell), {"safe_filename"}))
        cell = find_cell(cells, "def download_cover")
        if cell:
            set_source(cell, "")
        cell = find_cell(cells, "def make_cover_grid")
        if cell:
            set_source(cell, "")
        cell = find_cell(cells, 'COVERS_DIR = Path("covers")')
        if cell:
            set_source(cell, "")
        for notebook_cell in cells:
            value = source(notebook_cell)
            value = value.replace("import re\n", "")
            value = value.replace("import unicodedata\n", "")
            value = value.replace("    download_cover,\n", "")
            value = value.replace("    download_covers,\n", "")
            value = value.replace("    make_cover_grid,\n", "")
            set_source(notebook_cell, value)

    elif name == "Spotify.ipynb":
        cell = find_cell(cells, "def read_glob_pd")
        if cell:
            set_source(cell, "from flower_tools import read_glob_pd\n\n" +
                       remove_defs(source(cell), {"read_glob_pd"}))
        cell = find_cell(cells, "def plot_monthly_series")
        if cell:
            set_source(cell, "from flower_tools import (\n"
                       "    plot_artist_barh, plot_hourly_bars, plot_monthly_series,\n"
                       ")\n")
        cell = find_cell(cells, "def compute_month_hour_heatmap")
        if cell:
            set_source(cell, "from flower_tools import (\n"
                       "    compute_month_hour_heatmap, plot_month_heatmap_grid,\n"
                       ")\n")

    elif name == "Spotify API.ipynb":
        cell = find_cell(cells, "def current_user_followed_artists")
        if cell:
            set_source(cell,
                       "from flower_tools import current_user_followed_artists, spotify_items\n")
        replacements = {
            "current_user_followed_artists()": "current_user_followed_artists(sp)",
            "spotify_items(sp, \"current_user_followed_artists\")":
                "current_user_followed_artists(sp)",
            "current_user_playlists()": "spotify_items(sp, \"current_user_playlists\")",
            "current_user_saved_tracks()": "spotify_items(sp, \"current_user_saved_tracks\")",
            "current_user_top_tracks()": "spotify_items(sp, \"current_user_top_tracks\")",
            "current_user_top_artists()": "spotify_items(sp, \"current_user_top_artists\")",
        }
        for notebook_cell in cells:
            calls = source(notebook_cell)
            for old, new in replacements.items():
                calls = calls.replace(old, new)
            set_source(notebook_cell, calls)
        cell = find_cell(cells, "current_user_followed_artists(sp)")
        if cell:
            set_source(cell,
                       "from flower_tools import current_user_followed_artists\n\n"
                       + source(cell))
        cell = find_cell(cells, "def liked_to_dataframe")
        if cell:
            set_source(cell, "from flower_tools import liked_to_dataframe\n")
        cell = find_cell(cells, "def _safe_filename")
        if cell:
            artwork = remove_defs(source(cell), {"_safe_filename"})
            artwork = artwork.replace("_safe_filename(stem)",
                                      "safe_filename(stem, casefold=False)")
            set_source(cell, "from flower_tools import safe_filename\n\n" + artwork)
        cell = find_cell(cells, "def spotify_collage")
        if cell:
            artwork = remove_defs(
                source(cell),
                {"spotify_collage", "_cover_resize", "_wrap_text",
                 "_draw_text_overlay"},
            )
            artwork = artwork.replace("import numpy as np\n", "")
            artwork = artwork.replace("import re\n", "")
            artwork = artwork.replace("import unicodedata\n", "")
            set_source(cell, "from flower_tools import spotify_collage\n\n" + artwork)

    consolidate_shared_imports(cells)
    remove_added_drive_mounts(cells)
    for cell in cells:
        value = source(cell)
        if cell.get("cell_type") == "code":
            value = re.sub(r"\n[ \t]*\n(?:[ \t]*\n)+", "\n\n", value)
        set_source(cell, value.rstrip())
    notebook["cells"] = [
        cell for cell in cells
        if source(cell).strip() or cell.get("outputs")
    ]
    path.write_text(json.dumps(notebook, ensure_ascii=False, indent=1) + "\n",
                    encoding="utf-8")


for notebook_path in sorted(NOTEBOOKS.glob("*.ipynb")):
    refactor(notebook_path)

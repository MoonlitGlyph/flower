"""Album-art downloading and grid rendering."""

from math import ceil, sqrt
from pathlib import Path
from typing import Iterable

import requests
from PIL import Image, ImageDraw, ImageFont

from .files import safe_filename


def download_cover(
    url: str, artist: object, album: object, *, covers_dir: Path | str = "covers",
    overwrite: bool = False,
) -> Path:
    """Download an album cover and return its local path."""
    artist_dir = Path(covers_dir) / safe_filename(artist)
    artist_dir.mkdir(parents=True, exist_ok=True)
    output_path = artist_dir / f"{safe_filename(album)}.jpg"
    if output_path.exists() and not overwrite:
        return output_path
    response = requests.get(url, timeout=30)
    response.raise_for_status()
    output_path.write_bytes(response.content)
    return output_path


def download_covers(items: Iterable[dict], *, covers_dir: Path | str = "covers",
                    overwrite: bool = False) -> list[Path]:
    """Download dictionaries containing ``url``, ``artist``, and ``album``."""
    return [download_cover(item["url"], item["artist"], item["album"],
                           covers_dir=covers_dir, overwrite=overwrite)
            for item in items]


def _cover_font(size: int):
    try:
        return ImageFont.truetype("DejaVuSans-Bold.ttf", size)
    except OSError:
        return ImageFont.load_default()


def _fit_cover(image: Image.Image, size: int) -> Image.Image:
    image = image.convert("RGB")
    scale = max(size / image.width, size / image.height)
    resized = image.resize((round(image.width * scale), round(image.height * scale)),
                           Image.Resampling.LANCZOS)
    left = (resized.width - size) // 2
    top = (resized.height - size) // 2
    return resized.crop((left, top, left + size, top + size))


def _wrap_overlay_text(draw, text: object, font, max_width: int) -> list[str]:
    words = str(text).split()
    if not words:
        return []
    lines, line = [], words[0]
    for word in words[1:]:
        candidate = f"{line} {word}"
        bbox = draw.textbbox((0, 0), candidate, font=font)
        if bbox[2] - bbox[0] <= max_width:
            line = candidate
        else:
            lines.append(line)
            line = word
    return [*lines, line]


def make_cover_grid(
    items, output_path: Path | str, *, tile_size: int = 512, spacing: int = 0,
    base_colour="#000000", text_colour="#ffffff",
    overlay_colour=(0, 0, 0, 150), text_padding: int = 24,
    font_size: int = 36,
) -> Image.Image:
    """Create, save, and return a square labeled cover-art grid."""
    items = list(items)
    if not items:
        raise ValueError("items must contain at least one cover")
    if spacing < 0:
        raise ValueError("spacing cannot be negative")
    side = ceil(sqrt(len(items)))
    canvas_size = side * tile_size + (side - 1) * spacing
    canvas = Image.new("RGB", (canvas_size, canvas_size), base_colour)
    font = _cover_font(font_size)
    for index, (cover, label) in enumerate(items):
        source = cover if isinstance(cover, Image.Image) else Image.open(cover)
        tile = _fit_cover(source, tile_size)
        draw = ImageDraw.Draw(tile, "RGBA")
        lines = _wrap_overlay_text(draw, label, font, tile_size - text_padding * 2)
        if lines:
            boxes = [draw.textbbox((0, 0), line, font=font) for line in lines]
            heights = [box[3] - box[1] for box in boxes]
            line_gap = max(4, font_size // 6)
            overlay_top = max(0, tile_size - (sum(heights) +
                              line_gap * (len(lines) - 1) + text_padding * 2))
            draw.rectangle((0, overlay_top, tile_size, tile_size), fill=overlay_colour)
            y = overlay_top + text_padding
            for line, box, height in zip(lines, boxes, heights):
                draw.text((text_padding, y - box[1]), line, font=font, fill=text_colour)
                y += height + line_gap
        row, col = divmod(index, side)
        canvas.paste(tile, (col * (tile_size + spacing), row * (tile_size + spacing)))
    destination = Path(output_path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    kwargs = {"quality": 95} if destination.suffix.lower() in {".jpg", ".jpeg"} else {}
    canvas.save(destination, **kwargs)
    return canvas

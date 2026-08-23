"""OpenCV-based Spotify artwork collages."""

from collections.abc import Iterable
from math import isqrt
from pathlib import Path

import cv2
import numpy as np
from tqdm.auto import tqdm


def spotify_collage(
    artwork: Iterable[tuple[Path | str | None, str]],
    n: int = 20,
    columns: int = 5,
    tile_size: int = 300,
    gap: int = 10,
    base_colour: tuple[int, int, int] = (255, 255, 255),
    overlay_colour: tuple[int, int, int] = (0, 0, 0),
    overlay_alpha: float = 0.60,
    text_colour: tuple[int, int, int] = (255, 255, 255),
) -> np.ndarray:
    """Create a labeled BGR collage from local artwork paths."""
    selected = list(artwork)[:n]
    if not selected:
        raise ValueError("artwork must contain at least one item")
    if columns < 1:
        raise ValueError("columns must be at least 1")
    if gap < 0:
        raise ValueError("gap cannot be negative")

    rows = (len(selected) + columns - 1) // columns
    collage = np.full(
        (rows * tile_size + (rows + 1) * gap,
         columns * tile_size + (columns + 1) * gap, 3),
        base_colour,
        dtype=np.uint8,
    )
    for index, (image_path, title) in enumerate(
        tqdm(selected, desc="Building collage", unit="item")
    ):
        row, col = divmod(index, columns)
        x = gap + col * (tile_size + gap)
        y = gap + row * (tile_size + gap)
        tile = np.full((tile_size, tile_size, 3), base_colour, dtype=np.uint8)
        if image_path is not None:
            image = cv2.imread(str(image_path), cv2.IMREAD_COLOR)
            if image is not None:
                tile = _cover_resize(image, tile_size, tile_size)
        _draw_text_overlay(
            tile,
            title,
            text_colour=text_colour,
            overlay_colour=overlay_colour,
            overlay_alpha=overlay_alpha,
        )
        collage[y:y + tile_size, x:x + tile_size] = tile
    return collage


def save_spotify_collages(
    artwork: Iterable[tuple[Path | str | None, str]],
    full_output_path: Path | str,
    preview_output_path: Path | str,
    *,
    preview_n: int = 25,
    preview_columns: int = 5,
    tile_size: int = 300,
    gap: int = 10,
    base_colour: tuple[int, int, int] = (255, 255, 255),
) -> tuple[np.ndarray, np.ndarray]:
    """Build and save full and preview Spotify artwork collages."""
    artwork = list(artwork)
    if not artwork:
        raise ValueError("artwork must contain at least one item")

    full_collage = spotify_collage(
        artwork,
        n=len(artwork),
        columns=max(1, isqrt(len(artwork))),
        tile_size=tile_size,
        gap=gap,
        base_colour=base_colour,
    )
    preview = spotify_collage(
        artwork,
        n=min(preview_n, len(artwork)),
        columns=preview_columns,
        tile_size=tile_size,
        gap=gap,
        base_colour=base_colour,
    )

    full_path = Path(full_output_path)
    preview_path = Path(preview_output_path)
    full_path.parent.mkdir(parents=True, exist_ok=True)
    preview_path.parent.mkdir(parents=True, exist_ok=True)
    if not cv2.imwrite(str(full_path), full_collage):
        raise OSError(f"Failed to write collage: {full_path}")
    if not cv2.imwrite(str(preview_path), preview):
        raise OSError(f"Failed to write collage: {preview_path}")
    return full_collage, preview


def _cover_resize(image: np.ndarray, target_width: int,
                  target_height: int) -> np.ndarray:
    """Resize and center-crop an image without stretching it."""
    height, width = image.shape[:2]
    scale = max(target_width / width, target_height / height)
    resized_width = int(round(width * scale))
    resized_height = int(round(height * scale))
    interpolation = cv2.INTER_AREA if scale < 1 else cv2.INTER_CUBIC
    resized = cv2.resize(
        image, (resized_width, resized_height), interpolation=interpolation
    )
    x0 = (resized_width - target_width) // 2
    y0 = (resized_height - target_height) // 2
    return resized[y0:y0 + target_height, x0:x0 + target_width]


def _wrap_text(
    text: object,
    max_width: int,
    font: int = cv2.FONT_HERSHEY_SIMPLEX,
    font_scale: float = 0.55,
    thickness: int = 1,
) -> list[str]:
    lines: list[str] = []
    current_line = ""
    for word in str(text).split():
        candidate = f"{current_line} {word}".strip()
        width = cv2.getTextSize(candidate, font, font_scale, thickness)[0][0]
        if width <= max_width:
            current_line = candidate
        else:
            if current_line:
                lines.append(current_line)
            current_line = word
    if current_line:
        lines.append(current_line)
    return lines[:3]


def _draw_text_overlay(
    image: np.ndarray,
    text: object,
    *,
    text_colour: tuple[int, int, int] = (255, 255, 255),
    overlay_colour: tuple[int, int, int] = (0, 0, 0),
    overlay_alpha: float = 0.60,
    padding: int = 12,
    font: int = cv2.FONT_HERSHEY_SIMPLEX,
    font_scale: float = 0.55,
    thickness: int = 1,
    line_height: int = 22,
) -> None:
    """Draw wrapped text over the bottom of an artwork tile."""
    height, width = image.shape[:2]
    lines = _wrap_text(text, width - 2 * padding, font, font_scale, thickness)
    if not lines:
        return
    overlay_top = max(0, height - (2 * padding + line_height * len(lines)))
    overlay = image.copy()
    cv2.rectangle(overlay, (0, overlay_top), (width, height),
                  overlay_colour, thickness=-1)
    cv2.addWeighted(overlay, overlay_alpha, image, 1.0 - overlay_alpha,
                    0, dst=image)
    baseline_y = overlay_top + padding + 16
    for index, line in enumerate(lines):
        cv2.putText(image, line, (padding, baseline_y + index * line_height),
                    font, font_scale, text_colour, thickness, cv2.LINE_AA)

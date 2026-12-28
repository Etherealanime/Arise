"""Low-level 64x64 Minecraft skin layout + crisp pixel-art drawing helpers."""
from __future__ import annotations

import random
from PIL import Image

from arise_palette import palette

from skin_layout import SKIN_RECTS, SKIN_FACES


def rect(part: str, face: str) -> tuple[int, int, int, int]:
    return SKIN_RECTS[part][face]


def rgba(value, alpha: int = 255) -> tuple[int, int, int, int]:
    """Accept '#rrggbb', '#rrggbbaa' or an existing RGBA/RGB tuple."""
    if isinstance(value, tuple):
        if len(value) == 4:
            return value  # type: ignore[return-value]
        return (value[0], value[1], value[2], alpha)  # type: ignore[index]
    if isinstance(value, str):
        v = value.lstrip("#")
        if len(v) == 8:
            return (int(v[0:2], 16), int(v[2:4], 16), int(v[4:6], 16), int(v[6:8], 16))
        return (int(v[0:2], 16), int(v[2:4], 16), int(v[4:6], 16), alpha)
    raise TypeError(value)


def col(key: str, alpha: int = 255) -> tuple[int, int, int, int]:
    return rgba(palette()["colors"][key], alpha)


def fill(img: Image.Image, rect_, color) -> None:
    x, y, w, h = rect_
    c = rgba(color)
    img.paste(c, (x, y, x + w, y + h))


def px(img: Image.Image, x: int, y: int, color) -> None:
    img.putpixel((x, y), rgba(color))


def paint_grid(img: Image.Image, rect_, rows: list[str], pal: dict) -> None:
    """Paint an ASCII pixel grid. '.' leaves the underlying pixel untouched."""
    x0, y0, w, h = rect_
    assert len(rows) == h, f"grid height {len(rows)} != {h} for {rect_}"
    for j, row in enumerate(rows):
        assert len(row) == w, f"grid width {len(row)} != {w} at row {j}: {row!r}"
        for i, ch in enumerate(row):
            if ch == '.':
                continue
            if ch not in pal:
                raise KeyError(f"grid char {ch!r} missing from palette (row {j}: {row!r})")
            img.putpixel((x0 + i, y0 + j), rgba(pal[ch]))


def paint_pattern(img: Image.Image, rect_, tile: list[str], pal: dict, offset_x: int = 0, offset_y: int = 0) -> None:
    """Tile an ASCII pattern across a face region."""
    x0, y0, w, h = rect_
    th, tw = len(tile), len(tile[0])
    for j in range(h):
        row = tile[(j + offset_y) % th]
        for i in range(w):
            ch = row[(i + offset_x) % tw]
            if ch == ".":
                continue
            img.putpixel((x0 + i, y0 + j), rgba(pal[ch]))


def outline(img: Image.Image, color=(4, 5, 10, 255), diagonal: bool = False) -> None:
    """Add a crisp 1px outer outline around opaque pixels."""
    w, h = img.size
    src = img.load()
    add = []
    nbrs = [(-1, 0), (1, 0), (0, -1), (0, 1)]
    if diagonal:
        nbrs += [(-1, -1), (1, -1), (-1, 1), (1, 1)]
    for y in range(h):
        for x in range(w):
            if src[x, y][3] != 0:
                continue
            for dx, dy in nbrs:
                nx, ny = x + dx, y + dy
                if 0 <= nx < w and 0 <= ny < h and src[nx, ny][3] > 0:
                    add.append((x, y))
                    break
    for x, y in add:
        src[x, y] = rgba(color)


def new_skin() -> Image.Image:
    return Image.new("RGBA", (64, 64), (0, 0, 0, 0))


def save_skin(img: Image.Image, name: str, out_dir) -> None:
    from pathlib import Path
    p = Path(out_dir) / name
    img.save(p, "PNG")
    print(f"  skin  {name:28s} {img.size[0]}x{img.size[1]}  {p.stat().st_size} bytes")


# Common cloth / plate tiling helpers ------------------------------------------------

CLOTH_TILE = [
    "baab",
    "baab",
    "zbbz",
    "zbbz",
]

PLATE_TILE = [
    "aMMa",
    "aAAa",
    "zAAz",
    "zzzz",
]

SCALE_TILE = [
    "bBbd",
    "BBbD",
    "dbbB",
    "DdDB",
]

DARK_TILE = [
    "dDmD",
    "dDDd",
    "DdmD",
    "ddDd",
]


def mirror_rows(rows: list[str]) -> list[str]:
    return [r[::-1] for r in rows]

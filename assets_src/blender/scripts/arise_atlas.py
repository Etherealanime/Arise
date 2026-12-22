"""Shared atlas layout + per-weapon baked pixel-art texture generators.

Plain-Python module (PIL only) so both the texture generator and Blender's
bundled Python can import it.
"""
from __future__ import annotations

from pathlib import Path

from PIL import Image

from arise_palette import palette, BAKED_TEX_DIR
from arise_atlas_layout import (  # noqa: F401  (re-exported layout tables)
    TILE, COLS, ROWS, ATLAS_W, ATLAS_H, MATERIAL_TILES, atlas_material_names,
    tile_uv_rect, WEAPONS, WEAPON_SLOT_KEYS, WEAPON_QUAD_UV,
)


def _rgb(hexstr: str) -> tuple[int, int, int]:
    v = hexstr.lstrip("#")
    return int(v[0:2], 16), int(v[2:4], 16), int(v[4:6], 16)


def _mix(a, b, t):
    return tuple(max(0, min(255, int(round(a[i] * (1 - t) + b[i] * t)))) for i in range(3))


def tile_pixels(mat_name: str, base_hex: str, spec: dict) -> Image.Image:
    """Create one crisp 16x16 pixel-art swatch tile for a material."""
    base = _rgb(base_hex)
    hi = _mix(base, (255, 255, 255), 0.34)
    hi2 = _mix(base, (255, 255, 255), 0.62)
    lo = _mix(base, (5, 6, 12), 0.36)
    lo2 = _mix(base, (5, 6, 12), 0.62)
    img = Image.new("RGBA", (TILE, TILE), (*base, 255))
    p = img.load()
    name = mat_name
    emissive = spec.get("emissive", False)
    metallic = spec.get("metallic", 0.0) or 0.0
    rough = spec.get("roughness", 0.6)

    def s(x, y, c):
        p[x % TILE, y % TILE] = (*c, 255)

    if emissive:
        core = _mix(base, (255, 255, 255), 0.72)
        mid = _mix(base, (255, 255, 255), 0.28)
        for y in range(TILE):
            for x in range(TILE):
                dx, dy = x - 7.5, y - 7.5
                d = (abs(dx) + abs(dy)) / 16.0
                if d < 0.22:
                    c = core
                elif d < 0.42:
                    c = mid
                elif (x + y) % 4 == 0:
                    c = hi
                elif (x * 3 + y * 5) % 11 == 0:
                    c = lo
                else:
                    c = base
                s(x, y, c)
        # crackle bright arcs
        for i in range(4):
            s((i * 4 + 2) % 16, (i * 5 + 1) % 16, hi2)
            s((i * 3 + 9) % 16, (i * 4 + 7) % 16, core)
    elif "scale" in name:
        for y in range(TILE):
            for x in range(TILE):
                row = y // 4
                ox = 2 if row % 2 else 0
                cx = (x + ox) % 4
                cy = y % 4
                if cy == 0:
                    c = hi if cx in (1, 2) else lo
                elif cy == 1:
                    c = hi if cx == 0 else base
                elif cy == 2:
                    c = base if cx in (0, 1) else lo
                else:
                    c = lo2 if cx in (2, 3) else lo
                s(x, y, c)
    elif metallic > 0.6 or "steel" in name or "silver" in name or "blade" in name:
        for y in range(TILE):
            for x in range(TILE):
                d = (x + y) % 8
                if d == 0:
                    c = hi2
                elif d == 1:
                    c = hi
                elif d in (4, 5):
                    c = lo
                elif d == 6:
                    c = lo2
                else:
                    c = base
                if x in (1, 14) and y in (1, 14):
                    c = hi2
                s(x, y, c)
        # rivets at corners
        for (x, y) in [(1, 1), (14, 1), (1, 14), (14, 14)]:
            s(x, y, hi2)
    elif name in ("coat", "coat_lining", "mantle_cloth", "weapon_crimson_wrap", "shadow_void", "shadow_plate"):
        for y in range(TILE):
            for x in range(TILE):
                if name.startswith("shadow") and (x + y * 2) % 7 == 0:
                    c = _mix(base, (123, 44, 255), 0.22)
                elif name == "coat_lining" and (x + y) % 5 == 0:
                    c = hi
                elif (x % 4 == 0 and y % 2 == 0) or (y % 4 == 0 and x % 2 == 1):
                    c = lo
                elif (x + y) % 5 == 0:
                    c = hi
                else:
                    c = base
                s(x, y, c)
    elif name in ("stage_mat_training", "stage_floor_obsidian", "stage_floor_ice", "stage_stone", "stage_stone_light"):
        # big pixel slabs / grout
        for y in range(TILE):
            for x in range(TILE):
                if x in (0, 8) or y in (0, 8):
                    c = lo2
                elif x in (1, 9) or y in (1, 9):
                    c = hi
                elif (x + y) % 9 == 0:
                    c = hi if rough < 0.6 else lo
                elif (x * 2 + y) % 13 == 0:
                    c = lo
                else:
                    c = base
                s(x, y, c)
        if name == "stage_mat_training":
            for i in range(3, 13, 2):
                s(i, 3, hi2); s(i, 12, hi2)
            for j in range(4, 12):
                s(7, j, hi if j % 2 else base)
                s(8, j, lo)
    elif name in ("ice_block", "ice_shadow"):
        for y in range(TILE):
            for x in range(TILE):
                if (x - y) in (3, -4) or (x + y) == 15:
                    c = hi2
                elif x == 2 and 2 < y < 10:
                    c = hi
                elif (x * 7 + y * 3) % 17 == 0:
                    c = lo
                else:
                    c = base
                s(x, y, c)
    elif name.startswith("portal_") or name in ("arise_portal",):
        for y in range(TILE):
            for x in range(TILE):
                dx, dy = x - 7.5, y - 7.5
                ang = (dx * dx + dy * dy) ** 0.5 + (x - y) * 0.35
                c = base
                if int(ang) % 4 == 0:
                    c = hi
                elif int(ang) % 7 == 0:
                    c = hi2
                elif int(ang) % 3 == 0:
                    c = lo
                s(x, y, c)
    elif "wood" in name or name in ("gold_trim",):
        for y in range(TILE):
            for x in range(TILE):
                if x % 4 == 0:
                    c = lo2
                elif x % 4 == 1:
                    c = hi
                elif y % 5 == 0:
                    c = lo
                else:
                    c = base
                if name == "gold_trim" and ((x + y) % 6 == 0):
                    c = hi2
                s(x, y, c)
    else:
        # default: cloth / skin / organic speckle
        for y in range(TILE):
            for x in range(TILE):
                n = (x * 7 + y * 13 + (x * y) % 5) % 11
                if n == 0:
                    c = hi
                elif n == 1:
                    c = lo
                elif name.startswith("skin") and (x + y * 2) % 9 == 0:
                    c = hi2
                elif name.startswith("blood") and (x * 3 + y) % 5 == 0:
                    c = hi2
                else:
                    c = base
                s(x, y, c)
    return img


def build_atlas(out_path: Path) -> Path:
    mats = palette()["materials"]
    atlas = Image.new("RGBA", (ATLAS_W, ATLAS_H), (8, 9, 15, 255))
    for name, idx in MATERIAL_TILES.items():
        spec = mats[name]
        tile = tile_pixels(name, spec["base_color"], spec)
        atlas.paste(tile, ((idx % COLS) * TILE, (idx // COLS) * TILE))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    atlas.save(out_path, "PNG")
    return out_path


def build_weapon_atlases(out_dir: Path) -> dict[str, Path]:
    mats = palette()["materials"]
    out_dir.mkdir(parents=True, exist_ok=True)
    result = {}
    for key, spec in WEAPONS.items():
        atlas = Image.new("RGBA", (64, 64), (6, 7, 12, 255))
        for q, (mat_name, color_key) in enumerate(spec["quadrants"]):
            base_hex = palette()["colors"].get(color_key, mats.get(mat_name, {}).get("base_color", "#808080"))
            m = dict(mats.get(mat_name, {"emissive": False, "metallic": 0.0, "roughness": 0.5}))
            # ensure quadrant material uses the intended palette color
            m["base_color"] = base_hex
            if q in (1, 3):
                m["emissive"] = True
            tile = tile_pixels(mat_name + ("" if q in (0, 2) else "_glow"), base_hex, m).resize((32, 32), Image.NEAREST)
            atlas.paste(tile, ((q % 2) * 32, (q // 2) * 32))
        path = out_dir / spec["file"]
        atlas.save(path, "PNG")
        result[key] = path
    return result

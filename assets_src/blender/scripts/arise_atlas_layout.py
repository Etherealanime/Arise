"""PIL-free atlas layout tables shared by the texture generator (PIL) and the
Blender scene builders (bpy).  Keep this module importable from Blender's
bundled Python.
"""
from __future__ import annotations

from arise_palette import palette

TILE = 16
COLS = 8
ROWS = 8
ATLAS_W = TILE * COLS
ATLAS_H = TILE * ROWS


def atlas_material_names() -> list[str]:
    return list(palette()["materials"].keys())


MATERIAL_TILES: dict[str, int] = {name: i for i, name in enumerate(atlas_material_names())}
assert len(MATERIAL_TILES) <= COLS * ROWS, "atlas too small for material count"


def tile_uv_rect(name: str, inset_px: float = 1.0) -> tuple[float, float, float, float]:
    """Return (u0, v0, u1, v1) Blender-space UVs for a material's 16px atlas tile."""
    idx = MATERIAL_TILES[name]
    cx, cy = idx % COLS, idx // COLS
    x0 = cx * TILE + inset_px
    x1 = (cx + 1) * TILE - inset_px
    y0 = cy * TILE + inset_px
    y1 = (cy + 1) * TILE - inset_px
    # image y is top-down, Blender v is bottom-up
    return (x0 / ATLAS_W, 1.0 - y1 / ATLAS_H, x1 / ATLAS_W, 1.0 - y0 / ATLAS_H)


# Per-weapon 64x64 baked atlases: 2x2 quadrants of 32px.
# Quadrant order: 0 blade (top-left), 1 edge/glow (top-right), 2 guard/hilt (bottom-left), 3 rune/core (bottom-right).
WEAPONS = {
    "jinwoo_dagger": {
        "file": "tex_jinwoo_dagger.png",
        "label": "JINWOO DAGGER",
        "slots": ["dagger_blade", "dagger_blade_edge", "dagger_steel", "venom_glow"],
        "quadrants": [
            ("dagger_blade", "dagger_blade"),
            ("dagger_blade_edge", "dagger_blade_edge"),
            ("dagger_steel", "dagger_steel"),
            ("venom_glow", "venom_glow"),
        ],
    },
    "kasaka_fang": {
        "file": "tex_kasaka_fang.png",
        "label": "KASAKA FANG",
        "slots": ["weapon_silver", "weapon_kasaka_cyan_glow", "weapon_deep_crimson", "weapon_venom_glow"],
        "quadrants": [
            ("weapon_silver", "kasaka_belly"),
            ("weapon_kasaka_cyan_glow", "kasaka_cyan"),
            ("kasaka_venom", "kasaka_venom"),
            ("weapon_venom_glow", "venom_glow"),
        ],
    },
    "knight_killer": {
        "file": "tex_knight_killer.png",
        "label": "KNIGHT KILLER",
        "slots": ["weapon_silver", "weapon_electric_cyan", "weapon_obsidian", "weapon_violet_glow"],
        "quadrants": [
            ("weapon_silver", "weapon_silver"),
            ("weapon_electric_cyan", "weapon_electric_cyan"),
            ("weapon_obsidian", "weapon_obsidian"),
            ("weapon_violet_glow", "weapon_violet_glow"),
        ],
    },
    "demon_king_daggers": {
        "file": "tex_demon_king_daggers.png",
        "label": "DEMON KING DAGGERS",
        "slots": ["weapon_black_steel", "weapon_crimson_orange", "weapon_deep_crimson", "weapon_violet_glow"],
        "quadrants": [
            ("weapon_black_steel", "weapon_black_steel"),
            ("weapon_crimson_orange", "weapon_crimson_orange"),
            ("weapon_deep_crimson", "weapon_deep_crimson"),
            ("weapon_violet_glow", "weapon_violet_glow"),
        ],
    },
    "kamish_wrath": {
        "file": "tex_kamish_wrath.png",
        "label": "KAMISH WRATH",
        "slots": ["weapon_crimson", "weapon_crimson_orange", "weapon_gunmetal", "weapon_deep_crimson"],
        "quadrants": [
            ("weapon_crimson", "weapon_crimson_hi"),
            ("weapon_crimson_orange", "weapon_crimson_orange_hi"),
            ("weapon_gunmetal", "weapon_gunmetal_hi"),
            ("weapon_deep_crimson", "weapon_deep_crimson"),
        ],
    },
    "igris_longsword": {
        "file": "tex_igris_longsword.png",
        "label": "IGRIS LONGSWORD",
        "slots": ["weapon_gunmetal", "weapon_electric_cyan", "igris_silver", "weapon_kasaka_cyan_glow"],
        "quadrants": [
            ("weapon_gunmetal", "weapon_gunmetal"),
            ("weapon_electric_cyan", "weapon_silver"),
            ("igris_silver", "igris_stone"),
            ("weapon_kasaka_cyan_glow", "kasaka_cyan"),
        ],
    },
}

# weapon key -> material names in slot order (blade, edge, guard, rune)
WEAPON_SLOT_KEYS = ("blade", "edge", "guard", "rune")
WEAPON_QUAD_UV = {
    # (u0, v0, u1, v1) for each quadrant in Blender coords
    0: (0.0, 0.5, 0.5, 1.0),
    1: (0.5, 0.5, 1.0, 1.0),
    2: (0.0, 0.0, 0.5, 0.5),
    3: (0.5, 0.0, 1.0, 0.5),
}

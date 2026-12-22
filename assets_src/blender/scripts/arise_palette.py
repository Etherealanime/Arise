"""Shared palette / path helpers for the Arise Blender + pixel-art pipeline.

Usable both from plain Python (texture generator) and from Blender's bundled
Python (scene builders).  All colors come from assets_src/blender/jinwoo_palette.json,
which is itself locked to the user-supplied reference sheets only.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
PALETTE_PATH = ROOT / "assets_src/blender/jinwoo_palette.json"
RESOURCE_ASSETS = ROOT / "src/main/resources/assets/allinonemod"
ENTITY_TEX_DIR = RESOURCE_ASSETS / "textures/entity"
ITEM_TEX_DIR = RESOURCE_ASSETS / "textures/item"
BAKED_TEX_DIR = ROOT / "assets_src/blender/baked_textures"
PREVIEW_DIR = ROOT / "assets_src/blender/previews"
ANIMATION_DIR = RESOURCE_ASSETS / "player_animations"

BLENDER_DIR = ROOT / "assets_src/blender"
COMBAT_BLEND = BLENDER_DIR / "scenes/jinwoo_combat_rig.blend"
COMBAT_GLB = BLENDER_DIR / "exports/jinwoo_combat_rig.glb"
WEAPONS_BLEND = BLENDER_DIR / "weapons/arise_weapons.blend"
WEAPONS_GLB = BLENDER_DIR / "weapons/arise_weapons.glb"
BOSS_BLEND = BLENDER_DIR / "boss_fights/arise_boss_fights.blend"
BOSS_GLB = BLENDER_DIR / "boss_fights/arise_boss_fights.glb"
TRAINING_BLEND = BLENDER_DIR / "daily_training/arise_daily_training.blend"
TRAINING_GLB = BLENDER_DIR / "daily_training/arise_daily_training.glb"


def load_palette() -> dict:
    return json.loads(PALETTE_PATH.read_text(encoding="utf-8"))


_PAL = None


def palette() -> dict:
    global _PAL
    if _PAL is None:
        _PAL = load_palette()
    return _PAL


def color(key: str) -> str:
    """Return hex string from palette['colors']."""
    return palette()["colors"][key]


def hex_to_rgb(value: str) -> tuple[float, float, float]:
    v = value.lstrip("#")
    return tuple(int(v[i:i + 2], 16) / 255.0 for i in (0, 2, 4))  # type: ignore[return-value]


def hex_to_rgba(value: str, alpha: float = 1.0) -> tuple[float, float, float, float]:
    r, g, b = hex_to_rgb(value)
    return (r, g, b, alpha)


def srgb_to_linear(c: float) -> float:
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def hex_to_linear_rgba(value: str, alpha: float = 1.0) -> tuple[float, float, float, float]:
    """Blender node inputs expect linear-scene RGB values."""
    r, g, b = hex_to_rgb(value)
    return (srgb_to_linear(r), srgb_to_linear(g), srgb_to_linear(b), alpha)


def material_spec(name: str) -> dict:
    return palette()["materials"][name]

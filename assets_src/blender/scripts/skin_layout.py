"""Standard 64x64 Minecraft skin region layout (pure Python, no PIL needed)."""
from __future__ import annotations

# ---------------------------------------------------------------------------
# Standard 64x64 Minecraft skin region layout (base + overlay/hat layers).
# Rect format: (x, y, w, h) in image pixels, origin top-left.
# ---------------------------------------------------------------------------
SKIN_RECTS: dict[str, dict[str, tuple[int, int, int, int]]] = {
    "head": {
        "top": (8, 0, 8, 8), "bottom": (16, 0, 8, 8), "right": (0, 8, 8, 8),
        "front": (8, 8, 8, 8), "left": (16, 8, 8, 8), "back": (24, 8, 8, 8),
    },
    "hat": {
        "top": (40, 0, 8, 8), "bottom": (48, 0, 8, 8), "right": (32, 8, 8, 8),
        "front": (40, 8, 8, 8), "left": (48, 8, 8, 8), "back": (56, 8, 8, 8),
    },
    "right_leg": {
        "top": (4, 16, 4, 4), "bottom": (8, 16, 4, 4), "right": (0, 20, 4, 12),
        "front": (4, 20, 4, 12), "left": (8, 20, 4, 12), "back": (12, 20, 4, 12),
    },
    "right_leg_overlay": {
        "top": (4, 32, 4, 4), "bottom": (8, 32, 4, 4), "right": (0, 36, 4, 12),
        "front": (4, 36, 4, 12), "left": (8, 36, 4, 12), "back": (12, 36, 4, 12),
    },
    "body": {
        "top": (20, 16, 8, 4), "bottom": (28, 16, 8, 4), "right": (16, 20, 4, 12),
        "front": (20, 20, 8, 12), "left": (28, 20, 4, 12), "back": (32, 20, 8, 12),
    },
    "body_overlay": {
        "top": (20, 32, 8, 4), "bottom": (28, 32, 8, 4), "right": (16, 36, 4, 12),
        "front": (20, 36, 8, 12), "left": (28, 36, 4, 12), "back": (32, 36, 8, 12),
    },
    "right_arm": {
        "top": (44, 16, 4, 4), "bottom": (48, 16, 4, 4), "right": (40, 20, 4, 12),
        "front": (44, 20, 4, 12), "left": (48, 20, 4, 12), "back": (52, 20, 4, 12),
    },
    "right_arm_overlay": {
        "top": (44, 32, 4, 4), "bottom": (48, 32, 4, 4), "right": (40, 36, 4, 12),
        "front": (44, 36, 4, 12), "left": (48, 36, 4, 12), "back": (52, 36, 4, 12),
    },
    "left_leg": {
        "top": (20, 48, 4, 4), "bottom": (24, 48, 4, 4), "right": (16, 52, 4, 12),
        "front": (20, 52, 4, 12), "left": (24, 52, 4, 12), "back": (28, 52, 4, 12),
    },
    "left_leg_overlay": {
        "top": (4, 48, 4, 4), "bottom": (8, 48, 4, 4), "right": (0, 52, 4, 12),
        "front": (4, 52, 4, 12), "left": (8, 52, 4, 12), "back": (12, 52, 4, 12),
    },
    "left_arm": {
        "top": (36, 48, 4, 4), "bottom": (40, 48, 4, 4), "right": (32, 52, 4, 12),
        "front": (36, 52, 4, 12), "left": (40, 52, 4, 12), "back": (44, 52, 4, 12),
    },
    "left_arm_overlay": {
        "top": (52, 48, 4, 4), "bottom": (56, 48, 4, 4), "right": (48, 52, 4, 12),
        "front": (52, 52, 4, 12), "left": (56, 52, 4, 12), "back": (60, 52, 4, 12),
    },
}

SKIN_FACES = ("top", "bottom", "right", "front", "left", "back")



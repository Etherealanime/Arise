"""Sung Jinwoo 64x64 skin: charcoal coat, crimson blood stain, cyan/violet glow eyes."""
from __future__ import annotations

from PIL import Image

from arise_palette import palette
from pixel_art_common import (
    SKIN_RECTS, fill, paint_grid, paint_pattern, new_skin, save_skin, rect,
    CLOTH_TILE, mirror_rows, rgba,
)


def jinwoo_palette() -> dict:
    c = palette()["colors"]
    raw = {
        "H": c["hair"], "h": c["hair_highlight"], "q": c["hair_high2"], "d": c["hair_shadow_deep"],
        "S": c["skin"], "s": c["skin_mid"], "k": c["skin_shadow"], "K": c["skin_shadow_deep"],
        "W": c["skin_highlight"], "o": c["lip"],
        "C": c["eye_cyan"], "c": c["eye_cyan_hi"], "V": c["eye_glow_violet"], "E": c["eye_white"], "v": "#3f9fd0",
        "e": "#131a3f", "b": "#242938",
        "A": c["coat_base"], "a": c["coat_highlight"], "P": c["coat_highlight_2"], "z": c["coat_shadow"],
        "p": c["coat_panel"],
        "L": c["coat_lining_crimson"], "l": c["lining_bright"], "r": c["lining_deep"],
        "g": c["blood_red"], "G": c["blood_bright"], "x": c["blood_dark"],
        "M": c["dagger_blade"], "m": c["dagger_blade_highlight"], "n": c["steel_dark"],
        "U": c["accent_violet_blue"], "u": "#b58cff", "T": c["accent_cyan"], "t": c["eye_cyan_hi"],
        "J": c["pants"], "j": "#1d2130", "y": "#07080d",
        "B": c["boot"], "_": "#020203",
    }
    return {k: rgba(v) for k, v in raw.items()}


def paint_jinwoo() -> Image.Image:
    img = new_skin()
    P = jinwoo_palette()

    # ---------------- HEAD ----------------
    front = [
        "HHhHHhHH",
        "HhHHhHHH",
        "hHHSShHH",
        "HSbSSbSH",
        "HSCSSCSH",
        "HvcsscvH",
        "HksSSksH",
        "HssoossH",
    ]
    paint_grid(img, rect("head", "front"), front, P)
    top = [
        "HHHhHHHH",
        "HhHHHhHH",
        "HHhhHHHh",
        "HHHHhHHH",
        "HhHHHHhH",
        "HHHhHHHH",
        "hHHHHhHH",
        "HHhHHHHh",
    ]
    paint_grid(img, rect("head", "top"), top, P)
    paint_grid(img, rect("head", "bottom"), [
        "dHHHHHHd", "HHhHHhHH", "HHHHHHHH", "HhHHHHhH",
        "HHHhhHHH", "HHHHHHHH", "HhHHHHhH", "dHHHHHHd",
    ], P)
    right = [
        "HHhHHhHH", "HhHHHhHH", "HHhHHHhH", "HhHHHhHH",
        "HHHSSSSH", "HHHkSssH", "HHHkssSH", "hHHsSSsH",
    ]
    paint_grid(img, rect("head", "right"), right, P)
    left = [
        "HHhHHhHH", "HHhHHhHH", "HhHHHhHH", "HHhHHhHH",
        "HSSSSHHH", "HssSkHHH", "HSsskHHH", "HsSSsHHh",
    ]
    paint_grid(img, rect("head", "left"), left, P)
    paint_grid(img, rect("head", "back"), [
        "HHhHHHhH", "HhHHhHHH", "HHHHHhHH", "HHhHHHHh",
        "HhHHhHHH", "HHHHhHHh", "hHHhHHHH", "HhHSSkkH",
    ], P)

    # HAT / overlay: chunky spiky bangs that sit on top of the fringe.
    paint_grid(img, rect("hat", "front"), [
        "HHhHHhHH",
        "HhH..HhH",
        "h......H",
        "........",
        "........",
        "........",
        "........",
        "........",
    ], P)
    paint_grid(img, rect("hat", "top"), [
        "........",
        "..h..h..",
        ".h......",
        "........",
        "....h...",
        "........",
        ".h....h.",
        "........",
    ], P)
    paint_grid(img, rect("hat", "right"), [
        "........", "..h.....", "........", "........",
        "........", "........", "........", "........",
    ], P)
    paint_grid(img, rect("hat", "left"), [
        "........", ".....h..", "........", "........",
        "........", "........", "........", "........",
    ], P)
    paint_grid(img, rect("hat", "back"), [
        "........", "........", "..h.....", "........",
        ".....h..", "........", "h.....h.", "........",
    ], P)

    # ---------------- BODY ----------------
    body_front = [
        "AALSSLAA",
        "aAALssLA",
        "aAApUpAa",
        "aAGpTpAa",
        "aAggMpAa",
        "AagGMpAa",
        "aAggMpAa",
        "aAagMpAa",
        "zzzMMzzz",
        "pAagMAap",
        "pAAzMAap",
        "zAAaAAAz",
    ]
    paint_grid(img, rect("body", "front"), body_front, P)
    # crisp highlight pixels: zipper glint + blood edge + buckle center
    x0, y0, _, _ = rect("body", "front")
    for dx, dy, ch in [(4, 4, "m"), (4, 6, "n"), (3, 8, "m"), (4, 8, "m"), (3, 10, "n"), (0, 2, "P"), (7, 4, "a")]:
        img.putpixel((x0 + dx, y0 + dy), P[ch])

    paint_grid(img, rect("body_overlay", "front"), [
        "AA....LA",
        "aA....La",
        "........", "........", "........", "........",
        "........", "........", "........", "........",
        "........", "z......z",
    ], P)

    paint_grid(img, rect("body", "back"), [
        "aAAAAAAa",
        "aAAaAAaA",
        "AAaAAaAA",
        "AApAApAA",
        "AApUUpAA",
        "aAAppAAa",
        "aAApAAaA",
        "aAApAAaA",
        "zzzMMzzz",
        "pAApAAap",
        "pAApLAAp",
        "zAALLAAz",
    ], P)
    paint_grid(img, rect("body_overlay", "back"), [
        "aA....Aa",
        "aA....Aa",
        "........", "........", "........", "........",
        "........", "........", "........", "........",
        "........", "z......z",
    ], P)

    side = [
        "aAAa", "aAAa", "aAAa", "aAAa", "aAAa", "aAAa",
        "aaAa", "aAAa", "zzzz", "pAAp", "pAAp", "zAAz",
    ]
    paint_grid(img, rect("body", "right"), side, P)
    paint_grid(img, rect("body", "left"), mirror_rows(side), P)
    paint_grid(img, rect("body", "top"), [
        "aAAAAAAa", "AALSSLAA", "AAaAAaAA", "zzzzzzzz",
    ], P)
    paint_grid(img, rect("body", "bottom"), [
        "zAAaaAAz", "zAAzzAAz", "zzzzzzzz", "zzzzzzzz",
    ], P)

    # ---------------- ARMS ----------------
    arm_front = [
        "aAAa", "aAAa", "aAPa", "aAAa", "aAAa", "aAAa",
        "aAAa", "aAAa", "zLLz", "zPPz", "sSSs", "ssks",
    ]
    arm_back = [
        "aAAa", "aAAa", "aAAa", "aaAa", "aAAa", "aAAa",
        "aAAa", "aAAa", "zLLz", "zPPz", "sSSs", "ssks",
    ]
    arm_outer_r = [
        "aAAa", "aAAa", "aAAa", "aAAa", "aAAa", "aAAa",
        "aaAa", "aAAz", "zLLz", "zPPz", "sSSs", "ssks",
    ]
    arm_outer_l = [
        "aAAa", "aAAa", "aMMa", "aAAa", "aAAa", "aAAa",
        "aaAa", "aAAz", "zLLz", "zPPz", "sSSs", "ssks",
    ]
    arm_inner = [
        "aAAa", "aAAa", "aAAa", "aAAa", "aAAa", "aAAa",
        "aAAa", "zAAz", "zLLz", "zPPz", "sSSs", "ssks",
    ]
    arm_top = ["aAAa", "AAaA", "AAaA", "zAAz"]
    arm_bottom = ["sSSs", "SSSS", "SSSS", "ssss"]
    for part, outer in (("right_arm", arm_outer_r), ("left_arm", arm_outer_l)):
        paint_grid(img, rect(part, "front"), arm_front, P)
        paint_grid(img, rect(part, "back"), arm_back, P)
        paint_grid(img, rect(part, "right"), outer, P)
        paint_grid(img, rect(part, "left"), arm_inner, P)
        paint_grid(img, rect(part, "top"), arm_top, P)
        paint_grid(img, rect(part, "bottom"), arm_bottom, P)
        ov = part + "_overlay"
        paint_grid(img, rect(ov, "front"), [
            "aAAa", "aAAa", "....", "....", "....", "....",
            "....", "....", "zLLz", "....", "....", "....",
        ], P)
        paint_grid(img, rect(ov, "back"), [
            "aAAa", "aAAa", "....", "....", "....", "....",
            "....", "....", "zLLz", "....", "....", "....",
        ], P)
        paint_grid(img, rect(ov, "right"), [
            "aAAa", "aAAa", "....", "....", "....", "....",
            "....", "....", "zLLz", "....", "....", "....",
        ], P)
        paint_grid(img, rect(ov, "left"), [
            "aAAa", "aAAa", "....", "....", "....", "....",
            "....", "....", "zLLz", "....", "....", "....",
        ], P)
        paint_grid(img, rect(ov, "top"), ["aAAa", "....", "....", "...."], P)

    # ---------------- LEGS ----------------
    leg_front = [
        "JjjJ", "JjJJ", "JjjJ", "JyJJ", "JjJJ", "JjjJ",
        "yJJy", "yJJy", "LMML", "BbbB", "BbbB", "____",
    ]
    leg_back = [
        "JjjJ", "JJjJ", "JjJJ", "JjJJ", "JJjJ", "JjjJ",
        "yJJy", "yJJy", "LMML", "BbbB", "BbbB", "____",
    ]
    leg_outer_r = [
        "JjjJ", "JjJJ", "JJjJ", "JjJJ", "JLLJ", "JjJJ",
        "yJJy", "yJJy", "LMML", "BbbB", "BbbB", "____",
    ]
    leg_inner = [
        "JjjJ", "JjJJ", "JjJJ", "JjJJ", "JJjJ", "JjjJ",
        "yJJy", "yJJy", "LMML", "BbbB", "BbbB", "____",
    ]
    leg_outer_l = [
        "JjjJ", "JjJJ", "JjJJ", "JJjJ", "JjJJ", "JjjJ",
        "yJJy", "yJJy", "LMML", "BbbB", "BbbB", "____",
    ]
    leg_top = ["JjjJ", "JjJJ", "JJjJ", "JjjJ"]
    leg_bottom = ["____", "____", "____", "____"]
    for part, outer in (("right_leg", leg_outer_r), ("left_leg", leg_outer_l)):
        paint_grid(img, rect(part, "front"), leg_front, P)
        paint_grid(img, rect(part, "back"), leg_back, P)
        paint_grid(img, rect(part, "right"), outer, P)
        paint_grid(img, rect(part, "left"), leg_inner, P)
        paint_grid(img, rect(part, "top"), leg_top, P)
        paint_grid(img, rect(part, "bottom"), leg_bottom, P)
        ov = part + "_overlay"
        for face in ("front", "back", "right", "left"):
            rows = ["...."] * 12
            if part == "right_leg" and face == "right":
                rows[4] = "JLLJ"
            rows[8] = "LMML"
            rows[9] = "BbbB"
            paint_grid(img, rect(ov, face), rows, P)
    return img


def build(out_dir) -> Image.Image:
    img = paint_jinwoo()
    save_skin(img, "sung_jinwoo.png", out_dir)
    return img

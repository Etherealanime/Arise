"""Remaining 64x64 entity skins: shadow_corpse, goblin, lycan, placeholder."""
from __future__ import annotations

from PIL import Image

from arise_palette import palette
from pixel_art_common import (
    new_skin, save_skin, rect, paint_grid, paint_pattern, mirror_rows, rgba, fill,
)

SKIN_FACES = ("top", "bottom", "right", "front", "left", "back")


def _P(raw: dict) -> dict:
    return {k: rgba(v) for k, v in raw.items()}


def _paint_side_set(img, part: str, P: dict, front, back, right, left, top, bottom):
    paint_grid(img, rect(part, "front"), front, P)
    paint_grid(img, rect(part, "back"), back, P)
    paint_grid(img, rect(part, "right"), right, P)
    paint_grid(img, rect(part, "left"), left, P)
    paint_grid(img, rect(part, "top"), top, P)
    paint_grid(img, rect(part, "bottom"), bottom, P)


# ---------------------------------------------------------------------------
# Shadow soldier / corpse
# ---------------------------------------------------------------------------
def paint_shadow_corpse() -> Image.Image:
    img = new_skin()
    c = palette()["colors"]
    P = _P({
        "V": c["shadow_void"], "B": c["shadow_body"], "A": c["shadow_plate"], "e": c["shadow_edge"],
        "u": c["shadow_core"], "U": c["shadow_core_bright"], "C": c["shadow_cyan"], "c": "#9ff4ff",
        "g": "#3a2f66", "d": "#020206", "w": "#6a5a9c", "E": c["eye_shadow_monarch"],
    })
    # HELM
    paint_grid(img, rect("head", "front"), [
        "dAAAAAAd",
        "AVVVVVVA",
        "AVeCCeVA",
        "AVVVVVVA",
        "AAeUUeAA",
        "AVAAAAVA",
        "AVAgggVA",
        "dAAAAAAd",
    ], P)
    side = [
        "dAAAAAAd", "AVVVVVVA", "AVeuueVA", "AVVVVVVA",
        "AVeUueVA", "AVAAAAVA", "AVAgggVA", "dAAAAAAd",
    ]
    paint_grid(img, rect("head", "right"), side, P)
    paint_grid(img, rect("head", "left"), mirror_rows(side), P)
    paint_grid(img, rect("head", "back"), [
        "dAAAAAAd", "AVVVVVVA", "AVVuuVVA", "AVVuUVVA",
        "AVVVVVVA", "AVAAAAVA", "AVAgggVA", "dAAAAAAd",
    ], P)
    paint_grid(img, rect("head", "top"), [
        "dAAAAAAd", "AVVVVVVA", "AVeVVVeA", "AVVVVVVA",
        "AVVVVVVA", "AVeVVVeA", "AVVVVVVA", "dAAAAAAd",
    ], P)
    paint_grid(img, rect("head", "bottom"), [
        "dAAAAAAd", "AVVVVVVA", "AVeVVVeA", "AVVVVVVA",
        "AVVVVVVA", "AVeVVVeA", "AVVVVVVA", "dAAAAAAd",
    ], P)
    # HAT: horn-like shoulder/hood crest
    paint_grid(img, rect("hat", "front"), [
        "..e....e", ".eU....U", "..u....u", "........",
        "........", "........", "........", "........",
    ], P)
    paint_grid(img, rect("hat", "top"), [
        "..e....e", "..e....e", "..u....u", "........",
        "........", "........", "..u....u", "..U....U",
    ], P)
    paint_grid(img, rect("hat", "back"), [
        "..u....u", "..U....U", "..U....U", "..u....u",
        "........", "........", "........", "........",
    ], P)
    paint_grid(img, rect("hat", "right"), [
        "........", "..e.....", "..u.....", "........",
        "........", "........", "........", "........",
    ], P)
    paint_grid(img, rect("hat", "left"), [
        "........", ".....e..", ".....u..", "........",
        "........", "........", "........", "........",
    ], P)

    # BODY: cracked obsidian plate with violet core
    body_front = [
        "dAAAAAAd",
        "AAeAAAeA",
        "AAeVVVeA",
        "AAVUUUVA",
        "AAVUcUVA",
        "AAVUcUVA",
        "AAVUUUVA",
        "AAeVVVeA",
        "AAeAAAeA",
        "AAeAAAeA",
        "dAAAAAAd",
        "dAAggAAd",
    ]
    paint_grid(img, rect("body", "front"), body_front, P)
    body_back = [
        "dAAAAAAd",
        "AAeAAAeA",
        "AAeVVVeA",
        "AAVUUUVA",
        "AAVUuUVA",
        "AAeUuUeA",
        "AAVUUUVA",
        "AAeVVVeA",
        "AAeAAAeA",
        "AAeAAAeA",
        "dAAAAAAd",
        "dAAggAAd",
    ]
    paint_grid(img, rect("body", "back"), body_back, P)
    side = ["dAAd", "AeAA", "AeAA", "AeAA", "AeAA", "AeAA", "AeAA", "AeAA", "AeAA", "AeAA", "dAAd", "dggd"]
    paint_grid(img, rect("body", "right"), side, P)
    paint_grid(img, rect("body", "left"), mirror_rows(side), P)
    paint_grid(img, rect("body", "top"), ["dAAAAAAd", "AAeAAAeA", "AAAAAAAA", "dddddddd"], P)
    paint_grid(img, rect("body", "bottom"), ["dAAAAAAd", "AAeAAAeA", "AAAAAAAA", "dddddddd"], P)
    paint_grid(img, rect("body_overlay", "front"), [
        "e......e", "........", "........", "........", "........", "........",
        "........", "........", "........", "........", "........", "........",
    ], P)
    paint_grid(img, rect("body_overlay", "back"), [
        "e......e", "........", "........", "........", "........", "........",
        "........", "........", "........", "........", "........", "........",
    ], P)

    # ARMS
    arm_front = ["dAAA", "AeAA", "AeuA", "AeUA", "AeAA", "AAAA", "AeAA", "AeAA", "dAAA", "dAAA", "dVAA", "dVVd"]
    arm_back = ["dAAA", "AAeA", "AuUA", "AUuA", "AAeA", "AAAA", "AAeA", "AAeA", "dAAA", "dAAA", "AAVd", "dVVd"]
    arm_outer = ["dAAA", "AAeA", "AAuA", "AAUA", "AAeA", "AAAA", "AAeA", "AAeA", "dAAA", "dAAA", "AAVd", "dVVd"]
    arm_inner = ["dAAA", "AAeA", "AAeA", "AAeA", "AAeA", "AAAA", "AAeA", "AAeA", "dAAA", "dAAA", "dAAd", "dddd"]
    arm_top = ["dAAA", "AeAA", "AAeA", "dddd"]
    arm_bottom = ["dVVd", "VVVV", "VVVV", "dddd"]
    for part in ("right_arm", "left_arm"):
        _paint_side_set(img, part, P, arm_front, arm_back, arm_outer, arm_inner, arm_top, arm_bottom)
        ov = part + "_overlay"
        rows = ["dAAA", "AeAA", "....", "....", "....", "....", "....", "....", "....", "....", "....", "...."]
        for face in ("front", "back", "right", "left"):
            paint_grid(img, rect(ov, face), rows, P)
        paint_grid(img, rect(ov, "top"), ["....", "....", "....", "...."], P)

    # LEGS
    leg_front = ["dAAA", "AeAA", "AeAA", "AeAA", "AeAA", "AAAA", "dAAA", "dAAA", "dAAA", "dAAA", "dVed", "dVVd"]
    leg_back = ["dAAA", "AAeA", "AAeA", "AAeA", "AAeA", "AAAA", "dAAA", "dAAA", "dAAA", "dAAA", "deVd", "dVVd"]
    leg_outer = ["dAAA", "AAeA", "AAeA", "AAeA", "AAeA", "AAAA", "dAAA", "dAAA", "dAAA", "dAAA", "dAVd", "dVVd"]
    leg_inner = ["dAAA", "AAeA", "AAeA", "AAeA", "AAeA", "AAAA", "dAAA", "dAAA", "dAAA", "AAAA", "dAAd", "dVVd"]
    leg_top = ["dAAA", "AeAA", "AAeA", "dddd"]
    leg_bottom = ["dVVd", "VVVV", "VVVV", "dddd"]
    for part in ("right_leg", "left_leg"):
        _paint_side_set(img, part, P, leg_front, leg_back, leg_outer, leg_inner, leg_top, leg_bottom)
        ov = part + "_overlay"
        rows = ["dAAA", "....", "....", "....", "....", "....", "....", "....", "....", "....", "....", "...."]
        for face in ("front", "back", "right", "left"):
            paint_grid(img, rect(ov, face), rows, P)

    # soft violet smoke motes on the overlay edges (transparent-pixel accents)
    for part, face, pts in [
        ("head", "back", [(1, 1, "u"), (6, 1, "u"), (2, 6, "u"), (5, 6, "U")]),
        ("body", "back", [(0, 1, "u"), (7, 1, "u"), (0, 5, "U"), (7, 8, "u")]),
        ("right_arm", "right", [(1, 2, "u"), (2, 5, "U")]),
        ("left_arm", "left", [(2, 2, "u"), (1, 5, "U")]),
    ]:
        x0, y0, _, _ = rect(part, face)
        for dx, dy, ch in pts:
            img.putpixel((x0 + dx, y0 + dy), P[ch])
    # overlay smoke pixels (hat layer) floating beside the shoulders
    paint_grid(img, rect("hat", "front"), [
        ".e....e.", "eU....Ue", ".u....u.", "........",
        "........", "........", "........", "........",
    ], P)
    return img


# ---------------------------------------------------------------------------
# Goblin
# ---------------------------------------------------------------------------
def paint_goblin() -> Image.Image:
    img = new_skin()
    c = palette()["colors"]
    P = _P({
        "G": c["goblin_skin"], "g": c["goblin_skin_dark"], "l": c["goblin_skin_light"],
        "L": c["goblin_leather"], "d": "#3f2814", "D": "#8a6038",
        "W": "#f0e8d0", "Y": "#ffcf3a", "y": "#e08a1a", "R": "#b82a2a",
        "k": "#10160c", "T": "#e9e0c8", "m": "#6b1020",
    })
    # HEAD: big ears on hat overlay, toothy face
    paint_grid(img, rect("head", "front"), [
        "GggggggG",
        "GgllllgG",
        "GlYgYglG",
        "GlgkkglG",
        "GggggggG",
        "GgmggmgG",
        "GgWmWggG",
        "gGggggGg",
    ], P)
    side = [
        "GggggggG", "GgllllgG", "GlgggggG", "GlgYYggG",
        "GglggggG", "GggggggG", "GgWmgggG", "gGggggGg",
    ]
    paint_grid(img, rect("head", "right"), side, P)
    paint_grid(img, rect("head", "left"), mirror_rows(side), P)
    paint_grid(img, rect("head", "back"), [
        "GggggggG", "GgllllgG", "GggggggG", "GggggggG",
        "GggggggG", "GggggggG", "GggggggG", "gGggggGg",
    ], P)
    paint_grid(img, rect("head", "top"), [
        "GggggggG", "GgllllgG", "GglgglgG", "GggggggG",
        "GggggggG", "GglgglgG", "GgllllgG", "GggggggG",
    ], P)
    paint_grid(img, rect("head", "bottom"), [
        "gGggggGg", "GggggggG", "GggggggG", "GggggggG",
        "GggggggG", "GggggggG", "GggggggG", "gggggggg",
    ], P)
    paint_grid(img, rect("hat", "front"), [
        "........", "........", "........", "........",
        "........", "..m..m..", "...mm...", "........",
    ], P)
    paint_grid(img, rect("hat", "right"), [
        "........", ".G......", "Gg......", "Gl......",
        "........", "........", "........", "........",
    ], P)
    paint_grid(img, rect("hat", "left"), [
        "........", "......G.", "......gG", "......lG",
        "........", "........", "........", "........",
    ], P)
    paint_grid(img, rect("hat", "top"), [
        ".G....G.", "Gl....lG", "........", "........",
        "........", "........", "Gg....gG", "........",
    ], P)
    paint_grid(img, rect("hat", "back"), [
        "........", "........", "........", "........",
        "........", "........", "........", "........",
    ], P)

    # BODY: leather harness over green torso
    body_front = [
        "gGGGGGGg",
        "GLDDDDLg",
        "GLdLLdLg",
        "GLDLLDLg",
        "GgGddGgG",
        "gGDDDDGg",
        "GGdLLdGG",
        "gGggggGg",
        "GgDDDDgG",
        "GGdLLdGG",
        "GgdLLdgG",
        "ggGGGGgg",
    ]
    paint_grid(img, rect("body", "front"), body_front, P)
    paint_grid(img, rect("body", "back"), [
        "gGGGGGGg",
        "GLDDDDLg",
        "GLDLLDLg",
        "GLDDDDLg",
        "GLdLLdLg",
        "GLDDDDLg",
        "GLdLLdLg",
        "gGggggGg",
        "GgDDDDgG",
        "GGdLLdGG",
        "GgdLLdgG",
        "ggGGGGgg",
    ], P)
    side = ["gGGg", "GLDg", "GLdg", "GLDg", "GLdg", "GLDg", "GLdg", "gGGg", "gGGg", "GLDg", "GLdg", "gggg"]
    paint_grid(img, rect("body", "right"), side, P)
    paint_grid(img, rect("body", "left"), mirror_rows(side), P)
    paint_grid(img, rect("body", "top"), ["gGGGGGGg", "GLDLLDLg", "gGDDDDGg", "gggggggg"], P)
    paint_grid(img, rect("body", "bottom"), ["gGGGGGGg", "GggggggG", "gggggggg", "gggggggg"], P)

    arm_front = ["gGGg", "GGlG", "GggG", "GLDg", "GLdg", "GggG", "gGGg", "gGGg", "gGGg", "GggG", "GllG", "gGGg"]
    arm_back = ["gGGg", "GgGG", "GggG", "GLDg", "GLdg", "GggG", "gGGg", "gGGg", "gGGg", "GggG", "GggG", "gGGg"]
    arm_outer = ["gGGg", "GgGG", "GggG", "gLDG", "gdLG", "GggG", "gGGg", "gGGg", "gGGg", "GggG", "GllG", "gGGg"]
    arm_inner = ["gGGg", "GggG", "GggG", "GggG", "GggG", "GggG", "gGGg", "gGGg", "gGGg", "GggG", "GggG", "gGGg"]
    for part in ("right_arm", "left_arm"):
        _paint_side_set(img, part, P, arm_front, arm_back, arm_outer, arm_inner,
                        ["gGGg", "GgGG", "GggG", "gggg"], ["gGGg", "GggG", "GggG", "gggg"])
        ov = part + "_overlay"
        rows = ["...."] * 12
        rows[3] = "LDDg" if part == "right_arm" else "gDDL"
        for face in ("front", "back", "right", "left"):
            paint_grid(img, rect(ov, face), rows, P)

    leg_front = ["GGgg", "GGgg", "GggG", "GggG", "gGGg", "gGGg", "gLLg", "GDdg", "GggG", "gGGg", "gGGg", "gDDg"]
    leg_back = ["GGgg", "GgGG", "GggG", "GggG", "gGGg", "gGGg", "gLLg", "gdDg", "GggG", "gGGg", "gGGg", "gDdg"]
    leg_outer = ["GGgg", "GgGG", "GggG", "GggG", "gGGg", "gGGg", "gLLg", "gDdg", "GggG", "gGGg", "gGGg", "gDDg"]
    leg_inner = ["GggG", "GggG", "GggG", "GggG", "gGGg", "gGGg", "gLLg", "gLLg", "GggG", "gGGg", "gGGg", "gggg"]
    for part in ("right_leg", "left_leg"):
        _paint_side_set(img, part, P, leg_front, leg_back, leg_outer, leg_inner,
                        ["GGgg", "GGgg", "GggG", "gggg"], ["gDDg", "DDDD", "dddd", "dddd"])
        ov = part + "_overlay"
        rows = ["...."] * 12
        rows[6] = "LLLg"
        rows[7] = "...."
        for face in ("front", "back", "right", "left"):
            paint_grid(img, rect(ov, face), rows, P)
    return img


# ---------------------------------------------------------------------------
# Lycan
# ---------------------------------------------------------------------------
def paint_lycan() -> Image.Image:
    img = new_skin()
    c = palette()["colors"]
    P = _P({
        "F": c["lycan_fur"], "f": c["lycan_fur_light"], "d": c["lycan_fur_dark"],
        "M": c["lycan_muzzle"], "m": "#8e8e9c", "k": "#121219", "W": "#f2f2f7",
        "R": "#ff3a4a", "Y": "#ffb03a", "T": "#e8e4ef", "L": "#4a2e1e", "l": "#2b1a10",
        "C": "#9fa4bd", "c": "#c8cce0", "P": c["lycan_fur_dark"],
    })
    # HEAD: wolf muzzle, pointed ears overlay
    paint_grid(img, rect("head", "front"), [
        "dFfFFfFd",
        "FFdFFdFF",
        "FFYdYdFF",
        "FFdFFdFF",
        "FFMMMMFF",
        "FMMkMkMF",
        "FMMMMMMF",
        "dFMTTMFd",
    ], P)
    # refine eyes: bright glowing amber cores
    x0, y0, _, _ = rect("head", "front")
    for dx, dy, ch in [(2, 2, "Y"), (5, 2, "Y"), (2, 3, "R"), (5, 3, "R")]:
        img.putpixel((x0 + dx, y0 + dy), P[ch])
    side = [
        "dFfFFfFd", "FFdFFdFF", "FfFFYFFF", "FfFFdFFF",
        "FFMMMMFF", "FFMMmMFF", "dFMMMMFd", "dFFTTFFd",
    ]
    paint_grid(img, rect("head", "right"), side, P)
    paint_grid(img, rect("head", "left"), mirror_rows(side), P)
    paint_grid(img, rect("head", "back"), [
        "dFfFFfFd", "FFfFFfFF", "FdFffFdF", "FFdfdFFF",
        "dFfFFfFd", "FFdFFdFF", "dFFffFFd", "dFddddFd",
    ], P)
    paint_grid(img, rect("head", "top"), [
        "dFfFFfFd", "FFdfdFFF", "FdfFFdfF", "FFfFFfFF",
        "FdfFFdfF", "FFdfdFFF", "dFfFFfFd", "dFFFFFFd",
    ], P)
    paint_grid(img, rect("head", "bottom"), [
        "dFFFFFFd", "FFMMMMFF", "FMMMMMMF", "FMkMMkMF",
        "FMMMMMMF", "FFMMMMFF", "dFFFFFFd", "dddddddd",
    ], P)
    paint_grid(img, rect("hat", "front"), [
        "........", "c......c", ".c....c.", "........",
        "........", "........", "........", "........",
    ], P)
    paint_grid(img, rect("hat", "top"), [
        ".d....d.", "dF....Fd", "........", "........",
        "........", "........", "dF....Fd", ".d....d.",
    ], P)
    paint_grid(img, rect("hat", "back"), [
        ".d....d.", "dF....Fd", "........", "........",
        "........", "........", "........", "........",
    ], P)
    paint_grid(img, rect("hat", "right"), [
        "........", ".d......", ".F......", ".f......",
        "........", "........", "........", "........",
    ], P)
    paint_grid(img, rect("hat", "left"), [
        "........", "......d.", "......F.", "......f.",
        "........", "........", "........", "........",
    ], P)

    # BODY: fur chest + leather straps + claw slash
    body_front = [
        "dFfFFfFd",
        "FFfFFfFF",
        "FLLlLLlF",
        "FLfFfFfF",
        "FMfFFfMF",
        "FMfCCfMF",
        "FFfFFfFF",
        "FLlLLlLF",
        "FFfCCfFF",
        "FFfFFfFF",
        "dFfFFfFd",
        "dFFffFFd",
    ]
    paint_grid(img, rect("body", "front"), body_front, P)
    paint_grid(img, rect("body", "back"), [
        "dFfFFfFd",
        "FFfFFfFF",
        "FfFffFfF",
        "FffFFffF",
        "FdFffFdF",
        "FFfFFfFF",
        "FfFffFfF",
        "FffFFffF",
        "FFfFFfFF",
        "FdFffFdF",
        "dFfFFfFd",
        "dFFddFFd",
    ], P)
    side = ["dFFd", "FffF", "fFFf", "LLLd", "FffF", "FdFF", "FffF", "LLlF", "FffF", "FdFF", "dFFd", "dFFd"]
    paint_grid(img, rect("body", "right"), side, P)
    paint_grid(img, rect("body", "left"), mirror_rows(side), P)
    paint_grid(img, rect("body", "top"), ["dFfFFfFd", "FFfFFfFF", "FLLlLLlF", "dddddddd"], P)
    paint_grid(img, rect("body", "bottom"), ["dFfFFfFd", "FFddddFF", "dddddddd", "dddddddd"], P)
    paint_grid(img, rect("body_overlay", "front"), [
        "dF....Fd", "........", "........", "........",
        "........", "........", "........", "........",
        "........", "........", "........", "........",
    ], P)
    paint_grid(img, rect("body_overlay", "back"), [
        "dF....Fd", "........", "........", "........",
        "........", "........", "........", "........",
        "........", "........", "........", "........",
    ], P)

    arm_front = ["dFFd", "FffF", "FfdF", "LLLd", "FffF", "FfdF", "FffF", "LLlF", "FffF", "FfdF", "FfFF", "dFMF"]
    arm_back = ["dFFd", "FfFF", "FffF", "dLLL", "FffF", "FffF", "FfFF", "FLLl", "FffF", "FffF", "FFfF", "dFMF"]
    arm_outer = ["dFFd", "FFfF", "FffF", "dLLL", "FffF", "FdFF", "FffF", "FLLl", "FffF", "FdFF", "FFfF", "dFMF"]
    arm_inner = ["dFFd", "FffF", "FffF", "FffF", "FffF", "FfdF", "FffF", "FffF", "FffF", "FfdF", "FffF", "dFMF"]
    arm_top = ["dFFd", "FffF", "FfFF", "dddd"]
    arm_bottom = ["dTTd", "TkkT", "TkkT", "dddd"]
    for part in ("right_arm", "left_arm"):
        _paint_side_set(img, part, P, arm_front, arm_back, arm_outer, arm_inner, arm_top, arm_bottom)
        ov = part + "_overlay"
        rows = ["...."] * 12
        rows[2] = "c..c"; rows[9] = "...c"
        for face in ("front", "back", "right", "left"):
            paint_grid(img, rect(ov, face), rows, P)

    leg_front = ["dFFd", "FffF", "FfdF", "FffF", "dFFd", "FffF", "FfdF", "FffF", "FLLL", "FffF", "FfFF", "dTTd"]
    leg_back = ["dFFd", "FfFF", "FffF", "FfFF", "dFFd", "FfFF", "FffF", "FfFF", "dLLL", "FffF", "FFfF", "dTTd"]
    leg_outer = ["dFFd", "FFfF", "FffF", "FFfF", "dFFd", "FFfF", "FffF", "FFfF", "dLLL", "FFfF", "FFfF", "dTTd"]
    leg_inner = ["dFFd", "FffF", "FffF", "FffF", "dFFd", "FffF", "FffF", "FffF", "FffF", "FffF", "FffF", "dTTd"]
    leg_top = ["dFFd", "FffF", "FfFF", "dddd"]
    leg_bottom = ["dTTd", "TkkT", "TkkT", "dddd"]
    for part in ("right_leg", "left_leg"):
        _paint_side_set(img, part, P, leg_front, leg_back, leg_outer, leg_inner, leg_top, leg_bottom)
        ov = part + "_overlay"
        rows = ["...."] * 12
        rows[7] = "L..L"
        rows[8] = "...."
        for face in ("front", "back", "right", "left"):
            paint_grid(img, rect(ov, face), rows, P)
    return img


# ---------------------------------------------------------------------------
# Placeholder (missing-texture checker in mod palette)
# ---------------------------------------------------------------------------
def paint_placeholder() -> Image.Image:
    img = new_skin()
    c = palette()["colors"]
    P = _P({
        "A": "#1b1e3a", "B": "#2a2f5e", "C": c["accent_cyan"], "c": "#0b5f80",
        "V": c["accent_violet_blue"], "v": "#4b1b9e", "W": "#d4e6ff", "k": "#0b0c10",
        "w": "#8a93b8", "d": "#12142a", "p": "#7b2cff", "q": "#ff5a1e",
    })
    # head shows big "?" on each side, body checker
    paint_grid(img, rect("head", "front"), [
        "dABABABd", "ABcCCcBA", "BcAWWAcB", "AcAWWAcA",
        "BcAApAcB", "ABcCCcBA", "ABcAqABA", "dABABABd",
    ], P)
    side = [
        "dABABABd", "ABABABAB", "BAcCCcAB", "ABcAAcBA",
        "BAcAAcAB", "ABcCCcBA", "BAcAqAAB", "dABABABd",
    ]
    paint_grid(img, rect("head", "right"), side, P)
    paint_grid(img, rect("head", "left"), mirror_rows(side), P)
    paint_grid(img, rect("head", "back"), [
        "dABABABd", "ABABABAB", "BvAAAvAB", "BAvWvABA",
        "BvAcAvAB", "ABvVvABA", "ABvAvABA", "dABABABd",
    ], P)
    paint_grid(img, rect("head", "top"), [
        "dABABABd", "ABABABAB", "BABABABA", "ABABABAB",
        "BABABABA", "ABABABAB", "BABABABA", "dABABABd",
    ], P)
    paint_grid(img, rect("head", "bottom"), [
        "dABABABd", "ABABABAB", "BABABABA", "ABABABAB",
        "BABABABA", "ABABABAB", "BABABABA", "dABABABd",
    ], P)
    paint_grid(img, rect("hat", "front"), [
        "........", "........", "........", "........",
        "........", "........", "........", "........",
    ], P)
    paint_grid(img, rect("hat", "top"), [
        ".C....V.", "........", "........", "........",
        "........", "........", "........", ".V....C.",
    ], P)
    paint_grid(img, rect("hat", "back"), ["........"] * 8, P)
    paint_grid(img, rect("hat", "right"), ["........"] * 8, P)
    paint_grid(img, rect("hat", "left"), ["........"] * 8, P)

    # Body checkers
    def checker(w, h, a="A", b="B", off=0):
        return ["".join((a if (i + j + off) % 2 == 0 else b) for i in range(w)) for j in range(h)]

    paint_grid(img, rect("body", "front"), checker(8, 12, "A", "B"), P)
    paint_grid(img, rect("body", "back"), checker(8, 12, "B", "A"), P)
    paint_grid(img, rect("body", "right"), checker(4, 12, "A", "B", 1), P)
    paint_grid(img, rect("body", "left"), checker(4, 12, "B", "A", 1), P)
    paint_grid(img, rect("body", "top"), checker(8, 4, "A", "B"), P)
    paint_grid(img, rect("body", "bottom"), checker(8, 4, "B", "A"), P)
    for part in ("right_arm", "left_arm", "right_leg", "left_leg"):
        paint_grid(img, rect(part, "front"), checker(4, 12, "A", "B"), P)
        paint_grid(img, rect(part, "back"), checker(4, 12, "B", "A"), P)
        paint_grid(img, rect(part, "right"), checker(4, 12, "A", "B", 1), P)
        paint_grid(img, rect(part, "left"), checker(4, 12, "B", "A", 1), P)
        paint_grid(img, rect(part, "top"), checker(4, 4, "A", "B"), P)
        paint_grid(img, rect(part, "bottom"), checker(4, 4, "B", "A"), P)
    return img


def build_all(out_dir) -> dict[str, Image.Image]:
    out = {}
    for name, fn in [
        ("shadow_corpse.png", paint_shadow_corpse),
        ("goblin.png", paint_goblin),
        ("lycan.png", paint_lycan),
        ("placeholder.png", paint_placeholder),
    ]:
        img = fn()
        save_skin(img, name, out_dir)
        out[name] = img
    return out

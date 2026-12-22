"""Kasaka the Venom-Fanged 64x64 skin: blue/cyan scales, purple venom, white fangs."""
from __future__ import annotations

from PIL import Image

from arise_palette import palette
from pixel_art_common import (
    new_skin, save_skin, rect, paint_grid, paint_pattern, mirror_rows, fill, rgba,
)


def _pal() -> dict:
    c = palette()["colors"]
    raw = {
        "D": c["kasaka_scale_deep"], "d": "#101b47", "B": c["kasaka_scale"], "b": c["kasaka_scale_blue"],
        "A": c["kasaka_scale_bright"], "C": c["eye_cyan"], "c": c["kasaka_cyan"],
        "W": c["kasaka_belly"], "w": "#8fc7e0", "a": "#a9d6ea", "s": "#3d6fa3", "k": "#0b1638",
        "P": c["kasaka_venom_purple"], "p": c["kasaka_venom_light"], "q": "#3a0f7a",
        "V": c["venom_glow"], "F": c["kasaka_fang_white"], "M": "#2b081f",
        "E": "#f0d6ff", "e": c["kasaka_venom_light"],
    }
    return {k: rgba(v) for k, v in raw.items()}


SCALE_TILE = [
    "bBBd",
    "BAbD",
    "dBbD",
    "dDDs",
]


def _add_spine(img, region, rows, P, width=2, start_col=None):
    x0, y0, w, h = region
    if start_col is None:
        start_col = (w - width) // 2
    for j, pat in enumerate(rows):
        if j >= h:
            break
        for i, ch in enumerate(pat):
            if ch == ".":
                continue
            img.putpixel((x0 + start_col + i, y0 + j), P[ch])


def paint_kasaka() -> Image.Image:
    img = new_skin()
    P = _pal()

    # ---------------- HEAD ----------------
    paint_grid(img, rect("head", "front"), [
        "bDDPPDDb",
        "dDbAAbDd",
        "dbEAAEbD",
        "dbAEEAbd",
        "sWAAAAWs",
        "WWkWWkWW",
        "wWFWWFWw",
        "dMWVVWMd",
    ], P)
    x0, y0, _, _ = rect("head", "front")
    for dx, dy, ch in [(2, 2, "V"), (5, 2, "V"), (1, 4, "C"), (6, 4, "C"), (3, 7, "F"), (4, 7, "F")]:
        img.putpixel((x0 + dx, y0 + dy), P[ch])

    paint_grid(img, rect("head", "top"), [
        "bDDPPDDb", "dbBPPBbd", "dBbPPbBd", "bBbPPbBb",
        "dbBPPBbd", "bDDPPDDb", "dBbPPbBd", "bBbPPbBb",
    ], P)
    paint_grid(img, rect("head", "back"), [
        "bDDPPDDb", "dbBPPBbd", "bBbPPbBb", "dBbPPbBd",
        "bDDPPDDb", "dbBPPBbd", "bBbPPbBb", "dBbPPbBd",
    ], P)
    side = [
        "bBBPPBBd", "BAbPPbDd", "bBBPPBBd", "dBbPPbDd",
        "bBBPPBBd", "BAbPPbDd", "bBBPPBBd", "dBbPPbDd",
    ]
    paint_grid(img, rect("head", "right"), side, P)
    paint_grid(img, rect("head", "left"), mirror_rows(side), P)
    paint_grid(img, rect("head", "bottom"), [
        "dDDBBDDd", "dDbWWbDd", "dDbWWbDd", "dDDBBDDd",
        "dDbWWbDd", "dDbWWbDd", "dDDBBDDd", "ddDDDDdd",
    ], P)

    # crest / hood fins overlay
    paint_grid(img, rect("hat", "front"), [
        "bD....Db",
        ".D.PP.D.",
        "........", "........", "........", "........", "........", "........",
    ], P)
    paint_grid(img, rect("hat", "top"), [
        "...Pp...", "..pPPq..", "...Pp...", "..pPPq..",
        "...Pp...", "..pPPq..", "...Pp...", "...qq...",
    ], P)
    paint_grid(img, rect("hat", "back"), [
        "...Pp...", "...Pp...", "..pPPq..", "...Pp...",
        "...Pp...", "..pPPq..", "...Pp...", "...qq...",
    ], P)
    paint_grid(img, rect("hat", "right"), [
        "....Pp..", "....Pp..", "........", "........",
        "........", "........", "........", "........",
    ], P)
    paint_grid(img, rect("hat", "left"), [
        "..pP....", "..pP....", "........", "........",
        "........", "........", "........", "........",
    ], P)

    # ---------------- BODY ----------------
    paint_grid(img, rect("body", "front"), [
        "dDbWWbDd",
        "dCAWWAbd",
        "dbAWWAbd",
        "dbawwabd",
        "dbAWWAbd",
        "dPAWWAPd",
        "dbAWWAbd",
        "dbwVVwbd",
        "dbAWWACd",
        "dPAWWAPd",
        "dbAWWAbd",
        "dDbaabDd",
    ], P)
    x0, y0, _, _ = rect("body", "front")
    for dx, dy, ch in [(3, 1, "c"), (4, 1, "C"), (3, 5, "V"), (4, 5, "V"), (1, 8, "p"), (6, 9, "p"), (3, 9, "V"), (4, 9, "V")]:
        img.putpixel((x0 + dx, y0 + dy), P[ch])
    paint_grid(img, rect("body_overlay", "front"), [
        "bB....Bb",
        "b......b",
        "........", "........",
        "........",
        "P......P",
        "........", "........", "........",
        "p......p",
        "........", "........",
    ], P)

    # back: scales + dorsal venom spine
    paint_pattern(img, rect("body", "back"), SCALE_TILE, P, offset_x=0, offset_y=0)
    _add_spine(img, rect("body", "back"), [
        "qP", "Pp", "pP", "Pp", "Pq", "qP", "Pp", "Pq", "qP", "Pp", "Pq", "qP",
    ], P, width=2)
    x0, y0, _, _ = rect("body", "back")
    for dx, dy, ch in [(2, 1, "C"), (5, 1, "C"), (2, 4, "c"), (5, 7, "c"), (2, 9, "V"), (5, 9, "V"), (3, 5, "V"), (4, 8, "V")]:
        img.putpixel((x0 + dx, y0 + dy), P[ch])
    paint_grid(img, rect("body_overlay", "back"), [
        "........", "..qPPq..", "..PppP..", "..PppP..",
        "..qPPq..", "..PppP..", "..PppP..", "..qPPq..",
        "..PppP..", "........", "........", "........",
    ], P)

    # sides: scales with a purple ridge at the back edge
    for face in ("right", "left"):
        r = rect("body", face)
        paint_pattern(img, r, SCALE_TILE, P, offset_x=0, offset_y=2)
        x0, y0, w, h = r
        col = 0 if face == "right" else w - 1
        for j, ch in enumerate("qPpPqPpPqPpP"):
            img.putpixel((x0 + col, y0 + j), P[ch])
        for j, ch in ((1, "C"), (4, "c"), (8, "V"), (10, "p")):
            img.putpixel((x0 + (2 if face == "right" else 1), y0 + j), P[ch])
    paint_pattern(img, rect("body", "top"), SCALE_TILE, P, offset_x=1, offset_y=1)
    _add_spine(img, rect("body", "top"), ["qPPp", "PppP", "PppP", "qPPq"], P, width=4, start_col=2)
    paint_pattern(img, rect("body", "bottom"), SCALE_TILE, P, offset_x=0, offset_y=2)
    _add_spine(img, rect("body", "bottom"), ["qPPp", "PppP", "PppP", "qPPq"], P, width=4, start_col=2)

    # ---------------- ARMS ----------------
    arm_front = [
        "bBBd", "BAbD", "bBBd", "dBbD", "bBBd", "BAbD", "bBBd", "dBbD",
        "qPPq", "dAAd", "dWWd", "dFFd",
    ]
    arm_back = [
        "dBBb", "dBAb", "dBbB", "dBbB", "dBBb", "dBBb", "dBbB", "dBbB",
        "qPPq", "dAAd", "dWwd", "dFFd",
    ]
    arm_outer = [
        "PBBd", "pBBd", "PBBd", "qBBD", "PBBd", "pBBd", "PBBd", "dBbD",
        "qPPq", "dAAd", "dWWd", "dFFd",
    ]
    arm_inner = [
        "dBBd", "dBbD", "dBBd", "dBbD", "dBBd", "dBbD", "dBBd", "dBbD",
        "qPPq", "dAAd", "dWwd", "dFFd",
    ]
    arm_top = ["bBBd", "BAbD", "dBBd", "dDDd"]
    arm_bottom = ["dWWd", "dFFd", "dFFd", "dddd"]
    for part, outer in (("right_arm", arm_outer), ("left_arm", mirror_rows(arm_outer))):
        paint_grid(img, rect(part, "front"), arm_front, P)
        paint_grid(img, rect(part, "back"), arm_back, P)
        paint_grid(img, rect(part, "right"), outer, P)
        paint_grid(img, rect(part, "left"), arm_inner, P)
        paint_grid(img, rect(part, "top"), arm_top, P)
        paint_grid(img, rect(part, "bottom"), arm_bottom, P)
        ov = part + "_overlay"
        rows = ["...."] * 12
        rows[1] = "...."; rows[8] = "qPPq"; rows[9] = "...."
        for face in ("front", "back", "right", "left"):
            paint_grid(img, rect(ov, face), rows, P)
        if part == "right_arm":
            frows = ["P...", "p...", "P...", "q...", "P...", "p...", "...."] + ["...."] * 5
            paint_grid(img, rect(ov, "right"), frows, P)
        else:
            frows = ["...p", "...P", "...p", "...q", "...P", "...p", "...."] + ["...."] * 5
            paint_grid(img, rect(ov, "left"), frows, P)

    # ---------------- LEGS ----------------
    leg_front = [
        "bBBd", "BAbD", "bBBd", "dBbD", "bBBd", "dBbD", "bBBd", "dBbD",
        "qPPq", "dAAd", "dWWd", "dFFd",
    ]
    leg_back = [
        "dBBb", "dBbB", "dBbB", "dBbB", "dBBb", "dBbB", "dBbB", "dBbB",
        "qPPq", "dAAd", "dWwd", "dFFd",
    ]
    leg_outer = [
        "PBBd", "PBBb", "pBBD", "PBBb", "qBBd", "PBBb", "pBBD", "dBbD",
        "qPPq", "dAAd", "dWWd", "dFFd",
    ]
    leg_inner = [
        "dBBd", "dBbD", "dBbD", "dBBd", "dBbD", "dBbD", "dBbD", "dBBd",
        "qPPq", "dAAd", "dWwd", "dFFd",
    ]
    leg_top = ["bBBd", "BAbD", "dBBd", "dDDd"]
    leg_bottom = ["dFFd", "dFFd", "dddd", "dddd"]
    for part in ("right_leg", "left_leg"):
        paint_grid(img, rect(part, "front"), leg_front, P)
        paint_grid(img, rect(part, "back"), leg_back, P)
        outer = leg_outer if part == "right_leg" else mirror_rows(leg_outer)
        paint_grid(img, rect(part, "right"), outer, P)
        paint_grid(img, rect(part, "left"), leg_inner, P)
        paint_grid(img, rect(part, "top"), leg_top, P)
        paint_grid(img, rect(part, "bottom"), leg_bottom, P)
        ov = part + "_overlay"
        rows = ["...."] * 12
        rows[8] = "qPPq"
        rows[9] = "...."
        for face in ("front", "back", "right", "left"):
            paint_grid(img, rect(ov, face), rows, P)
        frows = ["....", "P...", "p...", "P...", "q...", "...."] + ["...."] * 6
        if part == "right_leg":
            paint_grid(img, rect(ov, "right"), frows, P)
        else:
            paint_grid(img, rect(ov, "left"), mirror_rows(frows), P)
    return img


def build(out_dir) -> Image.Image:
    img = paint_kasaka()
    save_skin(img, "kasaka_venom_fang.png", out_dir)
    return img

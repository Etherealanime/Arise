"""Igris, Blood-Red Commander 64x64 skin: stone plate, crimson plume/cape, cyan eyes & core."""
from __future__ import annotations

from PIL import Image

from arise_palette import palette
from pixel_art_common import new_skin, save_skin, rect, paint_grid, mirror_rows, rgba


def _pal() -> dict:
    c = palette()["colors"]
    raw = {
        "A": c["igris_stone"], "a": c["igris_stone_light"], "z": c["igris_stone_dark"],
        "d": c["igris_void"], "k": c["igris_underarmor"],
        "M": c["igris_silver"], "W": c["steel_highlight"], "m": c["dagger_blade"],
        "C": c["eye_cyan_hi"], "c": c["eye_cyan"], "E": c["accent_cyan"], "t": "#0b5f80",
        "R": c["igris_plume"], "r": c["igris_plume_bright"], "Q": c["lining_deep"], "q": "#5c0f14",
        "G": "#b08a4a", "g": "#6f5328",
    }
    return {k: rgba(v) for k, v in raw.items()}


def paint_igris() -> Image.Image:
    img = new_skin()
    P = _pal()

    # ---------------- HEAD / HELM ----------------
    paint_grid(img, rect("head", "front"), [
        "aMMaaMMa",
        "aAAAAAAa",
        "aAAddAAa",
        "aACddCAa",
        "aAEddEAa",
        "aAAaaAAa",
        "aAkAAkAa",
        "dMMaaMMd",
    ], P)
    # cyan glint pixels around the eyes
    x0, y0, _, _ = rect("head", "front")
    img.putpixel((x0 + 2, y0 + 2), P["t"]); img.putpixel((x0 + 5, y0 + 2), P["t"])
    img.putpixel((x0 + 3, y0 + 5), P["a"]); img.putpixel((x0 + 4, y0 + 5), P["a"])

    side_r = [
        "aMMaaMMa",
        "aAAAAAAa",
        "aAAaaAAa",
        "aAAddAAa",
        "aAAAaaAa",
        "zAAkkAAa",
        "zaAAkAAz",
        "dzzAAzzd",
    ]
    paint_grid(img, rect("head", "right"), side_r, P)
    paint_grid(img, rect("head", "left"), mirror_rows(side_r), P)
    paint_grid(img, rect("head", "back"), [
        "aMMRRMMa",
        "aAARRAAa",
        "aAARRAAa",
        "zAARRAAz",
        "zAARRAAz",
        "zAARRAAz",
        "zAARRAAz",
        "dzzAAzzd",
    ], P)
    paint_grid(img, rect("head", "top"), [
        "aMMaaMMa", "aAAaaAAa", "aAAddAAa", "aAAaaAAa",
        "aAAddAAa", "aAAaaAAa", "aMMaaMMa", "dAAAAAAd",
    ], P)
    paint_grid(img, rect("head", "bottom"), [
        "dkkkkkkd", "dkAAAAkd", "dkAAAAkd", "dkAAAAkd",
        "dkAAAAkd", "dkAAAAkd", "dkkkkkkd", "dddddddd",
    ], P)

    # Helm crest / plume overlay
    paint_grid(img, rect("hat", "top"), [
        "...qRq..", "...rRr..", "...rRr..", "...RRq..",
        "...Rrq..", "...Rrq..", "...RRq..", "...qRq..",
    ], P)
    paint_grid(img, rect("hat", "back"), [
        "...rRq..", "...rRq..", "...RRq..", "...RRq..",
        "...rRq..", "...qRq..", "....Rq..", "....qq..",
    ], P)
    paint_grid(img, rect("hat", "front"), [
        "aMMaaMMa",
        "aA....Aa",
        "........", "........", "........", "........", "........", "........",
    ], P)
    paint_grid(img, rect("hat", "right"), [
        "..qR....", "..rR....", "........", "........",
        "........", "........", "........", "........",
    ], P)
    paint_grid(img, rect("hat", "left"), [
        "....Rq..", "....rR..", "........", "........",
        "........", "........", "........", "........",
    ], P)

    # ---------------- BODY ----------------
    paint_grid(img, rect("body", "front"), [
        "aMMaaMMa",
        "aAAAAAAa",
        "aAAttAAa",
        "aAtCCtAa",
        "aAtCCtAa",
        "aAAttAAa",
        "aARRRRaA",
        "zARMMRAz",
        "zARRRRAz",
        "aARrrRAa",
        "aAARRAAa",
        "dAARRAAd",
    ], P)
    x0, y0, _, _ = rect("body", "front")
    for dx, dy, ch in [(3, 3, "W"), (4, 3, "W"), (3, 4, "C"), (4, 4, "c"), (3, 7, "W"), (4, 7, "W"), (3, 8, "c"), (4, 8, "c")]:
        img.putpixel((x0 + dx, y0 + dy), P[ch])
    paint_grid(img, rect("body_overlay", "front"), [
        "aM....Ma",
        "aA....Aa",
        "........", "........", "........", "........",
        "........", "..M..M..", "........", "........", "........", "........",
    ], P)

    paint_grid(img, rect("body", "back"), [
        "aMMaaMMa",
        "aRRRRRRa",
        "aRrRRrRa",
        "qRRrrRRq",
        "qRRMMRRq",
        "qRRMMRRq",
        "qRrRRrRq",
        "qRRRRRRq",
        "qRRrrRRq",
        "QRrRRrRQ",
        "QRrRRrRQ",
        "QRRRRRRQ",
    ], P)
    paint_grid(img, rect("body_overlay", "back"), [
        "aA....Aa",
        "aR....Ra",
        "........", "........", "........", "........",
        "........", "........", "........", "........", "........", "Q......Q",
    ], P)

    side = [
        "aAAa", "aAAa", "aAAa", "zAAz", "aAAa", "zAAz",
        "zzzz", "qRRq", "qRrq", "QRrQ", "QRRQ", "QRRQ",
    ]
    paint_grid(img, rect("body", "right"), side, P)
    paint_grid(img, rect("body", "left"), mirror_rows(side), P)
    paint_grid(img, rect("body", "top"), [
        "aMMaaMMa", "aAARRAAa", "aAARRAAa", "zzzzzzzz",
    ], P)
    paint_grid(img, rect("body", "bottom"), [
        "qRRRRRRq", "QRrRRrRQ", "QRRRRRRQ", "QQQQQQQQ",
    ], P)

    # ---------------- ARMS ----------------
    arm_front = [
        "aMMa", "aAAa", "aAAa", "zAAz", "qRRq", "qRrq", "QRRQ",
        "dMMd", "dAAd", "dAAd", "dEAd", "zMMz",
    ]
    arm_back = [
        "aMMa", "aAAa", "aAAa", "zAAz", "qRRq", "qRRq", "QqRQ",
        "dMMd", "dAAd", "dEA d".replace(" ", ""), "dAAd", "zMMz",
    ]
    arm_outer = [
        "aMMa", "aAAa", "aAAa", "zAAz", "qRRq", "qRRq", "QRRQ",
        "dMMd", "dAAd", "dAAd", "dAAd", "zMMz",
    ]
    arm_inner = [
        "aAAa", "zAAz", "aAAa", "zAAz", "qRRq", "QRRQ", "qRRq",
        "dMMd", "dAAd", "dAAd", "dEAd", "zMMz",
    ]
    arm_top = ["aMMa", "aAAa", "aAAa", "zAAz"]
    arm_bottom = ["zMMz", "dAAd", "dAEd", "zzzz"]
    for part in ("right_arm", "left_arm"):
        paint_grid(img, rect(part, "front"), arm_front, P)
        paint_grid(img, rect(part, "back"), arm_back, P)
        paint_grid(img, rect(part, "right"), arm_outer, P)
        paint_grid(img, rect(part, "left"), arm_inner, P)
        paint_grid(img, rect(part, "top"), arm_top, P)
        paint_grid(img, rect(part, "bottom"), arm_bottom, P)
        ov = part + "_overlay"
        rows = [
            "aMMa", "aAAa", "aAAa", "zAAz", "qRRq", "....", "....",
            "dMMd", "....", "....", "....", "....",
        ]
        for face in ("front", "back", "right", "left"):
            r = list(rows)
            if face == "back":
                r[4] = "qRRq"
            paint_grid(img, rect(ov, face), r, P)
        paint_grid(img, rect(ov, "top"), ["aMMa", "aAAa", "zAAz", "...."], P)

    # ---------------- LEGS ----------------
    leg_front = [
        "aAAa", "aAAa", "aAAa", "zAAz", "aMMa", "aAAa",
        "aAAa", "zAAz", "dMMd", "dAAd", "dAAd", "zMMz",
    ]
    leg_back = [
        "aAAa", "aAAa", "zAAz", "aAAa", "aAAa", "zAAz",
        "qRRq", "qRRq", "dMMd", "dAAd", "dAAd", "zMMz",
    ]
    leg_outer = [
        "aAAa", "aAAa", "aAAa", "aAAa", "aMMa", "aAAa",
        "qRRq", "qRRq", "dMMd", "dAAd", "dAAd", "zMMz",
    ]
    leg_inner = [
        "zAAz", "aAAa", "aAAa", "zAAz", "aAAa", "aAAa",
        "zAAz", "dAAd", "dMMd", "dAAd", "dAAd", "zMMz",
    ]
    leg_top = ["aAAa", "aAAa", "zAAz", "zAAz"]
    leg_bottom = ["zMMz", "zzzz", "zzzz", "zzzz"]
    for part in ("right_leg", "left_leg"):
        paint_grid(img, rect(part, "front"), leg_front, P)
        paint_grid(img, rect(part, "back"), leg_back, P)
        paint_grid(img, rect(part, "right"), leg_outer, P)
        paint_grid(img, rect(part, "left"), leg_inner, P)
        paint_grid(img, rect(part, "top"), leg_top, P)
        paint_grid(img, rect(part, "bottom"), leg_bottom, P)
        ov = part + "_overlay"
        rows = ["...."] * 12
        rows[4] = "aMMa"
        rows[8] = "dMMd"
        rows[9] = "dAAd"
        rows[11] = "zMMz"
        for face in ("front", "back", "right", "left"):
            paint_grid(img, rect(ov, face), rows, P)
        paint_grid(img, rect(ov, "top"), ["....", "....", "....", "...."], P)
    return img


def build(out_dir) -> Image.Image:
    img = paint_igris()
    save_skin(img, "blood_red_igris.png", out_dir)
    return img

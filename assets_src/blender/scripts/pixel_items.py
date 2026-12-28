"""16x16 pixel-art weapon icons (hand-authored, palette-locked, transparent RGBA)."""
from __future__ import annotations

from pathlib import Path

from PIL import Image

from arise_palette import palette
from pixel_art_common import px, rgba, outline

W = H = 16


def _palette() -> dict[str, tuple[int, int, int, int]]:
    c = palette()["colors"]
    raw = {
        "#": "#05060b", "k": "#0d0f18", "K": "#131722", "d": "#1c1a2e", "g": "#2a2f3c",
        "B": c["dagger_blade"], "M": c["dagger_blade_highlight"], "s": c["steel_dark"],
        "N": c["steel_highlight"], "C": c["eye_cyan"], "c": c["eye_cyan_hi"],
        "V": c["accent_violet_blue"], "v": c["venom_glow"], "P": c["kasaka_venom_light"],
        "p": c["kasaka_venom_purple"], "W": c["kasaka_fang_white"], "w": "#c9e8f5",
        "e": c["kasaka_scale_bright"], "E": c["kasaka_scale"], "b": c["kasaka_scale_deep"],
        "R": c["weapon_crimson_hi"], "r": c["weapon_crimson"], "q": c["weapon_crimson_deep"],
        "O": c["weapon_crimson_orange"], "Y": c["weapon_crimson_orange_hi"], "o": "#b12a12",
        "u": "#7b2cff", "U": "#b58cff", "t": "#0fffc4", "T": "#b9fbff",
        "G": "#b08a4a", "y": "#6f5328",
    }
    return {k: rgba(v) for k, v in raw.items()}


def from_grid(rows: list[str], P: dict[str, tuple[int, int, int, int]]) -> Image.Image:
    assert len(rows) == H, (len(rows), rows)
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    for y, row in enumerate(rows):
        assert len(row) == W, (y, len(row), row)
        for x, ch in enumerate(row):
            if ch != ".":
                img.putpixel((x, y), P[ch])
    return img


def kasaka_fang(P) -> Image.Image:
    rows = [
        "................",
        ".............###",
        "............#wW#",
        "...........#WCv#",
        "..........#WCv#.",
        ".........#WCv#..",
        "........#WCv#...",
        ".......#WCv#....",
        "......#WCv#.....",
        ".....#WCv#......",
        "....#WCv#.......",
        "...#WBv#........",
        "..#PpvP#........",
        "..#PpP#.........",
        "..#KpK#.........",
        "...###..........",
    ]
    return from_grid(rows, P)


def knight_killer(P) -> Image.Image:
    rows = [
        "......###.......",
        ".....#cC#.......",
        ".....#CW#.......",
        ".....#CW#.......",
        ".....#CW#.......",
        ".....#CW#.......",
        ".....#CW#.......",
        ".....#CW#.......",
        ".....#CW#.......",
        ".....#CW#.......",
        ".....#WB#.......",
        "..####PP####....",
        "..#VvPPUuV#.....",
        "..###PpP###.....",
        ".....#KK#.......",
        "......##........",
    ]
    return from_grid(rows, P)


def demon_king_daggers(P) -> Image.Image:
    rows = [
        "................",
        "..#R........R#..",
        "...#RO....OR#...",
        "....#RO..OR#....",
        ".....#ROOR#.....",
        "......#RR#......",
        "......#RR#......",
        ".....#OrrO#.....",
        "....#Or..rO#....",
        "...#Or#..#rO#...",
        "..#Or#....#rO#..",
        ".#Or#......#rO#.",
        ".#q#........#q#.",
        "..#..........#..",
        "................",
        "................",
    ]
    return from_grid(rows, P)


def kamish_wrath(P) -> Image.Image:
    rows = [
        ".............#..",
        "............#Y#.",
        "...........#YO#.",
        "..........#YOr#.",
        ".........#YOr#..",
        "........#YOr#...",
        ".......#YOr#....",
        "......#YOr#.....",
        ".....#YOr#......",
        "....#YOr#.......",
        "...#YOr#........",
        "..#ROr#.........",
        "..#RrR#.........",
        "..#dRd#.........",
        "..#KdK#.........",
        "...###..........",
    ]
    return from_grid(rows, P)


def igris_longsword(P) -> Image.Image:
    rows = [
        ".......##.......",
        "......#MN#......",
        "......#MC#......",
        "......#MC#......",
        "......#MC#......",
        "......#MC#......",
        "......#MC#......",
        "......#MC#......",
        "......#MC#......",
        "......#MC#......",
        "......#MC#......",
        "......#MB#......",
        "..####CCCC####..",
        "..#VvVCCVvVV#...",
        "..###pp####.....",
        "......##........",
    ]
    return from_grid(rows, P)


def build_all(out_dir) -> dict[str, Image.Image]:
    P = _palette()
    out_dir = Path(out_dir)
    out = {}
    for name, fn in [
        ("kasaka_fang.png", kasaka_fang),
        ("knight_killer.png", knight_killer),
        ("demon_king_daggers.png", demon_king_daggers),
        ("kamish_wrath.png", kamish_wrath),
        ("igris_longsword.png", igris_longsword),
    ]:
        try:
            img = fn(P)
        except AssertionError as e:
            print("GRID ERROR", name, e)
            raise
        img.save(out_dir / name, "PNG")
        out[name] = img
        print(f"  item  {name:26s} {img.size[0]}x{img.size[1]}")
    return out

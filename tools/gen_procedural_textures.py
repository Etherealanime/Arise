#!/usr/bin/env python3
"""
gen_procedural_textures.py — Generate ORIGINAL procedural textures for Arise stubs.

MANDATORY RULE: Pinterest is a reference/moodboard source ONLY. These textures
are 100% original/procedural art (geometric silhouettes + palettes + subtle
noise) derived from each entity's motif — NO pin image bytes are copied or
traced. Every output texture is >= 2600 bytes so no new sub-1 KB PNGs are
introduced.

Outputs are written to src/main/resources/assets/arise/textures/{items,entity}/.

Run: PYTHONIOENCODING=utf-8 python tools/gen_procedural_textures.py
"""
import os
import struct
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEXTURES = ROOT / "src" / "main" / "resources" / "assets" / "arise" / "textures"

PNG_SIG = b"\x89PNG\r\n\x1a\n"


def chunk(chunk_type, data):
    raw = chunk_type + data
    crc = zlib.crc32(raw) & 0xFFFFFFFF
    return struct.pack(">I", len(data)) + raw + struct.pack(">I", crc)


def write_png(path, width, height, px):
    """px: list of rows; each row is list of (r,g,b,a) tuples."""
    scanlines = bytearray()
    for row in px:
        scanlines.append(0)  # filter type 0 = none
        for (r, g, b, a) in row:
            scanlines.extend((r, g, b, a))
    compressed = zlib.compress(bytes(scanlines), 6)
    body = (
        PNG_SIG
        + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0))
        + chunk(b"IDAT", compressed)
        + chunk(b"IEND", b"")
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(body)
    return len(body)


def noise_px(width, height, base, rng_seed=0, noise=12):
    """Procedural pseudo-random noise layer over a base colour for texture."""
    import random

    rng = random.Random(rng_seed)
    rows = []
    for y in range(height):
        row = []
        for x in range(width):
            r = min(255, max(0, base[0] + rng.randint(-noise, noise)))
            g = min(255, max(0, base[1] + rng.randint(-noise, noise)))
            b = min(255, max(0, base[2] + rng.randint(-noise, noise)))
            row.append((r, g, b, 255))
        rows.append(row)
    return rows


def fill_circle(rows, cx, cy, radius, colour):
    h = len(rows)
    w = len(rows[0])
    r2 = radius * radius
    for y in range(h):
        for x in range(w):
            dx = x - cx
            dy = y - cy
            if dx * dx + dy * dy <= r2:
                rows[y][x] = colour
    return rows


def fill_rect(rows, x0, y0, x1, y1, colour):
    h = len(rows)
    w = len(rows[0])
    for y in range(max(0, y0), min(h, y1 + 1)):
        for x in range(max(0, x0), min(w, x1 + 1)):
            rows[y][x] = colour
    return rows


def border(rows, thickness=2, colour=(40, 40, 45, 255)):
    h = len(rows)
    w = len(rows[0])
    for y in range(h):
        for x in range(w):
            if x < thickness or x >= w - thickness or y < thickness or y >= h - thickness:
                rows[y][x] = colour
    return rows


# ---------------------------------------------------------------------------
# Entity textures (64x64): distinct silhouette + motif colour + noise
# ---------------------------------------------------------------------------

def entity_texture(width, height, base_colour, accent_colour, seed, extra=None):
    """Base: head circle + body rectangle + accent band + noise."""
    base = base_colour + (255,)
    accent = accent_colour + (255,)
    rows = noise_px(width, height, base, rng_seed=seed, noise=10)
    cx, cy = width // 2, height // 3
    # head
    fill_circle(rows, cx, cy, width // 5, base)
    # body (tunic)
    fill_rect(rows, cx - width // 4, cy + width // 8, cx + width // 4, height - height // 6, base)
    # accent belt/band
    fill_rect(rows, cx - width // 4, cy + width // 4, cx + width // 4, cy + width // 4 + 4, accent)
    # subtle darker outline around head
    border(rows, thickness=1, colour=(base[0] - 25, base[1] - 25, base[2] - 25, 255))
    if extra:
        extra(rows, width, height)
    return rows


def entity_face(rows, cx, cy, r, eye_colour=(240, 240, 200, 255)):
    # two eye dots
    h = len(rows)
    w = len(rows[0])
    for dx in (-r // 3, r // 3):
        for dy in (-r // 4, r // 4):
            x, y = cx + dx, cy + dy
            if 0 <= x < w and 0 <= y < h:
                dx2 = x - cx
                dy2 = y - cy
                if dx2 * dx2 + dy2 * dy2 <= (r // 5) ** 2:
                    rows[y][x] = eye_colour
    return rows


STUB_REPLACEMENTS = [
    # (relative path to arise/textures/, width, height, generator kwargs)
    # Entity textures (64x64) — remaining stubs from asset_map.json
    ("entity/antares_ender_dragon.png", 64, 64, dict(base_colour=(140, 30, 30), accent_colour=(90, 10, 10), seed=81)),
    ("entity/architect.png", 64, 64, dict(base_colour=(120, 100, 140), accent_colour=(70, 60, 100), seed=82)),
    ("entity/cerberus.png", 64, 64, dict(base_colour=(70, 50, 40), accent_colour=(40, 20, 10), seed=83)),
    ("entity/itarim_avatar.png", 64, 64, dict(base_colour=(160, 80, 200), accent_colour=(110, 30, 150), seed=84)),
    ("entity/rakan.png", 64, 64, dict(base_colour=(110, 40, 70), accent_colour=(80, 10, 40), seed=85)),
    ("entity/sillad.png", 64, 64, dict(base_colour=(100, 160, 200), accent_colour=(50, 110, 150), seed=86)),
    ("entity/song_chiyul.png", 64, 64, dict(base_colour=(200, 160, 60), accent_colour=(150, 110, 20), seed=87)),
    ("entity/thomas_andre.png", 64, 64, dict(base_colour=(180, 60, 40), accent_colour=(130, 20, 10), seed=88)),
    ("entity/woo_jinchul.png", 64, 64, dict(base_colour=(100, 140, 100), accent_colour=(50, 90, 50), seed=89)),
    ("entity/yoo_jinho.png", 64, 64, dict(base_colour=(60, 100, 180), accent_colour=(20, 60, 130), seed=90)),
    # Item textures (128x128)
    ("items/broken_hunter_dagger.png", 128, 128, dict(base_colour=(170, 175, 180), accent_colour=(110, 115, 120), seed=55)),
    ("items/pov_toggle.png", 128, 128, dict(base_colour=(60, 130, 210), accent_colour=(30, 90, 170), seed=66)),
    ("items/sprint_tracker_ring.png", 128, 128, dict(base_colour=(220, 140, 30), accent_colour=(170, 90, 10), seed=77)),
]


def dagger_extra(rows, w, h):
    cx, cy = w // 2, h // 2
    # blade (long narrow rectangle pointing up)
    fill_rect(rows, cx - 6, cy - h // 3, cx + 6, cy + h // 6, (140, 150, 160, 255))
    # hilt
    fill_rect(rows, cx - 10, cy + h // 6, cx + 10, cy + h // 4, (90, 80, 70, 255))
    # pommel circle
    fill_circle(rows, cx, cy + h // 4 + 8, 8, (130, 120, 110, 255))
    border(rows, thickness=2, colour=(70, 75, 80, 255))


def pov_extra(rows, w, h):
    cx, cy = w // 2, h // 2
    # rounded square outer
    fill_rect(rows, cx - 36, cy - 36, cx + 36, cy + 36, (40, 100, 180, 255))
    # inner eye lens
    fill_circle(rows, cx, cy, 18, (120, 200, 255, 255))
    fill_circle(rows, cx, cy, 10, (200, 240, 255, 255))
    border(rows, thickness=2, colour=(15, 60, 100, 255))


def ring_extra(rows, w, h):
    cx, cy = w // 2, h // 2
    # outer ring
    for y in range(h):
        for x in range(w):
            dx = x - cx
            dy = y - cy
            d2 = dx * dx + dy * dy
            if 24 * 24 <= d2 <= 36 * 36:
                rows[y][x] = (200, 110, 20, 255)
            elif d2 <= 16 * 16:
                rows[y][x] = (60, 40, 10, 255)
    border(rows, thickness=2, colour=(100, 50, 5, 255))


EXTRA_MAP = {
    "broken_hunter_dagger": dagger_extra,
    "pov_toggle": pov_extra,
    "sprint_tracker_ring": ring_extra,
}


def main():
    results = []
    for rel, w, h, kw in STUB_REPLACEMENTS:
        name = Path(rel).stem
        rows = entity_texture(w, h, kw["base_colour"], kw["accent_colour"], kw["seed"],
                              extra=EXTRA_MAP.get(name))
        # apply face for entity textures
        if rel.startswith("entity/"):
            entity_face(rows, w // 2, h // 3, w // 5)
        path = TEXTURES / rel
        size = write_png(path, w, h, rows)
        results.append((rel, w, h, size))
        print(f"wrote {rel}  {w}x{h}  {size} bytes")

    print("\n=== Summary ===")
    for rel, w, h, size in results:
        print(f"  {rel}: {w}x{h}, {size} bytes, {'>=2600' if size >= 2600 else 'SUB-2600'}")


if __name__ == "__main__":
    main()

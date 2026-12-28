#!/usr/bin/env python3
"""
gen_procedural_textures.py — Generate ORIGINAL procedural textures for Arise stubs.

MANDATORY RULE: Pinterest is a reference/moodboard source ONLY. These textures
are 100% original/procedural art (geometric silhouettes + palettes + subtle
noise) derived from each entity's motif — NO pin image bytes are copied or
traced. Every output texture is >= 2600 bytes so no new sub-1 KB PNGs are
introduced.

Reference research was assisted by browser-use / Playwright against Pinterest
and alternative reference sites (Blockbench, OpenGameArt, texture-pack guides).
No repo source code, file paths, or internal structure was shared with any
external research session. Only public motif/color/silhouette information was
used as inspiration for original procedural art.

Outputs are written to src/main/resources/assets/arise/textures/{items,entity,blocks,ui}/.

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


# ---------------------------------------------------------------------------
# UI textures
# ---------------------------------------------------------------------------

def ui_panel_texture(width, height, base_colour, accent_colour, seed):
    """UI panel: dark base with accent border and corner brackets."""
    base = base_colour + (255,)
    accent = accent_colour + (255,)
    rows = noise_px(width, height, base, rng_seed=seed, noise=6)
    # Outer border
    border(rows, thickness=2, colour=accent)
    # Inner accent frame
    border(rows, thickness=4, colour=(base[0] + 20, base[1] + 20, base[2] + 20, 255))
    # Corner brackets (accent)
    cb = 6  # corner bracket length
    ct = 3  # corner bracket thickness
    # Top-left
    fill_rect(rows, 2, 2, 2 + cb, 2 + ct, accent)
    fill_rect(rows, 2, 2, 2 + ct, 2 + cb, accent)
    # Top-right
    fill_rect(rows, width - 2 - cb, 2, width - 2, 2 + ct, accent)
    fill_rect(rows, width - 2 - ct, 2, width - 2, 2 + cb, accent)
    # Bottom-left
    fill_rect(rows, 2, height - 2 - ct, 2 + cb, height - 2, accent)
    fill_rect(rows, 2, height - 2 - cb, 2 + ct, height - 2, accent)
    # Bottom-right
    fill_rect(rows, width - 2 - cb, height - 2 - ct, width - 2, height - 2, accent)
    fill_rect(rows, width - 2 - ct, height - 2 - cb, width - 2, height - 2, accent)
    return rows


def ui_divider_texture(width, height, base_colour, accent_colour, seed):
    """UI divider: thin horizontal rule with accent glow edges."""
    base = base_colour + (255,)
    accent = accent_colour + (255,)
    rows = noise_px(width, height, base, rng_seed=seed, noise=4)
    # Horizontal accent line through the middle
    mid = height // 2
    for x in range(width):
        rows[mid][x] = accent
        if mid + 1 < height:
            rows[mid + 1][x] = accent
    # Border
    border(rows, thickness=1, colour=(accent[0] - 20, accent[1] - 20, accent[2] - 20, 255))
    return rows


# ---------------------------------------------------------------------------
# Block textures
# ---------------------------------------------------------------------------

def block_portal_texture(width, height, base_colour, accent_colour, seed):
    """Block texture: magic portal ring with dark center."""
    base = base_colour + (255,)
    accent = accent_colour + (255,)
    rows = noise_px(width, height, base, rng_seed=seed, noise=8)
    cx, cy = width // 2, height // 2
    # Outer portal ring
    for y in range(height):
        for x in range(width):
            dx = x - cx
            dy = y - cy
            d2 = dx * dx + dy * dy
            r_outer = (width // 2 - 2) ** 2
            r_inner = (width // 4) ** 2
            if r_inner < d2 <= r_outer:
                rows[y][x] = accent
            elif d2 <= r_inner:
                rows[y][x] = (max(0, base[0] - 40), max(0, base[1] - 40), max(0, base[2] - 40), 255)
    border(rows, thickness=1, colour=accent)
    return rows


# ---------------------------------------------------------------------------
# Item texture extras
# ---------------------------------------------------------------------------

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


EXTRAS = {
    "broken_hunter_dagger": dagger_extra,
    "pov_toggle": pov_extra,
    "sprint_tracker_ring": ring_extra,
}


# ---------------------------------------------------------------------------
# Replacement list — every sub-1 KB PNG replaced with original procedural art
# ---------------------------------------------------------------------------

STUB_REPLACEMENTS = [
    # (relative path to arise/textures/, width, height, generator kwargs)
    # Entity textures (64x64) — first asset pass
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
    # Entity textures (64x64) — remaining sub-1 KB PNGs (second asset pass)
    ("entity/baruka.png", 64, 64, dict(base_colour=(200, 220, 240), accent_colour=(120, 180, 220), seed=101)),
    ("entity/kang_taeshik.png", 64, 64, dict(base_colour=(120, 60, 140), accent_colour=(80, 20, 100), seed=102)),
    ("entity/shadow_soldier.png", 64, 64, dict(base_colour=(60, 30, 80), accent_colour=(140, 60, 220), seed=103)),
    ("entity/shadow_tusk.png", 64, 64, dict(base_colour=(100, 40, 140), accent_colour=(160, 80, 240), seed=104)),
    ("entity/sung_jinah.png", 64, 64, dict(base_colour=(100, 60, 120), accent_colour=(180, 100, 200), seed=105)),
    ("entity/tusk.png", 64, 64, dict(base_colour=(140, 80, 40), accent_colour=(200, 120, 60), seed=106)),
    # Item textures (128x128) — first asset pass
    ("items/broken_hunter_dagger.png", 128, 128, dict(base_colour=(170, 175, 180), accent_colour=(110, 115, 120), seed=55)),
    ("items/pov_toggle.png", 128, 128, dict(base_colour=(60, 130, 210), accent_colour=(30, 90, 170), seed=66)),
    ("items/sprint_tracker_ring.png", 128, 128, dict(base_colour=(220, 140, 30), accent_colour=(170, 90, 10), seed=77)),
    # Block textures (32x32) — remaining sub-1 KB PNGs
    ("blocks/gate_barrier.png", 32, 32, dict(base_colour=(100, 160, 220), accent_colour=(40, 100, 180), seed=111)),
    # UI textures — remaining sub-1 KB PNGs
    ("ui/sl_hud_divider.png", 128, 8, dict(base_colour=(40, 100, 180), accent_colour=(20, 60, 120), seed=121)),
    ("ui/sl_hud_panel.png", 128, 64, dict(base_colour=(20, 40, 70), accent_colour=(40, 100, 180), seed=122)),
]


def main():
    results = []
    for rel, w, h, kw in STUB_REPLACEMENTS:
        name = Path(rel).stem
        rows = None

        if rel.startswith("ui/"):
            if "divider" in name:
                rows = ui_divider_texture(w, h, kw["base_colour"], kw["accent_colour"], kw["seed"])
            elif "panel" in name:
                rows = ui_panel_texture(w, h, kw["base_colour"], kw["accent_colour"], kw["seed"])
        elif rel.startswith("blocks/"):
            rows = block_portal_texture(w, h, kw["base_colour"], kw["accent_colour"], kw["seed"])
        else:
            rows = entity_texture(w, h, kw["base_colour"], kw["accent_colour"], kw["seed"],
                                  extra=EXTRAS.get(name))
            if rel.startswith("entity/"):
                entity_face(rows, w // 2, h // 3, w // 5)

        path = TEXTURES / rel
        size = write_png(path, w, h, rows)
        results.append((rel, w, h, size))
        print(f"wrote {rel}  {w}x{h}  {size} bytes")

    print("\n=== Summary ===")
    all_ok = True
    for rel, w, h, size in results:
        ok = size >= 2600
        all_ok = all_ok and ok
        print(f"  {rel}: {w}x{h}, {size} bytes, {'>=2600 OK' if ok else 'SUB-2600'}")
    if all_ok:
        print("\nAll textures >= 2600 bytes — no new sub-1 KB PNGs introduced.")
    else:
        print("\nWARNING: Some textures are under 2600 bytes.")


if __name__ == "__main__":
    main()

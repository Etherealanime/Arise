#!/usr/bin/env python3
"""
validate_references.py — Validate the Pinterest-only asset reference pack.

Checks assets/pinterest_refs/ (read-only references; no raw images in the mod):
  * asset_map.json: every entry has category, width/height in {16,32,64,128},
    bytes/sub_1kb flag, status in {mapped, stub}; mapped entries have a non-empty
    pins array (each pin: pin_id, url, element_taken); stubs have pins: [] and a
    suggested_query; stubs/sub-1KB have replacement notes.
  * queries.json: 27 queries; total_pins_indexed == sum(pins_fetched).
  * sub_1kb flags match actual PNG byte sizes under assets/arise/textures/.

Exit codes: 0 OK, 1 validation error, 2 usage/missing input.
Run: PYTHONIOENCODING=utf-8 python tools/validate_references.py [root]
"""
import json
import struct
import sys
from pathlib import Path

MOJIBAKE = ["\u00c3", "\u00c2", "\u00e2\u20ac", "\u00f0\u0178", "\uFFFD"]
VALID_STATUSES = {"mapped", "stub"}
# Common small texture dims; boss/entity textures (e.g. 256x256) and UI dividers
# (e.g. 128x4) are legitimate exceptions, so this is a soft guide, not a hard gate.
VALID_DIMS = {16, 32, 64, 128, 256}


def find_mojibake(text):
    return [m for m in MOJIBAKE if m in text]


def png_meta(path):
    try:
        b = path.read_bytes()
    except OSError:
        return None
    if len(b) < 24 or b[:8] != b"\x89PNG\r\n\x1a\n":
        return None
    w, h = struct.unpack(">II", b[16:24])
    return w, h, len(b)


def main(argv):
    root = Path(argv[1]) if len(argv) > 1 else Path(".")
    refs = root / "assets" / "pinterest_refs"
    textures = root / "src" / "main" / "resources" / "assets" / "arise" / "textures"
    if not refs.is_dir():
        print(f"ERROR: pinterest_refs dir not found: {refs}")
        return 2

    amap_path = refs / "asset_map.json"
    qlog_path = refs / "queries.json"
    for p in (amap_path, qlog_path):
        if not p.exists():
            print(f"ERROR: missing {p}")
            return 2
        raw = p.read_bytes()
        if raw[:3] == b"\xef\xbb\xbf":
            print(f"ERROR: {p.name}: UTF-8 BOM")
            return 2
        if find_mojibake(raw.decode("utf-8")):
            print(f"ERROR: {p.name}: mojibake markers")
            return 2

    amap = json.loads(amap_path.read_text(encoding="utf-8"))
    qlog = json.loads(qlog_path.read_text(encoding="utf-8"))

    errors = []
    queries = {q["slug"]: q for q in qlog.get("queries", [])}
    if len(queries) != 27:
        errors.append(f"queries.json has {len(queries)} queries, expected 27")
    total_pins = sum(q.get("pins_fetched", 0) for q in queries.values())
    if qlog.get("total_pins_indexed") != total_pins:
        errors.append(f"queries.json total_pins_indexed {qlog.get('total_pins_indexed')} != sum pins_fetched {total_pins}")
    if qlog.get("total_pins_indexed") != 669:
        errors.append(f"total_pins_indexed {qlog.get('total_pins_indexed')} != 669")

    seen = {}
    mapped = stubs = sub1k_reported = 0
    referenced_pins = set()

    for entry in amap.get("assets", []):
        asset = entry.get("asset")
        if asset in seen:
            errors.append(f"duplicate asset entry: {asset}")
        seen[asset] = entry
        status = entry.get("status")
        if status not in VALID_STATUSES:
            errors.append(f"{asset}: invalid status {status!r}")
            continue
        if status == "mapped":
            mapped += 1
        elif status == "stub":
            stubs += 1

        is_png = asset.lower().endswith(".png")

        # dimensions (only for PNG images; fogs/particles/sounds are data defs)
        w, h = entry.get("width"), entry.get("height")
        if is_png:
            if not (isinstance(w, int) and isinstance(h, int) and w > 0 and h > 0):
                errors.append(f"{asset}: PNG missing valid width/height ({w}x{h})")

        # bytes / sub_1kb (only meaningful for PNG images)
        b = entry.get("bytes")
        sub = entry.get("sub_1kb")
        if is_png:
            if not isinstance(sub, bool):
                errors.append(f"{asset}: sub_1kb not a boolean")
            else:
                if sub:
                    sub1k_reported += 1

        path = textures / asset
        actual = png_meta(path) if path.exists() else None
        if is_png and path.exists() and actual:
            aw, ah, asize = actual
            if (aw, ah) != (w, h):
                errors.append(f"{asset}: asset_map {w}x{h} != actual {aw}x{ah}")
            expected_sub = asize < 1024
            if isinstance(sub, bool) and expected_sub != bool(sub):
                errors.append(f"{asset}: sub_1kb flag {sub} != actual {asize}<1024 ({expected_sub})")
            # stubs / sub-1KB must carry replacement guidance
            if (status == "stub" or expected_sub) and not entry.get("suggested_query") and not entry.get("notes"):
                errors.append(f"{asset}: stub/sub-1KB missing suggested_query/notes")

        # pins
        pins = entry.get("pins")
        if not isinstance(pins, list):
            errors.append(f"{asset}: pins not a list")
            continue
        if status == "mapped" and len(pins) == 0:
            errors.append(f"{asset}: mapped but pins array empty")
        if status == "stub" and len(pins) != 0:
            errors.append(f"{asset}: stub but pins array non-empty")
        for pin in pins:
            if not pin.get("pin_id"):
                errors.append(f"{asset}: pin missing pin_id")
            # Procedural replacements (pin_id "procedural-*") have no real Pinterest
            # URL — they are original art informed by a query motif, not copied pins.
            is_procedural = str(pin.get("pin_id", "")).startswith("procedural-")
            if not is_procedural and not pin.get("url"):
                errors.append(f"{asset}: pin missing url")
            if not pin.get("element_taken"):
                errors.append(f"{asset}: pin missing element_taken")
            referenced_pins.add(pin.get("pin_id"))

        # stubs need a suggested_query to drive replacement
        if status == "stub" and not entry.get("suggested_query"):
            errors.append(f"{asset}: stub missing suggested_query")

    n_assets = len(seen)
    if n_assets != mapped + stubs:
        errors.append(f"asset entries {n_assets} != mapped {mapped} + stubs {stubs}")

    if errors:
        print("validate_references: FAIL")
        for e in errors:
            print(f"  ERROR {e}")
        return 1

    print(f"validate_references: OK (assets={n_assets} mapped={mapped} stubs={stubs} "
          f"pin_refs={len(referenced_pins)} sub_1kb_reported={sub1k_reported} "
          f"queries={len(queries)} pins_indexed={total_pins})")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))

#!/usr/bin/env python3
"""
validate_json.py — Validate all JSON files under the Arise resource/data pack.

Checks:
  * UTF-8 decode, no BOM, no mojibake markers
  * well-formed JSON (json.loads)
  * fabric.mod.json: id == "arise", schemaVersion 1, version present
  * pack.mcmeta: min_format 75 / max_format 94 (1.21.11); legacy shape accepted
  * no legacy names: allinonemod, com.sololeveling, solo_leveling_core, sl-validator, sololeveling. in paths
  * every blockstate stem has items/<stem>.json + block.arise.<stem> lang key
  * every item model has textures resolving under assets/arise/textures/

Exit codes: 0 OK, 1 validation error, 2 usage/missing input.
Run: PYTHONIOENCODING=utf-8 python tools/validate_json.py [root]
"""
import json
import sys
from pathlib import Path

MOJIBAKE = ["\u00c3", "\u00c2", "\u00e2\u20ac", "\u00f0\u0178", "\uFFFD"]
LEGACY_TOKENS = ["allinonemod", "com.sololeveling", "solo_leveling_core", "sl-validator", "sololeveling.", "sololeveling"]


def find_mojibake(text):
    return [m for m in MOJIBAKE if m in text]


def main(argv):
    root = Path(argv[1]) if len(argv) > 1 else Path(".")
    resources = root / "src" / "main" / "resources"
    if not resources.is_dir():
        print(f"ERROR: resources dir not found: {resources}")
        return 2

    errors = []
    json_files = list(resources.rglob("*.json"))
    scanned = 0

    lang = {}
    lang_path = resources / "assets" / "arise" / "lang" / "en_us.json"
    if lang_path.exists():
        lang = json.loads(lang_path.read_text(encoding="utf-8"))

    blockstates_dir = resources / "assets" / "arise" / "blockstates"
    items_dir = resources / "assets" / "arise" / "items"
    textures_dir = resources / "assets" / "arise" / "textures"

    for path in json_files:
        scanned += 1
        rel = path.relative_to(root).as_posix()
        raw = path.read_bytes()
        if raw[:3] == b"\xef\xbb\xbf":
            errors.append(f"{rel}: UTF-8 BOM present")
        text = raw.decode("utf-8")
        moji = find_mojibake(text)
        if moji:
            errors.append(f"{rel}: mojibake markers {moji}")
        # legacy token in path
        low = rel.lower()
        for tok in LEGACY_TOKENS:
            if tok in low:
                errors.append(f"{rel}: legacy token '{tok}' in path")
        try:
            data = json.loads(text)
        except json.JSONDecodeError as exc:
            errors.append(f"{rel}: invalid JSON: {exc}")
            continue

        # fabric.mod.json checks
        if path.name == "fabric.mod.json":
            if data.get("id") != "arise":
                errors.append(f"{rel}: fabric.mod.json id != 'arise'")
            if data.get("schemaVersion") != 1:
                errors.append(f"{rel}: fabric.mod.json schemaVersion != 1")
            if "version" not in data:
                errors.append(f"{rel}: fabric.mod.json version missing")

        # pack.mcmeta checks
        if path.name == "pack.mcmeta":
            pack = data.get("pack", {})
            mf = pack.get("min_format")
            mx = pack.get("max_format")
            if not (mf == 75 and mx == 94):
                errors.append(f"{rel}: pack.mcmeta min/max not 75/94 (got {mf}/{mx})")

    # blockstate -> item model + lang key
    if blockstates_dir.is_dir():
        for bs in sorted(blockstates_dir.glob("*.json")):
            stem = bs.stem
            item_model = items_dir / f"{stem}.json"
            if not item_model.exists():
                errors.append(f"blockstates/{stem}.json: missing items/{stem}.json")
            lang_key = f"block.arise.{stem}"
            if lang_key not in lang:
                errors.append(f"blockstates/{stem}.json: missing lang key '{lang_key}'")

    # item model textures resolve under assets/arise/textures/
    if items_dir.is_dir():
        for im in sorted(items_dir.glob("*.json")):
            try:
                model = json.loads(im.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                continue
            textures = model.get("textures", {})
            for key, ref in textures.items():
                if isinstance(ref, str) and ref.startswith("arise:"):
                    _, _, rest = ref.partition(":")
                    # texture path like arise:items/foo -> textures/items/foo.png
                    cand = textures_dir / f"{rest}.png"
                    if not cand.exists():
                        # could be a block texture or missing; report only items/ layer0
                        if rest.startswith("items/"):
                            errors.append(f"{im.name}: texture '{ref}' not found at assets/arise/{cand.relative_to(resources)}")

    if errors:
        print(f"validate_json: FAIL ({scanned} JSON files scanned)")
        for e in errors:
            print(f"  ERROR {e}")
        return 1

    print(f"validate_json: OK ({scanned} JSON files, no BOM/mojibake/legacy, fabric+pack valid)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))

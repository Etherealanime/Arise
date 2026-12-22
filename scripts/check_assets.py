#!/usr/bin/env python3
"""
Lightweight resource & JSON sanity check for the Arise mod (Fabric 1.21.11).

Verifies that every Arise item/gate ID registered in AllInOneMod.java has:
  * A matching client item definition at assets/allinonemod/items/<name>.json
  * A matching model JSON at assets/allinonemod/models/item/<name>.json
  * A lang key at assets/allinonemod/lang/en_us.json
  * Valid JSON syntax

Also scans all JSON files for leftover Modern Minecraft / Peak Horizon strings.

Run with:
    python scripts/check_assets.py
"""

import json
import re
import sys
from pathlib import Path

MOD_ID = "allinonemod"
REPO_ROOT = Path(__file__).resolve().parent.parent
ASSETS_DIR = REPO_ROOT / "src" / "main" / "resources" / "assets" / MOD_ID
JAVA_DIR = REPO_ROOT / "src" / "main" / "java"

# Item/block IDs registered in AllInOneMod.java (manually curated from onInitialize())
EXPECTED_IDS = [
    # Solo Leveling items
    "kasaka_fang",
    "sprint_tracker_ring",
    "training_mat",
    "system_tablet",
    # Dungeon gates (block items)
    "e_gate",
    "d_gate",
    "c_gate",
    "b_gate",
    "a_gate",
    "s_gate",
    # Progression items
    "dungeon_key_e",
    "dungeon_key_d",
    "dungeon_key_c",
    "dungeon_key_b",
    "dungeon_key_a",
    "dungeon_key_s",
    "mana_potion",
    "system_backpack",
]

# Lang key prefixes per ID type
# Gates use "block.allinonemod.<id>", everything else uses "item.allinonemod.<id>"
# Fabric lang keys use dots (not colons) as namespace separators.
GATE_IDS = {"e_gate", "d_gate", "c_gate", "b_gate", "a_gate", "s_gate"}

ERRORS = []
WARNINGS = []


def add_error(msg):
    ERRORS.append(msg)
    print(f"  ERROR: {msg}")


def add_warning(msg):
    WARNINGS.append(msg)
    print(f"  WARN:  {msg}")


def check_json_syntax():
    """Validate JSON syntax for all JSON files under assets/allinonemod/."""
    json_files = list(ASSETS_DIR.rglob("*.json"))
    print(f"\n[1/4] Validating JSON syntax for {len(json_files)} files...")
    bad = 0
    for jf in sorted(json_files):
        try:
            with open(jf, "r", encoding="utf-8") as f:
                json.load(f)
        except json.JSONDecodeError as e:
            add_error(f"Invalid JSON in {jf.relative_to(REPO_ROOT)}: {e}")
            bad += 1
    if bad == 0:
        print("  OK: all JSON files parse cleanly")
    return bad == 0


def check_assets():
    """Verify each expected ID has items/*.json, models/item/*.json, and lang key."""
    items_dir = ASSETS_DIR / "items"
    models_dir = ASSETS_DIR / "models" / "item"
    lang_file = ASSETS_DIR / "lang" / "en_us.json"

    print(f"\n[2/4] Checking assets for {len(EXPECTED_IDS)} registered IDs...")

    # Load lang file
    try:
        with open(lang_file, "r", encoding="utf-8") as f:
            lang = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError) as e:
        add_error(f"Cannot load lang file {lang_file.relative_to(REPO_ROOT)}: {e}")
        return False

    all_ok = True
    for item_id in EXPECTED_IDS:
        item_ok = True

        # Check items/*.json
        item_json = items_dir / f"{item_id}.json"
        if not item_json.exists():
            add_error(f"Missing items JSON: assets/{MOD_ID}/items/{item_id}.json")
            item_ok = False

        # Check models/item/*.json
        model_json = models_dir / f"{item_id}.json"
        if not model_json.exists():
            add_error(f"Missing model JSON: assets/{MOD_ID}/models/item/{item_id}.json")
            item_ok = False

        # Check lang key (Fabric uses dots, not colons)
        prefix = "block" if item_id in GATE_IDS else "item"
        lang_key = f"{prefix}.{MOD_ID}.{item_id}"
        if lang_key not in lang:
            add_error(f"Missing lang key: {lang_key}")
            item_ok = False

        if item_ok:
            print(f"  OK: {item_id}")
        else:
            all_ok = False

    return all_ok


def check_no_modern_minecraft():
    """Scan all JSON and Java files for leftover Modern Minecraft / Peak Horizon strings."""
    patterns = [
        "modern minecraft",
        "peak horizon",
        "peakhorizon",
        "iron man",
        "jetpack",
        "boat_paddle",
    ]
    print(f"\n[3/4] Scanning for forbidden strings in JSON and Java files...")

    found = 0
    # Scan JSON files under assets
    for jf in sorted(ASSETS_DIR.rglob("*.json")):
        text = jf.read_text(encoding="utf-8").lower()
        for pat in patterns:
            if pat in text:
                add_error(f"Forbidden string '{pat}' in {jf.relative_to(REPO_ROOT)}")
                found += 1

    # Scan Java files
    for jf in sorted(JAVA_DIR.rglob("*.java")):
        text = jf.read_text(encoding="utf-8").lower()
        for pat in patterns:
            if pat in text:
                add_error(f"Forbidden string '{pat}' in {jf.relative_to(REPO_ROOT)}")
                found += 1

    if found == 0:
        print("  OK: no forbidden strings found")
    return found == 0


def check_lang_has_all_keys():
    """Verify lang file has keys for all expected IDs."""
    lang_file = ASSETS_DIR / "lang" / "en_us.json"
    print(f"\n[4/4] Verifying lang keys for all IDs...")

    try:
        with open(lang_file, "r", encoding="utf-8") as f:
            lang = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError) as e:
        add_error(f"Cannot load lang file: {e}")
        return False

    all_ok = True
    for item_id in EXPECTED_IDS:
        prefix = "block" if item_id in GATE_IDS else "item"
        key = f"{prefix}.{MOD_ID}.{item_id}"
        if key not in lang:
            add_error(f"Lang key missing: {key}")
            all_ok = False

    if all_ok:
        print("  OK: all lang keys present")
    return all_ok


def main():
    print(f"Arise Asset Sanity Check (MOD_ID={MOD_ID})")
    print(f"Repo root: {REPO_ROOT}")
    print("=" * 60)

    results = []
    results.append(check_json_syntax())
    results.append(check_assets())
    results.append(check_lang_has_all_keys())
    results.append(check_no_modern_minecraft())

    print("\n" + "=" * 60)
    if all(results):
        print("RESULT: ALL CHECKS PASSED")
        return 0
    else:
        print(f"RESULT: {len(ERRORS)} error(s), {len(WARNINGS)} warning(s)")
        for e in ERRORS:
            print(f"  - {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""
verify_parity.py — Verify the Arise parity map covers every Bedrock script.

Checks that docs/PARITY_MAP.md mentions all 20 SoloLeveling_BP/scripts/ files
and the key parity elements (shadow_legion, boss_loot, story_manager phase_transition,
combat_skills expansion). The Bedrock scripts dir is read-only.

Exit codes: 0 OK, 1 mismatch, 2 usage/missing input.
Run: PYTHONIOENCODING=utf-8 python tools/verify_parity.py [bp_scripts_dir] [parity_map]
"""
import sys
from pathlib import Path

SCRIPTS = [
    "shadow_legion.js", "boss_loot.js", "story_manager.js", "dungeon_builder.js",
    "weapons.js", "story_data.js", "narrative_data.js", "narrative_engine.js",
    "arise_menu.js", "story_v104.js", "daily_quest.js", "combat_skills.js",
    "camera_director.js", "hunter_stats.js", "seoul_skyline.js", "second_dungeon.js",
    "jeju_entry.js", "perf_watchdog.js", "main.js", "scenes.js",
]


def main(argv):
    bp_scripts = Path(argv[1]) if len(argv) > 1 else Path(
        "C:/Users/Satyam Kumar/AllInOne_Bedrock/SoloLeveling_BP/scripts"
    )
    parity_map = Path(argv[2]) if len(argv) > 2 else Path("docs/PARITY_MAP.md")

    if not bp_scripts.is_dir():
        print(f"ERROR: BP scripts dir not found: {bp_scripts}")
        return 2
    if not parity_map.exists():
        print(f"ERROR: parity map not found: {parity_map}")
        return 2

    present = {p.name for p in bp_scripts.glob("*.js")}
    missing = [s for s in SCRIPTS if s not in present]
    if missing:
        print(f"verify_parity: FAIL — missing Bedrock scripts: {missing}")
        return 1

    text = parity_map.read_text(encoding="utf-8")
    errors = []
    not_covered = [s for s in SCRIPTS if s not in text]
    if not_covered:
        errors.append(f"PARITY_MAP.md does not cover: {not_covered}")

    # Key parity anchors.
    anchors = ["shadow_legion", "boss_loot", "phase_transition", "combat_skills",
               "dagger_rush", "shadow_exchange", "bloodlust", "sl:phase_transition"]
    for a in anchors:
        if a not in text:
            errors.append(f"PARITY_MAP.md missing anchor '{a}'")

    if errors:
        print("verify_parity: FAIL")
        for e in errors:
            print(f"  ERROR {e}")
        return 1

    print(f"verify_parity: OK (all {len(SCRIPTS)} Bedrock scripts covered; parity anchors present)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))

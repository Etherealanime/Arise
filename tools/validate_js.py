#!/usr/bin/env python3
"""
validate_js.py — Validate the Bedrock SoloLeveling_BP scripts (read-only reference).

Checks the 20 scripts in SoloLeveling_BP/scripts/:
  * UTF-8 decode, no BOM, no mojibake markers (\\u00c3 \\u00c2 \\u00e2\\u20ac \\u00f0\\u0178 \\uFFFD)
  * main.js keeps `import "./narrative_engine.js";`
  * no main.json in SoloLeveling_BP/scripts/
  * story_manager.js contains the idempotent sl:phase_transition hook
  * shadow_legion.js defines BOSS_TO_SHADOW (16 entries) + resolveShadowEntity
  * combat_skills.js has Bedrock core (mutilate/ruler/domain); Arise expansions
    (dagger_rush/shadow_exchange/bloodlust) are Rust-only, not in Bedrock

Exit codes: 0 OK, 1 validation error, 2 usage/missing input.
Run: PYTHONIOENCODING=utf-8 python tools/validate_js.py [bp_scripts_dir]
"""
import re
import sys
from pathlib import Path

MOJIBAKE = ["\u00c3", "\u00c2", "\u00e2\u20ac", "\u00f0\u0178", "\uFFFD"]
REQUIRED_SCRIPTS = [
    "shadow_legion.js", "boss_loot.js", "story_manager.js", "dungeon_builder.js",
    "weapons.js", "story_data.js", "narrative_data.js", "narrative_engine.js",
    "arise_menu.js", "story_v104.js", "daily_quest.js", "combat_skills.js",
    "camera_director.js", "hunter_stats.js", "seoul_skyline.js", "second_dungeon.js",
    "jeju_entry.js", "perf_watchdog.js", "main.js", "scenes.js",
]


def find_mojibake(text):
    return [m for m in MOJIBAKE if m in text]


def main(argv):
    bp_scripts = Path(argv[1]) if len(argv) > 1 else Path(
        "C:/Users/Satyam Kumar/AllInOne_Bedrock/SoloLeveling_BP/scripts"
    )
    if not bp_scripts.is_dir():
        print(f"ERROR: BP scripts dir not found: {bp_scripts}")
        return 2

    errors = []

    # main.json must not exist.
    if (bp_scripts / "main.json").exists():
        errors.append("main.json must not exist in SoloLeveling_BP/scripts/")

    # main.js must keep the narrative_engine import.
    main_js = bp_scripts / "main.js"
    if not main_js.exists():
        errors.append("main.js missing")
    else:
        text = main_js.read_text(encoding="utf-8")
        if 'import "./narrative_engine.js"' not in text and "import './narrative_engine.js'" not in text:
            errors.append("main.js does not import ./narrative_engine.js")

    present = {p.name for p in bp_scripts.glob("*.js")}
    missing = [s for s in REQUIRED_SCRIPTS if s not in present]
    if missing:
        errors.append(f"missing scripts: {missing}")

    for name in REQUIRED_SCRIPTS:
        path = bp_scripts / name
        if not path.exists():
            continue
        raw = path.read_bytes()
        if raw[:3] == b"\xef\xbb\xbf":
            errors.append(f"{name}: UTF-8 BOM present")
        text = raw.decode("utf-8")
        moji = find_mojibake(text)
        if moji:
            errors.append(f"{name}: mojibake markers {moji}")

    # story_manager.js: idempotent sl:phase_transition hook.
    sm = bp_scripts / "story_manager.js"
    if sm.exists():
        st = sm.read_text(encoding="utf-8")
        if "sl:phase_transition" not in st:
            errors.append("story_manager.js missing sl:phase_transition hook")
        if "sl:phase2" not in st:
            errors.append("story_manager.js missing sl:phase2 guard")

    # shadow_legion.js: BOSS_TO_SHADOW 16 entries + resolveShadowEntity.
    sl = bp_scripts / "shadow_legion.js"
    if sl.exists():
        st = sl.read_text(encoding="utf-8")
        if "BOSS_TO_SHADOW" not in st:
            errors.append("shadow_legion.js missing BOSS_TO_SHADOW")
        if "resolveShadowEntity" not in st:
            errors.append("shadow_legion.js missing resolveShadowEntity")
        # count boss entries (sl:xxx": )
        boss_entries = re.findall(r'"sl:[a-z0-9_]+":', st)
        if len(boss_entries) != 16:
            errors.append(f"shadow_legion.js BOSS_TO_SHADOW has {len(boss_entries)} entries, expected 16")

    # combat_skills.js: Bedrock core (mutilate/ruler/domain). Arise expansions
    # (dagger_rush/shadow_exchange/bloodlust) are Rust-only, not in Bedrock.
    cs = bp_scripts / "combat_skills.js"
    if cs.exists():
        ct = cs.read_text(encoding="utf-8")
        for key in ("mutilate", "ruler", "domain"):
            if key not in ct:
                errors.append(f"combat_skills.js missing {key}")

    if errors:
        print("validate_js: FAIL")
        for e in errors:
            print(f"  ERROR {e}")
        return 1

    print(f"validate_js: OK ({len(REQUIRED_SCRIPTS)} scripts, no mojibake/BOM, main.js keeps narrative_engine)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))

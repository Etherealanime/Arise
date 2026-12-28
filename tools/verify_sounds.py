#!/usr/bin/env python3
"""
verify_sounds.py — Verify Arise sound events and Ogg Vorbis files.

Checks:
  * sounds.json well-formed JSON; each event maps to arise:<path> -> sounds/<path>.ogg
  * each referenced .ogg exists and starts with the OggS magic bytes
  * no missing sound files referenced by sounds.json
  * no BOM/mojibake in sounds.json

Exit codes: 0 OK, 1 validation error, 2 usage/missing input.
Run: PYTHONIOENCODING=utf-8 python tools/verify_sounds.py [root]
"""
import json
import sys
from pathlib import Path

MOJIBAKE = ["\u00c3", "\u00c2", "\u00e2\u20ac", "\u00f0\u0178", "\uFFFD"]
OGG_MAGIC = b"OggS"


def find_mojibake(text):
    return [m for m in MOJIBAKE if m in text]


def main(argv):
    root = Path(argv[1]) if len(argv) > 1 else Path(".")
    assets = root / "src" / "main" / "resources" / "assets" / "arise"
    sounds_json = assets / "sounds.json"
    sounds_dir = assets / "sounds"
    if not sounds_json.exists():
        print(f"ERROR: sounds.json not found: {sounds_json}")
        return 2

    errors = []
    raw = sounds_json.read_bytes()
    if raw[:3] == b"\xef\xbb\xbf":
        errors.append("sounds.json: UTF-8 BOM present")
    text = raw.decode("utf-8")
    if find_mojibake(text):
        errors.append(f"sounds.json: mojibake markers {find_mojibake(text)}")
    try:
        events = json.loads(text)
    except json.JSONDecodeError as exc:
        print(f"ERROR: sounds.json invalid JSON: {exc}")
        return 1

    checked = 0
    for event_name, ev in events.items():
        checked += 1
        for snd in ev.get("sounds", []):
            name = snd.get("name", "")
            if not name.startswith("arise:"):
                errors.append(f"sound event '{event_name}': name not arise-prefixed: {name}")
                continue
            _, _, rest = name.partition(":")  # sl/sfx/alarm_soft
            ogg_path = sounds_dir / f"{rest}.ogg"
            if not ogg_path.exists():
                errors.append(f"sound event '{event_name}': missing {ogg_path.relative_to(root)}")
                continue
            if ogg_path.read_bytes()[:4] != OGG_MAGIC:
                errors.append(f"sound event '{event_name}': {ogg_path.name} not OggS magic")

    if errors:
        print(f"verify_sounds: FAIL ({checked} events)")
        for e in errors:
            print(f"  ERROR {e}")
        return 1

    print(f"verify_sounds: OK ({checked} sound events, all OggS valid)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))

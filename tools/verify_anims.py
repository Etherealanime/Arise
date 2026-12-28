#!/usr/bin/env python3
"""
verify_anims.py — Verify Arise animation / animation_controller JSON files.

Checks:
  * UTF-8 decode, no BOM/mojibake
  * well-formed JSON
  * animation files have format_version + animations map
  * animation_controller files have format_version + animation_controllers map

Exit codes: 0 OK, 1 validation error, 2 usage/missing input.
Run: PYTHONIOENCODING=utf-8 python tools/verify_anims.py [root]
"""
import json
import sys
from pathlib import Path

MOJIBAKE = ["\u00c3", "\u00c2", "\u00e2\u20ac", "\u00f0\u0178", "\uFFFD"]


def find_mojibake(text):
    return [m for m in MOJIBAKE if m in text]


def main(argv):
    root = Path(argv[1]) if len(argv) > 1 else Path(".")
    assets = root / "src" / "main" / "resources" / "assets" / "arise"
    if not assets.is_dir():
        print(f"ERROR: assets dir not found: {assets}")
        return 2

    errors = []
    checked = 0

    anim_dir = assets / "animations"
    if anim_dir.is_dir():
        for p in sorted(anim_dir.glob("*.json")):
            checked += 1
            raw = p.read_bytes()
            if raw[:3] == b"\xef\xbb\xbf":
                errors.append(f"{p.relative_to(root)}: BOM")
            text = raw.decode("utf-8")
            if find_mojibake(text):
                errors.append(f"{p.relative_to(root)}: mojibake")
            try:
                data = json.loads(text)
            except json.JSONDecodeError as exc:
                errors.append(f"{p.relative_to(root)}: invalid JSON: {exc}")
                continue
            if "format_version" not in data:
                errors.append(f"{p.name}: missing format_version")
            if "animations" not in data:
                errors.append(f"{p.name}: missing animations map")

    ctrl_dir = assets / "animation_controllers"
    if ctrl_dir.is_dir():
        for p in sorted(ctrl_dir.glob("*.json")):
            checked += 1
            raw = p.read_bytes()
            if raw[:3] == b"\xef\xbb\xbf":
                errors.append(f"{p.relative_to(root)}: BOM")
            text = raw.decode("utf-8")
            if find_mojibake(text):
                errors.append(f"{p.relative_to(root)}: mojibake")
            try:
                data = json.loads(text)
            except json.JSONDecodeError as exc:
                errors.append(f"{p.relative_to(root)}: invalid JSON: {exc}")
                continue
            if "format_version" not in data:
                errors.append(f"{p.name}: missing format_version")
            if "animation_controllers" not in data:
                errors.append(f"{p.name}: missing animation_controllers map")

    if errors:
        print(f"verify_anims: FAIL ({checked} files)")
        for e in errors:
            print(f"  ERROR {e}")
        return 1

    print(f"verify_anims: OK ({checked} animation/controller files)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))

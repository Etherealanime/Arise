#!/usr/bin/env python3
"""Export GeckoLib/Bedrock-style .animation.json files from arise_anim_spec.

The JSON schema is unchanged from the original Arise exports:
  {
    "animations": {
      "animation.allinonemod:<tag>:<action>": {
        "loop": <bool>,
        "bones": {
          "<bone>": {
            "movement": {
              "<time>": {"rotation": [x, y, z], "position": [x, y, z]}  # degrees / blocks
            }
          }
        }
      }
    }
  }

The Blender builders import the exact same spec, so the actions stored in the
.blend/.glb files and the exported JSON are sampled from identical poses.

Run from the repository root:
    python assets_src/blender/scripts/generate_animation_jsons.py
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from arise_palette import ANIMATION_DIR  # noqa: E402
import arise_anim_spec as spec  # noqa: E402


def _r(x: float, nd: int = 3) -> float:
    v = round(float(x), nd)
    return 0.0 if v == 0 else v


def _time_key(i: int) -> str:
    if i == 0:
        return "0.0"
    return f"{i / spec.FPS:.4f}".rstrip("0").rstrip(".")


def build_animation(action: str) -> dict:
    meta = spec.ACTIONS[action]
    rig = meta["rig"]
    n = spec.action_frame_count(action)
    bone_names = [b[0] for b in spec.RIGS[rig]["bones"]]

    samples = []
    for i in range(n + 1):
        t = i / n
        rot, loc = spec.sample_action(action, t)
        samples.append((t, rot, loc))

    # Which bones actually move their pivot during this action?
    moved = set()
    for _t, _rot, loc in samples:
        for bone, off in loc.items():
            if any(abs(c) > 1e-6 for c in off):
                moved.add(bone)

    bones_out: dict[str, dict] = {}
    for bone in bone_names:
        movement = {}
        px, py, pz = spec.rest_pivot(rig, bone)
        for i, (t, rot, loc) in enumerate(samples):
            r = rot.get(bone, (0.0, 0.0, 0.0))
            entry = {"rotation": [_r(r[0]), _r(r[1]), _r(r[2])]}
            if bone in moved:
                dx, dy, dz = loc.get(bone, (0.0, 0.0, 0.0))
                # Blender Z-up (X right, Y back, Z up) -> Bedrock Y-up (X, Y, Z forward)
                entry["position"] = [_r(px + dx), _r(pz + dz), _r(-(py + dy))]
            movement[_time_key(i)] = entry
        bones_out[bone] = {"movement": movement}

    return {"loop": bool(meta["loop"]), "bones": bones_out}


def build_file(tag: str, actions: list[str]) -> dict:
    out = {}
    for action in actions:
        key = f"animation.allinonemod:{tag}:{action}"
        out[key] = build_animation(action)
    return {"animations": out}


def main() -> None:
    ANIMATION_DIR.mkdir(parents=True, exist_ok=True)
    for filename, (tag, actions) in spec.JSON_TAGS.items():
        data = build_file(tag, actions)
        path = ANIMATION_DIR / filename
        path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"wrote {path}  ({len(actions)} animations)")
        for a in actions:
            k = f"animation.allinonemod:{tag}:{a}"
            anim = data["animations"][k]
            times = 0
            for bn, bv in anim["bones"].items():
                times = max(times, len(bv["movement"]))
            print(f"  {a:26s} loop={str(anim['loop']):5s} bones={len(anim['bones']):2d} keys={times}")


if __name__ == "__main__":
    main()

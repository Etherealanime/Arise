"""
Extract keyframed animations from the Blender source files into GeckoLib /
Bedrock-compatible Minecraft .animation.json files.

Run with:
    blender --background --python assets_src/blender/scripts/extract_animations.py

Outputs:
    src/main/resources/assets/allinonemod/player_animations/*.animation.json
"""

import bpy
import json
import os

BLENDS = [
    (r"D:/Arise/assets_src/blender/boss_fights/arise_boss_fights.blend",
     "boss_fights"),
    (r"D:/Arise/assets_src/blender/daily_training/arise_daily_training.blend",
     "daily_training"),
]
OUT_DIR = r"D:/Arise/src/main/resources/assets/allinonemod/player_animations"
FPS = 30.0

os.makedirs(OUT_DIR, exist_ok=True)

PREFIX = 'pose.bones["'


def extract_blend(blend_path, tag):
    bpy.ops.wm.open_mainfile(filepath=blend_path)
    arm = bpy.data.objects.get("jinwoo_rig")
    if arm is None:
        print(f"[{tag}] no jinwoo_rig found, skipping")
        return

    out = {"animations": {}}
    for action in bpy.data.actions:
        bone_data = {}
        for fcu in action.fcurves:
            if not fcu.data_path.startswith(PREFIX):
                continue
            inner = fcu.data_path[len(PREFIX):]
            bone_name = inner.split('"]')[0]
            rest = inner.split('"]', 1)[1]
            if rest.startswith(".rotation_euler"):
                prop = "rotation"
            elif rest.startswith(".location"):
                prop = "position"
            elif rest.startswith(".scale"):
                prop = "scale"
            else:
                continue
            axis = fcu.array_index

            bd = bone_data.setdefault(
                bone_name,
                {"position": {}, "rotation": {}, "scale": {}},
            )
            for kp in fcu.keyframe_points:
                t = round(float(kp.co.x) / FPS, 4)
                val = round(float(kp.co.y), 4)
                bd[prop].setdefault(t, [None, None, None])
                bd[prop][t][axis] = val

        bones_out = {}
        for bone_name, props in bone_data.items():
            entry = {}
            for prop in ("position", "rotation", "scale"):
                times = props[prop]
                if not any(v is not None for v in times.values()):
                    continue
                movement = {}
                for t in sorted(times):
                    xyz = times[t]
                    if all(v is None for v in xyz):
                        continue
                    filled = [0.0, 0.0, 0.0]
                    for i in range(3):
                        v = xyz[i]
                        if v is not None:
                            filled[i] = round(v, 4)
                    movement[str(t)] = filled
                if movement:
                    entry[prop] = movement
            if entry:
                bones_out[bone_name] = entry

        loop = any(
            k in action.name
            for k in ("idle", "run_cycle", "pushup_cycle", "situp_cycle")
        )
        out["animations"][f"animation.allinonemod:{tag}:{action.name}"] = {
            "loop": loop,
            "bones": bones_out,
        }

    out_path = os.path.join(OUT_DIR, f"{tag}.animation.json")
    with open(out_path, "w") as f:
        json.dump(out, f, indent=2)
    print(f"Wrote {out_path} ({len(out['animations'])} animations)")


for blend_path, tag in BLENDS:
    extract_blend(blend_path, tag)

print("\nAll animation JSONs written to:", OUT_DIR)

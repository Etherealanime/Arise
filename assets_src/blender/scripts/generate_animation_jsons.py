"""
Generate GeckoLib / Bedrock-compatible Minecraft .animation.json files for the
Arise Solo Leveling mod animations.

These mirror the keyframed animations authored in Blender
(assets_src/blender/boss_fights/arise_boss_fights.blend and
assets_src/blender/daily_training/arise_daily_training.blend) so the rig and
the JSONs stay in sync. Re-run after changing Blender keyframes.

Run with:
    python assets_src/blender/scripts/generate_animation_jsons.py
    (any python 3; no bpy required)

Outputs:
    src/main/resources/assets/allinonemod/player_animations/boss_fights.animation.json
    src/main/resources/assets/allinonemod/player_animations/daily_training.animation.json
"""

import json
import os
import math

OUT_DIR = r"D:/Arise/src/main/resources/assets/allinonemod/player_animations"
FPS = 30.0
os.makedirs(OUT_DIR, exist_ok=True)

HEAD_Y = 1.65; BODY_Y = 1.05; HIP_Y = 0.55; LEG_Y = 0.35
ARM_X = 0.45; LEG_X = 0.22; LIMB = 0.3


def fr(frame):
    return round(frame / FPS, 4)


def rot_vals(xyz):
    return [round(math.degrees(v), 2) for v in xyz]  # GeckoLib rotation in degrees


def loc_vals(xyz):
    return [round(v, 4) for v in xyz]


def build(bones_blocks):
    """bones_blocks: dict bone_name -> list of (time, {position:[..], rotation:[..], scale:[..]})"""
    out = {}
    for bone, keys in bones_blocks.items():
        entry = {"movement": {}}
        for t, transforms in keys:
            mv = {}
            if "position" in transforms:
                mv["position"] = transforms["position"]
            if "rotation" in transforms:
                mv["rotation"] = transforms["rotation"]
            if "scale" in transforms:
                mv["scale"] = transforms["scale"]
            entry["movement"][str(t)] = mv
        out[bone] = entry
    return out


def anim(loop, bones_blocks):
    return {"loop": loop, "bones": build(bones_blocks)}


def key(t, position=None, rotation=None, scale=None):
    d = {}
    if position is not None:
        d["position"] = loc_vals(position)
    if rotation is not None:
        d["rotation"] = rot_vals(rotation)
    if scale is not None:
        d["scale"] = scale
    return (t, d)


# ===========================================================================
# BOSS FIGHTS
# ===========================================================================

boss = {"animations": {}}

# --- Player: boss_combo_1 ---
bones = {}
for f in range(1, 25):
    t = fr(f)
    if f <= 6:
        r = math.radians(40 * (f - 1) / 6)
        ra = [(0, 0, -r)]
        la = [(0, 0, 0)]
        body = [(0, 0, math.radians(8 * (f - 1) / 6))]
    elif f <= 14:
        p = (f - 6) / 8.0
        ra = [(0, 0, math.radians(-40) + math.radians(120 * p))]
        la = [(0, 0, math.radians(20 * p))]
        body = [(0, 0, math.radians(8) - math.radians(16 * p))]
    elif f <= 18:
        p = (f - 14) / 4.0
        ra = [(0, 0, 0)]
        la = [(0, 0, math.radians(20) + math.radians(100 * p))]
        body = [(0, 0, math.radians(-8) + math.radians(12 * p))]
    else:
        p = (f - 18) / 6.0
        ra = [(0, 0, math.radians(-60) * (1 - p))]
        la = [(0, 0, 0)]
        body = [(0, 0, math.radians(4) * (1 - p))]
    bones.setdefault("right_arm", []).append(key(t, rotation=ra[0]))
    bones.setdefault("left_arm", []).append(key(t, rotation=la[0]))
    bones.setdefault("body", []).append(key(t, rotation=body[0]))
boss["animations"]["animation.allinonemod:boss_fights:boss_combo_1"] = anim(False, bones)

# --- Player: boss_combo_2 ---
bones = {}
for f in range(1, 31):
    t = fr(f)
    if f <= 8:
        ra = [(math.radians(20), 0, math.radians(-50 * (f - 1) / 8))]
        la = [(math.radians(20), 0, math.radians(50 * (f - 1) / 8))]
        body = [(0, BODY_Y - 0.08 * (f - 1) / 8, -0.12 * (f - 1) / 8)]
    elif f <= 17:
        p = (f - 8) / 9.0
        ra = [(math.radians(-60 * p), 0, math.radians(-50) + math.radians(140 * p))]
        la = [(math.radians(-60 * p), 0, math.radians(50) - math.radians(140 * p))]
        body = [(0, 0.97 + 0.16 * p, -0.12 + 0.55 * p)]
    else:
        p = (f - 17) / 13.0
        ra = [(math.radians(-60), 0, math.radians(90) * (1 - p))]
        la = [(math.radians(-60), 0, math.radians(-90) * (1 - p))]
        body = [(0, 1.13 - 0.08 * p, 0.43 * (1 - p))]
    bones.setdefault("right_arm", []).append(key(t, rotation=ra[0]))
    bones.setdefault("left_arm", []).append(key(t, rotation=la[0]))
    bones.setdefault("body", []).append(key(t, position=body[0]))
boss["animations"]["animation.allinonemod:boss_fights:boss_combo_2"] = anim(False, bones)

# --- Player: lunge_stab ---
bones = {}
for f in range(1, 23):
    t = fr(f)
    if f <= 7:
        ra = [(math.radians(15), 0, math.radians(-35 * (f - 1) / 7))]
        la = [(math.radians(15), 0, math.radians(35 * (f - 1) / 7))]
        body = [(0, 1.05, -0.2 * (f - 1) / 7)]
    elif f <= 14:
        p = (f - 7) / 7.0
        ra = [(math.radians(-50 * p), 0, math.radians(-35) + math.radians(90 * p))]
        la = [(math.radians(-20 * p), 0, math.radians(35) - math.radians(90 * p))]
        body = [(0, 0.99 + 0.12 * p, -0.2 + 1.1 * p)]
    else:
        p = (f - 14) / 8.0
        ra = [(math.radians(-50), 0, math.radians(55) * (1 - p))]
        la = [(math.radians(-20), 0, math.radians(-55) * (1 - p))]
        body = [(0, 0.95 + 0.1 * p, 0.9 * (1 - p))]
    bones.setdefault("right_arm", []).append(key(t, rotation=ra[0]))
    bones.setdefault("left_arm", []).append(key(t, rotation=la[0]))
    bones.setdefault("body", []).append(key(t, position=body[0]))
boss["animations"]["animation.allinonemod:boss_fights:lunge_stab"] = anim(False, bones)

# --- Player: dodge_roll ---
bones = {}
for f in range(1, 17):
    t = fr(f)
    if f <= 6:
        body = [(0.45 * (f - 1) / 6, 1.05, 0)]
        ra = [(0, math.radians(50 * (f - 1) / 6), math.radians(25))]
        la = [(0, math.radians(50 * (f - 1) / 6), math.radians(-25))]
        brot = [(math.radians(20 * (f - 1) / 6), 0, math.radians(-15 * (f - 1) / 6))]
    elif f <= 10:
        body = [(0.45, 1.05, 0)]
        ra = [(0, math.radians(50), math.radians(25))]
        la = [(0, math.radians(50), math.radians(-25))]
        brot = [(math.radians(20), 0, math.radians(-15))]
    else:
        p = (f - 10) / 6.0
        body = [(0.45 * (1 - p), 1.05, 0)]
        ra = [(0, math.radians(50) * (1 - p), math.radians(25) * (1 - p))]
        la = [(0, math.radians(50) * (1 - p), math.radians(-25) * (1 - p))]
        brot = [(math.radians(20) * (1 - p), 0, math.radians(-15) * (1 - p))]
    bones.setdefault("body", []).append(key(t, position=body[0], rotation=brot[0]))
    bones.setdefault("right_arm", []).append(key(t, rotation=ra[0]))
    bones.setdefault("left_arm", []).append(key(t, rotation=la[0]))
boss["animations"]["animation.allinonemod:boss_fights:dodge_roll"] = anim(False, bones)

# --- Player: stagger_recovery ---
bones = {}
for f in range(1, 21):
    t = fr(f)
    if f <= 8:
        body = [(0, 1.05, 0)]
        brot = [(math.radians(12), 0, math.radians(18 * (f - 1) / 8))]
        ra = [(0, 0, math.radians(25 * (f - 1) / 8))]
        la = [(0, 0, math.radians(-25 * (f - 1) / 8))]
    elif f <= 14:
        p = (f - 8) / 6.0
        body = [(0, 1.05, 0)]
        brot = [(math.radians(12) * (1 - p), 0, math.radians(18) * (1 - p))]
        ra = [(0, 0, math.radians(25) * (1 - p))]
        la = [(0, 0, math.radians(-25) * (1 - p))]
    else:
        p = (f - 14) / 6.0
        body = [(0, 1.05, 0)]
        brot = [(0, 0, 0)]
        ra = [(0, 0, 0)]
        la = [(0, 0, 0)]
    bones.setdefault("body", []).append(key(t, position=body[0], rotation=brot[0]))
    bones.setdefault("right_arm", []).append(key(t, rotation=ra[0]))
    bones.setdefault("left_arm", []).append(key(t, rotation=la[0]))
boss["animations"]["animation.allinonemod:boss_fights:stagger_recovery"] = anim(False, bones)

# --- Player: arise_command_stance ---
bones = {}
for f in range(1, 29):
    t = fr(f)
    if f <= 11:
        p = (f - 1) / 10.0
        ra = [(math.radians(-30 * p), math.radians(50 * p), math.radians(-15))]
        la = [(math.radians(-15 * p), math.radians(-35 * p), math.radians(15))]
        head = [(0, math.radians(8 * p), 0)]
        body = [(0, 1.05 + 0.12 * p, 0)]
    elif f <= 20:
        ra = [(math.radians(-30), math.radians(50), math.radians(-15))]
        la = [(math.radians(-15), math.radians(-35), math.radians(15))]
        head = [(0, math.radians(8), 0)]
        body = [(0, 1.17, 0)]
    else:
        p = (f - 20) / 8.0
        ra = [(math.radians(-30) * (1 - p), math.radians(50) * (1 - p), math.radians(-15) * (1 - p))]
        la = [(math.radians(-15) * (1 - p), math.radians(-35) * (1 - p), math.radians(15) * (1 - p))]
        head = [(0, math.radians(8) * (1 - p), 0)]
        body = [(0, 1.17 - 0.12 * p, 0)]
    bones.setdefault("right_arm", []).append(key(t, rotation=ra[0]))
    bones.setdefault("left_arm", []).append(key(t, rotation=la[0]))
    bones.setdefault("head", []).append(key(t, rotation=head[0]))
    bones.setdefault("body", []).append(key(t, position=body[0]))
boss["animations"]["animation.allinonemod:boss_fights:arise_command_stance"] = anim(False, bones)

# --- Igris: overhead_cleave ---
bones = {}
for f in range(1, 37):
    t = fr(f)
    if f <= 12:
        p = (f - 1) / 11.0
        ra = [(math.radians(-110 + 140 * p), 0, math.radians(10 * p))]
        body = [(0, 1.05, 0)]
        brot = [(math.radians(-10 * p), 0, math.radians(5 * p))]
        head = [(math.radians(5 * p), 0, 0)]
    elif f <= 20:
        p = (f - 12) / 8.0
        ra = [(math.radians(30) - math.radians(260 * p), 0, math.radians(10) + math.radians(40 * p))]
        body = [(0, 1.05, 0)]
        brot = [(math.radians(-10) + math.radians(20 * p), 0, math.radians(5) - math.radians(10 * p))]
        head = [(0, 0, 0)]
    else:
        p = (f - 20) / 16.0
        ra = [(math.radians(-230) + math.radians(230 * p), 0, math.radians(50) * (1 - p))]
        body = [(0, 1.05, 0)]
        brot = [(math.radians(10) * (1 - p), 0, math.radians(-5) * (1 - p))]
        head = [(math.radians(5) * (1 - p), 0, 0)]
    bones.setdefault("right_arm", []).append(key(t, rotation=ra[0]))
    bones.setdefault("body", []).append(key(t, position=body[0], rotation=brot[0]))
    bones.setdefault("head", []).append(key(t, rotation=head[0]))
boss["animations"]["animation.allinonemod:boss_fights:igris_overhead_cleave"] = anim(False, bones)

# --- Igris: sweeping_slash ---
bones = {}
for f in range(1, 27):
    t = fr(f)
    if f <= 7:
        ra = [(math.radians(-20), 0, math.radians(-60 * (f - 1) / 7))]
        body = [(0, 1.05, 0)]
        brot = [(0, 0, math.radians(-15 * (f - 1) / 7))]
    elif f <= 15:
        p = (f - 7) / 8.0
        ra = [(math.radians(-20), 0, math.radians(-60) + math.radians(140 * p))]
        body = [(0, 1.05, 0)]
        brot = [(0, 0, math.radians(-15) + math.radians(30 * p))]
    else:
        p = (f - 15) / 11.0
        ra = [(math.radians(-20), 0, math.radians(80) * (1 - p))]
        body = [(0, 1.05, 0)]
        brot = [(0, 0, math.radians(15) * (1 - p))]
    bones.setdefault("right_arm", []).append(key(t, rotation=ra[0]))
    bones.setdefault("body", []).append(key(t, position=body[0], rotation=brot[0]))
boss["animations"]["animation.allinonemod:boss_fights:igris_sweeping_slash"] = anim(False, bones)

# --- Igris: dash_thrust ---
bones = {}
for f in range(1, 21):
    t = fr(f)
    if f <= 6:
        ra = [(math.radians(-10), 0, math.radians(-40 * (f - 1) / 6))]
        body = [(0, 1.05, -0.15 * (f - 1) / 6)]
    elif f <= 13:
        p = (f - 6) / 7.0
        ra = [(math.radians(-40 * p), 0, math.radians(-40) + math.radians(80 * p))]
        body = [(0, 0.85 + 0.15 * p, -0.15 + 0.9 * p)]
    else:
        p = (f - 13) / 7.0
        ra = [(math.radians(-40), 0, math.radians(40) * (1 - p))]
        body = [(0, 0.85 + 0.2 * p, 0.75 * (1 - p))]
    bones.setdefault("right_arm", []).append(key(t, rotation=ra[0]))
    bones.setdefault("body", []).append(key(t, position=body[0]))
boss["animations"]["animation.allinonemod:boss_fights:igris_dash_thrust"] = anim(False, bones)

# --- Igris: kneel_defeat ---
bones = {}
for f in range(1, 31):
    t = fr(f)
    if f <= 10:
        rl = [(math.radians(70 * (f - 1) / 10), 0, 0)]
        ll = [(math.radians(70 * (f - 1) / 10), 0, 0)]
        body = [(0, 1.05, 0)]
        brot = [(math.radians(-25 * (f - 1) / 10), 0, 0)]
        head = [(0, 1.65 - 0.35 * (f - 1) / 10, 0)]
    elif f <= 22:
        rl = [(math.radians(70), 0, 0)]
        ll = [(math.radians(70), 0, 0)]
        body = [(0, 1.05, 0)]
        brot = [(math.radians(-25), 0, 0)]
        head = [(0, 1.3, 0)]
    else:
        p = (f - 22) / 8.0
        rl = [(math.radians(70) * (1 - p), 0, 0)]
        ll = [(math.radians(70) * (1 - p), 0, 0)]
        body = [(0, 1.05, 0)]
        brot = [(math.radians(-25) * (1 - p), 0, 0)]
        head = [(0, 1.3 + 0.35 * p, 0)]
    bones.setdefault("right_leg", []).append(key(t, rotation=rl[0]))
    bones.setdefault("left_leg", []).append(key(t, rotation=ll[0]))
    bones.setdefault("body", []).append(key(t, position=body[0], rotation=brot[0]))
    bones.setdefault("head", []).append(key(t, position=head[0]))
boss["animations"]["animation.allinonemod:boss_fights:igris_kneel_defeat"] = anim(False, bones)

# --- Kasaka: coil_telegraph ---
bones = {}
for f in range(1, 23):
    t = fr(f)
    if f <= 10:
        body = [(0, 1.05, 0)]
        brot = [(0, 0, math.radians(45 * (f - 1) / 10))]
        tail = [(0, math.radians(30 * (f - 1) / 10), 0)]
        jaw = [(math.radians(-20 * (f - 1) / 10), 0, 0)]
    elif f <= 18:
        body = [(0, 1.05, 0)]
        brot = [(0, 0, math.radians(45))]
        tail = [(0, math.radians(30), 0)]
        jaw = [(math.radians(-20), 0, 0)]
    else:
        p = (f - 18) / 4.0
        body = [(0, 1.05, 0)]
        brot = [(0, 0, math.radians(45) * (1 - p))]
        tail = [(0, math.radians(30) * (1 - p), 0)]
        jaw = [(math.radians(-20) * (1 - p), 0, 0)]
    bones.setdefault("body", []).append(key(t, position=body[0], rotation=brot[0]))
    bones.setdefault("kasaka_tail", []).append(key(t, rotation=tail[0]))
    bones.setdefault("kasaka_jaw", []).append(key(t, rotation=jaw[0]))
boss["animations"]["animation.allinonemod:boss_fights:kasaka_coil_telegraph"] = anim(False, bones)

# --- Kasaka: lunge_bite ---
bones = {}
for f in range(1, 19):
    t = fr(f)
    if f <= 6:
        jaw = [(math.radians(-40 * (f - 1) / 6), 0, 0)]
        body = [(0, 0.4, -0.2 * (f - 1) / 6)]
    elif f <= 11:
        p = (f - 6) / 5.0
        jaw = [(math.radians(-40) + math.radians(70 * p), 0, 0)]
        body = [(0, 0.2 + 0.3 * p, -0.2 + 0.9 * p)]
    else:
        p = (f - 11) / 7.0
        jaw = [(math.radians(30) * (1 - p), 0, 0)]
        body = [(0, 0.5 - 0.1 * p, 0.7 * (1 - p))]
    bones.setdefault("kasaka_jaw", []).append(key(t, rotation=jaw[0]))
    bones.setdefault("body", []).append(key(t, position=body[0]))
boss["animations"]["animation.allinonemod:boss_fights:kasaka_lunge_bite"] = anim(False, bones)

# --- Kasaka: tail_whip ---
bones = {}
for f in range(1, 21):
    t = fr(f)
    if f <= 6:
        tail = [(0, 0, math.radians(80 * (f - 1) / 6))]
        body = [(0, 1.05, 0)]
        brot = [(0, 0, math.radians(-15 * (f - 1) / 6))]
    elif f <= 13:
        p = (f - 6) / 7.0
        tail = [(0, 0, math.radians(80) - math.radians(200 * p))]
        body = [(0, 1.05, 0)]
        brot = [(0, 0, math.radians(-15) + math.radians(30 * p))]
    else:
        p = (f - 13) / 7.0
        tail = [(0, 0, math.radians(-120) * (1 - p))]
        body = [(0, 1.05, 0)]
        brot = [(0, 0, math.radians(15) * (1 - p))]
    bones.setdefault("kasaka_tail", []).append(key(t, rotation=tail[0]))
    bones.setdefault("body", []).append(key(t, position=body[0], rotation=brot[0]))
boss["animations"]["animation.allinonemod:boss_fights:kasaka_tail_whip"] = anim(False, bones)

# --- Kasaka: collapse ---
bones = {}
for f in range(1, 25):
    t = fr(f)
    if f <= 10:
        rl = [(math.radians(50 * (f - 1) / 10), 0, 0)]
        ll = [(math.radians(50 * (f - 1) / 10), 0, 0)]
        body = [(0, 1.05, 0)]
        brot = [(math.radians(-40 * (f - 1) / 10), 0, 0)]
        head = [(0, 1.65 - 0.45 * (f - 1) / 10, 0)]
    elif f <= 18:
        rl = [(math.radians(50), 0, 0)]
        ll = [(math.radians(50), 0, 0)]
        body = [(0, 1.05, 0)]
        brot = [(math.radians(-40), 0, 0)]
        head = [(0, 1.2, 0)]
    else:
        p = (f - 18) / 6.0
        rl = [(math.radians(50) * (1 - p), 0, 0)]
        ll = [(math.radians(50) * (1 - p), 0, 0)]
        body = [(0, 1.05, 0)]
        brot = [(math.radians(-40) * (1 - p), 0, 0)]
        head = [(0, 1.2 + 0.45 * p, 0)]
    bones.setdefault("right_leg", []).append(key(t, rotation=rl[0]))
    bones.setdefault("left_leg", []).append(key(t, rotation=ll[0]))
    bones.setdefault("body", []).append(key(t, position=body[0], rotation=brot[0]))
    bones.setdefault("head", []).append(key(t, position=head[0]))
boss["animations"]["animation.allinonemod:boss_fights:kasaka_collapse"] = anim(False, bones)

# ===========================================================================
# DAILY TRAINING
# ===========================================================================

daily = {"animations": {}}

# --- daily_run_cycle (loop, 30f) ---
bones = {}
for f in range(1, 31):
    t = fr(f)
    tt = (f - 1) / 30.0 * 2 * math.pi
    leg_r = math.sin(tt) * 0.35
    leg_l = -leg_r
    knee_r = abs(math.sin(tt)) * 0.25
    knee_l = knee_r
    arm_r = -leg_r * 0.9
    arm_l = -leg_l * 0.9
    bounce = abs(math.sin(tt * 2)) * 0.03
    nod = math.sin(tt * 2) * 0.02
    bones.setdefault("right_leg", []).append(key(t, rotation=[leg_r, 0, 0]))
    bones.setdefault("left_leg", []).append(key(t, rotation=[leg_l, 0, 0]))
    bones.setdefault("right_arm", []).append(key(t, rotation=[0, 0, arm_r]))
    bones.setdefault("left_arm", []).append(key(t, rotation=[0, 0, arm_l]))
    bones.setdefault("body", []).append(key(t, position=[0, BODY_Y + bounce, 0], rotation=[math.radians(8), 0, math.sin(tt) * 0.03]))
    bones.setdefault("head", []).append(key(t, rotation=[nod * 0.5, math.sin(tt) * 0.02, 0]))
daily["animations"]["animation.allinonemod:daily_training:daily_run_cycle"] = anim(True, bones)

# --- daily_pushup_cycle (loop, 24f) ---
bones = {}
for f in range(1, 25):
    t = fr(f)
    tt = (f - 1) / 24.0 * 2 * math.pi
    elbow = math.sin(tt)
    arm_bend = math.radians(-55 * (1 - elbow))
    chest_y = 0.30 + 0.18 * (1 + elbow) / 2.0
    bones.setdefault("right_arm", []).append(key(t, rotation=[arm_bend, 0, math.radians(8)]))
    bones.setdefault("left_arm", []).append(key(t, rotation=[arm_bend, 0, math.radians(-8)]))
    bones.setdefault("body", []).append(key(t, position=[0, chest_y, 0], rotation=[0, 0, 0]))
    bones.setdefault("head", []).append(key(t, rotation=[0, 0, 0]))
    bones.setdefault("right_leg", []).append(key(t, position=[LEG_X, 0.02, 0], rotation=[math.radians(-5), 0, 0]))
    bones.setdefault("left_leg", []).append(key(t, position=[-LEG_X, 0.02, 0], rotation=[math.radians(-5), 0, 0]))
daily["animations"]["animation.allinonemod:daily_training:daily_pushup_cycle"] = anim(True, bones)

# --- daily_situp_cycle (loop, 24f) ---
bones = {}
for f in range(1, 25):
    t = fr(f)
    tt = (f - 1) / 24.0 * 2 * math.pi
    curl = math.sin(tt)
    torso_curl = math.radians(55 * (1 + curl) / 2.0)
    hand_cross = math.radians(40 * (1 + curl) / 2.0)
    head_tuck = math.radians(-10 * (1 + curl) / 2.0)
    body_y = 0.28 + 0.12 * (1 + curl) / 2.0
    bones.setdefault("body", []).append(key(t, position=[0, body_y, 0], rotation=[torso_curl, 0, 0]))
    bones.setdefault("right_arm", []).append(key(t, rotation=[hand_cross, 0, math.radians(-15)]))
    bones.setdefault("left_arm", []).append(key(t, rotation=[hand_cross, 0, math.radians(15)]))
    bones.setdefault("head", []).append(key(t, rotation=[head_tuck, 0, 0]))
    bones.setdefault("right_leg", []).append(key(t, rotation=[math.radians(30), 0, 0]))
    bones.setdefault("left_leg", []).append(key(t, rotation=[math.radians(30), 0, 0]))
daily["animations"]["animation.allinonemod:daily_training:daily_situp_cycle"] = anim(True, bones)


def write_json(name, obj):
    path = os.path.join(OUT_DIR, f"{name}.animation.json")
    with open(path, "w") as f:
        json.dump(obj, f, indent=2)
    print(f"Wrote {path} ({len(obj['animations'])} animations)")


write_json("boss_fights", boss)
write_json("daily_training", daily)
print("\nDone. Output dir:", OUT_DIR)
